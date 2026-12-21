import * as THREE from 'three';
import { createStudio, loadJewel } from './jewel-viewer.js';
import { getBuffer } from './jewel-prefetch.js';

// 3D jewel on each collection card. One shared WebGL canvas laid over the card grid draws every
// card's piece into that card's photo box (scissor viewports), so the page keeps a single extra
// GL context. Each card already shows a still of its piece (same framing as the first 3D frame);
// the still fades out only once that card's live piece has drawn, and never without WebGL.
// Models load two at a time, nearest the viewport first, so the cards in view come alive first.
// Warm up each piece off-screen before fading out the still.
// If the GPU context is lost, the canvas goes away and the stills come back.

const VIEW = new THREE.Vector3(2.07, 1.5, 3.58).normalize();
const SPIN = 0.35;                                // rad/s idle; faster on hover
const SPIN_HOVER = 1.4;
// Keep both standing bands visible. Flat pieces also sway to avoid turning edge-on.
const SWAY = { 'wedding-bands': 0.165, necklaces: 0.29, earrings: 0.29, sets: 0.22, rings: 0.32 };

const ORIGIN = new THREE.Vector3();

/** Frame a piece of bounding radius `radius` the way its card shows it (shared with the still renders). */
export function placeCamera(camera, radius, slug, aspect) {
  camera.aspect = aspect;
  const fit = Math.min(1, aspect);
  if (slug === 'bracelets') {
    camera.position.set(.64, .42, 1).setLength(5.65 / fit);
    camera.lookAt(ORIGIN);
    camera.updateProjectionMatrix();
    return;
  }
  if (slug === 'wedding-bands') {
    // The two rings share a wide cushion. Keep both openings visible as they sway.
    camera.position.set(0, .52, 1).setLength(4.36 / fit);
    camera.lookAt(ORIGIN);
    camera.translateY(-.085);
    camera.updateProjectionMatrix();
    return;
  }
  const framing = slug === 'earrings' ? 0.86 : slug === 'necklaces' ? 0.79 : slug === 'rings' ? 0.625 : slug === 'sets' ? 0.77 : (SWAY[slug] ? 0.84 : 0.9);
  const dist = radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) / fit * framing;
  camera.position.copy(VIEW).multiplyScalar(dist);
  if (slug === 'necklaces') camera.position.set(-.43, .37, 1).setLength(dist);
  if (slug === 'sets') camera.position.set(-.085,.27,1).setLength(dist);
  if (slug === 'earrings') camera.position.set(.055,.14,1).setLength(dist);
  camera.lookAt(ORIGIN);
  if (slug === 'earrings') camera.translateY(-.024 * radius);
  if (slug === 'rings') {
    // Centre the projecting bow above its velvet base.
    camera.translateX(-.034 * radius);
    camera.translateY(-.005 * radius);
  }
  if (slug === 'sets') camera.translateY(-.087 * radius);
  camera.updateProjectionMatrix();
}

/** Place a loaded jewel at the origin; returns its bounding radius. */
export function centreJewel(jewel) {
  const sphere = new THREE.Box3().setFromObject(jewel).getBoundingSphere(new THREE.Sphere());
  jewel.position.sub(sphere.center);
  return sphere.radius;
}

// Each bangle turns about its own centre. Advance a whole number of
// engraved motifs per 16-second sway cycle, matching the standalone preview.
function braceletMotion(display) {
  const rates = { Gold_ogee: 6 / 16, Gold_rosette: 7 / 22, Gold_rope: 8 / 30 };
  const bands = [];
  display.traverse((mesh) => {
    if (!mesh.isMesh || !Object.hasOwn(rates, mesh.name)) return;
    const center = new THREE.Vector3();
    mesh.geometry.computeBoundingBox();
    mesh.geometry.boundingBox.getCenter(center);
    mesh.geometry.translate(-center.x, -center.y, -center.z);
    mesh.position.add(center);
    bands.push({ mesh, rate: rates[mesh.name] });
  });
  let phase = 0;
  return (dt) => {
    phase += dt * Math.PI / 8;
    display.rotation.y = .095 * Math.sin(phase);
    for (const { mesh, rate } of bands) mesh.rotation.x = phase * rate;
  };
}

export function initCardJewels(grid, { reduceMotion = false, phone = false } = {}) {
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
  let lost = false;
  canvas.addEventListener('webglcontextlost', () => {
    lost = true;
    renderer.setAnimationLoop(null);
    canvas.remove();
    for (const c of cards) c.media.classList.remove('is-live');
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, phone ? 1.5 : 1.75));
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setScissorTest(true);
  renderer.setClearColor(0x000000, 0);   // transparent: the card's CSS backdrop shows through

  const studio = createStudio(renderer);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 50);

  for (const c of cards) {
    c.scene = new THREE.Scene();
    c.angle = 0;
    c.speed = SPIN;
    c.card.addEventListener('pointerenter', () => { c.hover = true; });
    c.card.addEventListener('pointerleave', () => { c.hover = false; });
  }
  const distance = (c) => {
    const r = c.media.getBoundingClientRect();
    return r.bottom < 0 ? -r.bottom : Math.max(0, r.top - window.innerHeight);
  };
  // compile shaders and upload buffers now (1px draw), not on the first visible frame
  const warm = async (c) => {
    const cam = camera.clone();          // its own camera: the draw loop moves the shared one meanwhile
    placeCamera(cam, c.radius, c.slug, 1);
    try {
      if (renderer.compileAsync) await renderer.compileAsync(c.scene, cam);
      renderer.setViewport(0, 0, 1, 1);
      renderer.setScissor(0, 0, 1, 1);
      renderer.render(c.scene, cam);
      renderer.clear();
    } catch { /* drawing will compile it instead */ }
  };
  const queue = [];
  let active = 0;                        // at most two loads at once, retries included
  const next = () => {
    if (!queue.length || lost || active >= 2) return;
    active++;
    queue.sort((a, b) => distance(a) - distance(b));
    const c = queue.shift();
    loadJewel(base + c.card.dataset.model, studio, `${base}draco/`, { getBuffer })
      .then(async (jewel) => {
        c.radius = centreJewel(jewel);
        if (c.slug === 'bracelets') c.moveBands = braceletMotion(jewel);
        c.scene.add(jewel);
        await warm(c);
        c.jewel = jewel;
      })
      .catch(() => {
        // one retry a little later (a dropped connection on a phone); otherwise the still stays
        if (!c.retried) { c.retried = true; setTimeout(() => { queue.push(c); next(); }, 3000); }
      })
      .finally(() => { active--; next(); });
  };
  const byMedia = new Map(cards.map((c) => [c.media, c]));
  const nearby = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      nearby.unobserve(entry.target);
      queue.push(byMedia.get(entry.target));
    }
    next();
    next();
  }, { rootMargin: '260px 0px' });
  for (const c of cards) nearby.observe(c.media);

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

  let last = performance.now();
  renderer.setAnimationLoop((now) => {
    if (phone && now - last < 32) return;
    const dt = Math.min((now - last) / 1000, 0.1);
    last = now;
    if (!visible || document.hidden) return;
    const animate = !reduceMotion;    // reduced motion: still pieces, no spin

    gridRect = canvas.getBoundingClientRect();
    renderer.setScissor(0, 0, gridRect.width, gridRect.height);
    renderer.setViewport(0, 0, gridRect.width, gridRect.height);
    renderer.clear();

    for (const c of cards) {
      if (!c.jewel) continue;
      // join the card's entrance tween near its end (the rect below already follows its movement)
      if (c.card.style.opacity !== '' && +c.card.style.opacity < 0.85) continue;
      const r = c.media.getBoundingClientRect();
      const x = r.left - gridRect.left, y = gridRect.bottom - r.bottom;
      if (r.bottom < 0 || r.top > window.innerHeight) continue;
      renderer.setViewport(x, y, r.width, r.height);
      renderer.setScissor(x, y, r.width, r.height);

      if (animate && c.moveBands) {
        c.moveBands(dt);
      } else if (animate) {
        c.speed += ((c.hover ? SPIN_HOVER : SPIN) - c.speed) * Math.min(1, dt * 4);
        c.angle += c.speed * dt;
        c.jewel.rotation.y = SWAY[c.slug] ? SWAY[c.slug] * Math.sin(c.angle * 0.9) : c.angle;
      }
      placeCamera(camera, c.radius, c.slug, r.width / r.height);
      renderer.render(c.scene, camera);
      if (!c.live) { c.live = true; c.media.classList.add('card__media--3d', 'is-live'); }
    }
  });
}
