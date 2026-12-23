// The same fictional bottle as the Blender demo subject, in metres, standing on y = 0.
import * as THREE from 'three';

const arc = (cx, cz, r, a0, a1, steps = 8) => Array.from({ length: steps + 1 }, (_, i) => {
  const a = THREE.MathUtils.degToRad(a0 + ((a1 - a0) * i) / steps);
  return [cx + r * Math.cos(a), cz + r * Math.sin(a)];
});

const lathe = (points, material) => new THREE.Mesh(
  new THREE.LatheGeometry(points.map(([r, y]) => new THREE.Vector2(r, y)), 192), material);

export function bottle() {
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x131316, roughness: 0.035, ior: 1.5 });
  // Brushed collar: Blender roughness 0.32, anisotropy 0.85 converted with scripts/anisotropy.py.
  const brushed = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color().setRGB(0.78, 0.79, 0.8), metalness: 1, roughness: 0.2228, anisotropy: 0.4124,
  });
  const gold = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color().setRGB(0.83, 0.69, 0.47), metalness: 1, roughness: 0.16,
  });
  const group = new THREE.Group();
  // One lathe per smooth run keeps the hard edges hard.
  group.add(
    lathe([[0, 0], [0.032, 0]], glass),
    lathe([...arc(0.032, 0.008, 0.008, -90, 0), ...arc(0.028, 0.125, 0.012, 0, 90), [0.014, 0.137]], glass),
    lathe([[0.014, 0.137], [0.014, 0.146]], glass),
    lathe([[0.0155, 0.146], [0.0165, 0.147], [0.0165, 0.156], [0.0155, 0.157]], brushed),
    lathe([[0.019, 0.157], ...arc(0.017, 0.19, 0.003, 0, 90, 6)], gold),
    lathe([[0.017, 0.193], [0, 0.193]], gold),
  );
  return group;
}
