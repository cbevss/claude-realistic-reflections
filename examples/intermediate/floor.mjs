// Planar floor reflection: Reflector with a shader that adds Fresnel, distance blur and fade.
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';

const shader = {
  name: 'GlossFloorShader',
  uniforms: {
    color: { value: null },
    tDiffuse: { value: null },
    textureMatrix: { value: null },
    base: { value: new THREE.Color() },
    ior: { value: 1.5 },
    boost: { value: 1.0 },
    blurPerMetre: { value: 0.07 },
    fadeStart: { value: 0.03 },
    fadeEnd: { value: 0.22 },
  },
  vertexShader: /* glsl */`
    uniform mat4 textureMatrix;
    varying vec4 vUv;
    varying vec3 vWorld;
    void main() {
      vUv = textureMatrix * vec4(position, 1.0);
      vWorld = (modelMatrix * vec4(position, 1.0)).xyz;
      gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
    }`,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse;
    uniform vec3 color, base;
    uniform float ior, boost, blurPerMetre, fadeStart, fadeEnd;
    varying vec4 vUv;
    varying vec3 vWorld;
    void main() {
      float away = length(vWorld.xz);                       // metres from the product axis
      float blur = blurPerMetre * max(away - fadeStart, 0.0);
      vec2 uv = vUv.xy / vUv.w;
      vec3 sum = vec3(0.0);
      // Fixed golden-angle disc: deterministic, so sequences do not shimmer.
      for (int i = 0; i < 32; i++) {
        float r = sqrt((float(i) + 0.5) / 32.0);
        float a = float(i) * 2.39996323;
        sum += texture2D(tDiffuse, uv + blur * r * vec2(cos(a), sin(a))).rgb;
      }
      sum /= 32.0;
      float cosine = clamp(normalize(cameraPosition - vWorld).y, 0.0, 1.0);
      float f0 = pow((ior - 1.0) / (ior + 1.0), 2.0);
      float fresnel = f0 + (1.0 - f0) * pow(1.0 - cosine, 5.0);
      float fade = 1.0 - smoothstep(fadeStart, fadeEnd, away);
      gl_FragColor = vec4(base + sum * color * fresnel * boost * fade, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
};

export function glossFloor({ width, height, base, boost = 1.0, size = 2.4 }) {
  const floor = new Reflector(new THREE.PlaneGeometry(size, size), {
    shader,
    textureWidth: width,
    textureHeight: height,
    clipBias: 0.0005,
    multisample: 4,
  });
  floor.material.uniforms.color.value.setRGB(1, 1, 1);
  floor.material.uniforms.base.value.copy(base);
  floor.material.uniforms.boost.value = boost;
  floor.rotation.x = -Math.PI / 2;
  return floor;
}
