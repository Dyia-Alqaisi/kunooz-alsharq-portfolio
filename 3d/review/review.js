import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createStudio, loadJewel } from '../../src/jewel-viewer.js';

// Private review page (dev server only, never built into the site).
// ?model=rings  &view=front|three-quarter|top|side  &still=1 (no auto-rotate, for screenshots)
const MODELS = ['wedding-bands', 'rings', 'sets', 'bracelets', 'necklaces', 'earrings'];
const q = new URLSearchParams(location.search);
const model = q.get('model') || 'rings';
const still = q.has('still');

const VIEWS = {
  'three-quarter': [2.07, 1.5, 3.58],   // yaw 30, elevation 20, model fills ~85% of the height
  front: [0, 0.5, 4.4],
  side: [4.4, 0.5, 0],
  top: [0.01, 4.4, 0.8],
};

const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
camera.position.set(...(VIEWS[q.get('view')] || VIEWS['three-quarter']));
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.autoRotate = !still;
controls.autoRotateSpeed = 1.2;

const studio = createStudio(renderer);

document.getElementById('label').textContent = `${model}  (drag to rotate, scroll to zoom)`;
document.getElementById('nav').innerHTML = MODELS.map((m) =>
  `<a href="?model=${m}" class="${m === model ? 'on' : ''}">${m}</a>`).join('');

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

loadJewel(`../out/${model}.glb?v=${Date.now()}`, studio, '/node_modules/three/examples/jsm/libs/draco/gltf/')
  .then((jewel) => {
    scene.add(jewel);
    // frame by the bounding sphere so every piece fills the view the same way
    const sphere = new THREE.Box3().setFromObject(jewel).getBoundingSphere(new THREE.Sphere());
    const dist = sphere.radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.02;
    camera.position.sub(controls.target).setLength(dist).add(sphere.center);
    controls.target.copy(sphere.center);
    controls.update();
    window.__ready = true;
  })
  .catch((e) => { document.getElementById('label').textContent = `${model}: not built yet (${e.message})`; window.__ready = true; });

renderer.setAnimationLoop(() => {
  controls.update();
  renderer.render(scene, camera);
});
