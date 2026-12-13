import * as THREE from 'three';
import { createStudio, loadJewel } from '../../src/jewel-viewer.js';
import { placeCamera, centreJewel } from '../../src/card-jewels.js';

// Private page (dev server only): renders one card piece exactly as its card frames it at the
// first frame (angle 0), on a transparent background, for the instant still under the 3D.
// ?model=rings&size=720&src=/3d/   ->  window.__still = WebP data URL
const q = new URLSearchParams(location.search);
const slug = q.get('model') || 'rings';
const size = +q.get('size') || 720;
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(size, size, false);
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.setClearColor(0x000000, 0);
const studio = createStudio(renderer);
const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 50);
const jewel = await loadJewel(`${q.get('src') || '/3d/'}${slug}.glb`, studio, '/draco/');
const scene = new THREE.Scene();
const radius = centreJewel(jewel);
scene.add(jewel);
placeCamera(camera, radius, slug, 1);
renderer.render(scene, camera);
renderer.render(scene, camera);
window.__still = canvas.toDataURL(q.get('type') || 'image/webp', 0.86);
