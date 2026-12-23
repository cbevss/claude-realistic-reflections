import * as THREE from 'three';
import { bakeEnvironment, toThree } from './studio.mjs';
import { glossFloor } from './floor.mjs';
import { bottle } from './product.mjs';
import { runProbes } from './probes.mjs';

const WIDTH = 540;
const HEIGHT = 675;

const preset = await (await fetch('../../templates/rig-hero-gloss.json')).json();
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(WIDTH, HEIGHT);
renderer.toneMapping = THREE.AgXToneMapping;
document.body.append(renderer.domElement);

const scene = new THREE.Scene();
const background = new THREE.Color().setRGB(...preset.world.camera_color);
scene.background = background;
const environment = bakeEnvironment(renderer, preset);
scene.environment = environment.texture;
scene.add(bottle());

const floor = glossFloor({ width: WIDTH, height: HEIGHT, base: background, boost: 2.0 });
scene.add(floor);

const camera = new THREE.PerspectiveCamera(30, WIDTH / HEIGHT, 0.01, 20);
camera.filmGauge = 36;
camera.setFocalLength(preset.camera.lens_mm);
camera.position.copy(toThree([0, -0.8, 0.2]));
camera.lookAt(toThree([0, 0, 0.08]));

window.renderFrame = ({ rotationDeg = 0, floorVisible = true } = {}) => {
  scene.environmentRotation.set(0, THREE.MathUtils.degToRad(rotationDeg), 0);
  floor.visible = floorVisible;
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/png');
};
window.runProbes = () => runProbes(THREE);
window.info = { revision: THREE.REVISION };
window.ready = true;
