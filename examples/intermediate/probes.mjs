// Known-answer renders that pin down how the pinned Three.js version treats reflections.
import { bakeEnvironment, cardMaterial } from './studio.mjs';
import { Reflector } from 'three/addons/objects/Reflector.js';

export function runProbes(THREE) {
  const size = 257;
  const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
  renderer.setSize(size, size);
  renderer.toneMapping = THREE.NoToneMapping;
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 20);
  camera.position.set(0, 0, 5);

  const pixels = () => {
    const gl = renderer.getContext();
    const out = new Uint8Array(size * size * 4);
    gl.readPixels(0, 0, size, size, gl.RGBA, gl.UNSIGNED_BYTE, out);
    return out;
  };
  const centre = (p) => p[(128 * size + 128) * 4];
  const brightColumn = (p) => {
    let sum = 0;
    let weight = 0;
    for (let x = 0; x < size; x++) {
      const v = p[(128 * size + x) * 4];
      if (v > 20) { sum += (x + 0.5) * v; weight += v; }
    }
    return weight ? (sum / weight - size / 2) / (size / 2) : null;
  };

  const oneCard = {
    target: [0, 0, 0],
    world: { reflection_color: [0, 0, 0] },
    cards: [{ name: 'front', type: 'strip', azimuth_deg: 0, distance: 3, width: 0.6, height: 3, radiance: 0.5 }],
  };
  const scene = new THREE.Scene();
  const sphere = new THREE.Mesh(new THREE.SphereGeometry(1, 256, 128),
    new THREE.MeshPhysicalMaterial({ color: 0xffffff, metalness: 1, roughness: 0 }));
  scene.add(sphere);
  scene.environment = bakeEnvironment(renderer, oneCard).texture;

  renderer.render(scene, camera);
  const mirrorCentre = centre(pixels());
  const columnAt0 = brightColumn(pixels());
  scene.environmentRotation.set(0, THREE.MathUtils.degToRad(40), 0);
  renderer.render(scene, camera);
  const columnAt40 = brightColumn(pixels());

  // Black dielectric under a uniform white environment: the pixel is the Fresnel reflectance.
  const white = new THREE.Scene();
  white.background = new THREE.Color(1, 1, 1);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environmentRotation.set(0, 0, 0);
  scene.environment = pmrem.fromScene(white).texture;
  sphere.material = new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: 0, ior: 1.5 });
  renderer.render(scene, camera);
  const dielectricCentre = centre(pixels());

  // Reflector's stock shader overlay-blends its color, in linear light. The card has radiance 0.2.
  const reflected = {};
  const half = new THREE.Color().setRGB(0.5, 0.5, 0.5); // linear 0.5, not hex 0x7F7F7F
  for (const [label, color] of [['default', 0x7f7f7f], ['white', 0xffffff], ['linearHalf', half]]) {
    const room = new THREE.Scene();
    const card = new THREE.Mesh(new THREE.PlaneGeometry(4, 4),
      cardMaterial({ type: 'strip', radiance: 0.2 }));
    card.position.set(0, 0, 8);
    card.rotation.y = Math.PI;
    const mirror = new Reflector(new THREE.PlaneGeometry(2, 2), { color, textureWidth: size, textureHeight: size });
    room.add(card, mirror);
    renderer.render(room, camera);
    reflected[label] = centre(pixels());
    mirror.dispose();
  }
  renderer.dispose();
  return {
    mirrorCentre, columnAt0, columnAt40, dielectricCentre,
    reflectorDefault: reflected.default, reflectorWhite: reflected.white, reflectorLinearHalf: reflected.linearHalf,
  };
}
