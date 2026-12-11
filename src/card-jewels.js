import * as THREE from 'three';
import { createStudio, loadJewel } from './jewel-viewer.js';

// 3D jewel on each collection card. One shared WebGL canvas laid over the card grid draws every
// card's piece into that card's photo box (scissor viewports), so the page keeps a single extra
// GL context. The cover photo stays underneath as the fallback: it is hidden only once that
// card's model has loaded, and never on browsers without WebGL.

const BG = new THREE.Color('#070504');           // same as .card__media--photo
const VIEW = new THREE.Vector3(2.07, 1.5, 3.58).normalize();
const SPIN = 0.35;                                // rad/s idle; faster on hover
const SPIN_HOVER = 1.4;
// flat pieces (chains, drops) would turn edge-on: they sway instead of spinning all the way round
const SWAY = { necklaces: 0.55, earrings: 0.55, sets: 0.45 };

export function initCardJewels(grid, { reduceMotion = false } = {}) {
  const base = import.meta.env.BASE_URL;
  const cards = [...grid.querySelectorAll('[data-card]')]
    .map((card) => ({ card, media: card.querySelector('.card__media'), slug: /collections\/([^/]+)\//.exec(card.getAttribute('href'))?.[1] }))
    .filter((c) => c.media && c.slug);
  if (!cards.length) return;

  const canvas = document.createElement('canvas');
  canvas.className = 'cards__gl';
  canvas.setAttribute('aria-hidden', 'true');
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  } catch {
    return; // no WebGL: the photos stay
  }
  grid.prepend(canvas);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setScissorTest(true);
  renderer.setClearColor(BG, 1);

  const studio = createStudio(renderer);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 50);

  for (const c of cards) {
    c.scene = new THREE.Scene();
    c.angle = 0;
    c.speed = SPIN;
    c.card.addEventListener('pointerenter', () => { c.hover = true; });
    c.card.addEventListener('pointerleave', () => { c.hover = false; });
    loadJewel(`${base}3d/${c.slug}.glb`, studio, `${base}draco/`)
      .then((jewel) => {
        const sphere = new THREE.Box3().setFromObject(jewel).getBoundingSphere(new THREE.Sphere());
        c.radius = sphere.radius;
        jewel.position.sub(sphere.center);
        c.jewel = jewel;
        c.scene.add(jewel);
        c.media.classList.add('card__media--3d');
      })
      .catch(() => { /* keep the photo */ });
  }

  // size the canvas to the grid
  let gridRect;
  const resize = () => {
    const w = grid.clientWidth, h = grid.clientHeight;
    renderer.setSize(w, h, false);
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
  };
  new ResizeObserver(resize).observe(grid);
  resize();

  // draw only while the grid is on screen and the tab is visible
  let visible = false;
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }, { rootMargin: '100px' }).observe(grid);

  const target = new THREE.Vector3();
  let last = performance.now();
  renderer.setAnimationLoop((now) => {
    const dt = Math.min((now - last) / 1000, 0.1);
    last = now;
    if (!visible || document.hidden) return;
    const animate = !reduceMotion;    // reduced motion: still pieces, no spin

    gridRect = canvas.getBoundingClientRect();
    renderer.setScissor(0, 0, gridRect.width, gridRect.height);
    renderer.setViewport(0, 0, gridRect.width, gridRect.height);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.setClearColor(BG, 1);

    for (const c of cards) {
      if (!c.jewel) continue;
      // wait for the card's entrance tween to finish (it clears its inline styles)
      if (c.card.style.opacity !== '' || c.card.style.transform !== '') continue;
      const r = c.media.getBoundingClientRect();
      const x = r.left - gridRect.left, y = gridRect.bottom - r.bottom;
      if (r.bottom < 0 || r.top > window.innerHeight) continue;
      renderer.setViewport(x, y, r.width, r.height);
      renderer.setScissor(x, y, r.width, r.height);

      if (animate) {
        c.speed += ((c.hover ? SPIN_HOVER : SPIN) - c.speed) * Math.min(1, dt * 4);
        c.angle += c.speed * dt;
      }
      c.jewel.rotation.y = SWAY[c.slug] ? SWAY[c.slug] * Math.sin(c.angle * 0.9) : c.angle;
      camera.aspect = r.width / r.height;
      const fit = Math.min(1, camera.aspect);
      const dist = c.radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) / fit * (SWAY[c.slug] ? 0.84 : 0.9);
      camera.position.copy(VIEW).multiplyScalar(dist);
      camera.lookAt(target);
      camera.updateProjectionMatrix();
      renderer.render(c.scene, camera);
    }
  });
}
