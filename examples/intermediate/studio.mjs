// A reflection-card rig as a Three.js scene, baked to an environment map with PMREMGenerator.
// Reads the same preset JSON as the Blender rig builder (azimuth placement only).
import * as THREE from 'three';

// Preset coordinates are Blender's (Z up, camera on -Y). Three.js is Y up with the camera on +Z.
export const toThree = ([x, y, z]) => new THREE.Vector3(x, z, -y);

export function cardCentre(card, target) {
  if (card.azimuth_deg === undefined) throw new Error(`${card.name}: this example places cards by azimuth_deg only`);
  const a = THREE.MathUtils.degToRad(card.azimuth_deg);
  const e = THREE.MathUtils.degToRad(card.elevation_deg ?? 0);
  return new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e))
    .multiplyScalar(card.distance).add(toThree(target));
}

function rampTexture(stops) {
  const size = 256;
  const data = new Float32Array(size * 4);
  for (let i = 0; i < size; i++) {
    const t = i / (size - 1);
    let k = 0;
    while (k < stops.length - 2 && t > stops[k + 1][0]) k++;
    const [p0, v0] = stops[k];
    const [p1, v1] = stops[k + 1];
    const f = p1 > p0 ? THREE.MathUtils.clamp((t - p0) / (p1 - p0), 0, 1) : 1;
    data.set([v0 + (v1 - v0) * f, 0, 0, 1], i * 4);
  }
  const texture = new THREE.DataTexture(data, size, 1, THREE.RGBAFormat, THREE.FloatType);
  texture.needsUpdate = true;
  return texture;
}

export function cardMaterial(card) {
  const gradient = card.type === 'gradient' ? card.gradient : null;
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: {
      tint: { value: new THREE.Color().setRGB(...(card.color ?? [1, 1, 1])) },
      radiance: { value: card.type === 'flag' ? 0 : (card.radiance ?? 1) },
      feather: { value: card.feather ?? 0 },
      ramp: { value: rampTexture(gradient ? gradient.stops : [[0, 1], [1, 1]]) },
      alongV: { value: gradient?.axis === 'v' },
    },
    vertexShader: /* glsl */`
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    // No tone mapping or colour-space chunk: the environment capture must stay linear HDR.
    fragmentShader: /* glsl */`
      uniform vec3 tint;
      uniform float radiance, feather;
      uniform sampler2D ramp;
      uniform bool alongV;
      varying vec2 vUv;
      void main() {
        float level = texture2D(ramp, vec2(alongV ? vUv.y : vUv.x, 0.5)).r;
        if (feather > 0.0) {
          vec2 edge = smoothstep(vec2(0.0), vec2(feather), vUv) * smoothstep(vec2(0.0), vec2(feather), 1.0 - vUv);
          level *= edge.x * edge.y;
        }
        gl_FragColor = vec4(tint * radiance * level, 1.0);
      }`,
  });
}

export function studioScene(preset) {
  const studio = new THREE.Scene();
  studio.background = new THREE.Color().setRGB(...(preset.world?.reflection_color ?? [0, 0, 0]));
  const target = toThree(preset.target ?? [0, 0, 0]);
  for (const card of preset.cards) {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(card.width, card.height), cardMaterial(card));
    mesh.name = card.name;
    mesh.position.copy(cardCentre(card, preset.target ?? [0, 0, 0]));
    mesh.lookAt(target);
    studio.add(mesh);
  }
  return studio;
}

// The environment is captured from the product's centre, so card distances are right there and only there.
export function bakeEnvironment(renderer, preset, size = 512) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const studio = studioScene(preset);
  const target = pmrem.fromScene(studio, 0, 0.02, 20, { size, position: toThree(preset.target ?? [0, 0, 0]) });
  studio.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
  pmrem.dispose();
  return target;
}
