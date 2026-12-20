import Lenis from 'lenis';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { createRingScene } from './ring.js';
import { initI18n } from './i18n.js';
import { prefetchJewels } from './jewel-prefetch.js';

gsap.registerPlugin(ScrollTrigger);

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const ring = createRingScene(document.getElementById('ring-canvas'), { reduceMotion });
if (import.meta.env.DEV) window.__ring = ring; // debugging only, stripped from builds

// Where the ring sits in each section. x is measured away from the text
// (flipped automatically for RTL/LTR).
// Rotation, depth and largest size per section. Screen position comes from the
// anchors below (x/y here are only a fallback before the first frame).
const STATES = {
  hero:        { x: 0,    y: 0.42, z: 0,    rx: 0.18, ry: 0,    rz: 0,     s: 0.7 },
  story:       { x: 1.55, y: 0,    z: 0.3,  rx: 0.9,  ry: 0.6,  rz: -0.35, s: 0.95 },
  collections: { x: 2.6,  y: 1.3,  z: -1,   rx: 0.35, ry: 0,    rz: 0.6,   s: 0.42 },
  craft:       { x: 1.45, y: -0.05, z: 0.6, rx: 1.35, ry: 0.2,  rz: 0.2,   s: 0.95 },
  bridal:      { x: 0,    y: 0.4,  z: 0.4,  rx: 0.12, ry: 0,    rz: 0,     s: 0.78 },
  visit:       { x: 1.8,  y: 0,    z: 0,    rx: 0.5,  ry: -0.6, rz: -0.2,  s: 0.8 },
};

// ---------- Language ----------
initI18n((lang) => {
  const side = lang === 'ar' ? -1 : 1;
  gsap.to(ring, { side, duration: 1.2, ease: 'power3.inOut' });
  ScrollTrigger.refresh();
});

// The shop's own Google Maps listing (Marka Al-Shamaliya, 31.9803, 35.9855).
document.getElementById('map-link').href = 'https://maps.google.com/?cid=3862621503592532739';

// ---------- Smooth scroll ----------
let lenis = null;
if (!reduceMotion) {
  lenis = new Lenis({ lerp: 0.085, wheelMultiplier: 0.9 });
  lenis.on('scroll', ScrollTrigger.update);
  if (import.meta.env.DEV) window.__lenis = lenis;
  gsap.ticker.add((t) => lenis.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
}
document.querySelectorAll('a[href^="#"]').forEach((a) => {
  a.addEventListener('click', (e) => {
    const el = document.querySelector(a.getAttribute('href'));
    if (!el) return;
    e.preventDefault();
    lenis ? lenis.scrollTo(el, { duration: 1.6 }) : el.scrollIntoView();
  });
});

// ---------- Ring choreography ----------
ScrollTrigger.create({
  start: 0,
  end: 'max',
  onUpdate: (self) => { ring.scroll = self.progress; },
});

// One compositor drives everything (rotation, depth, size AND screen position) from a
// single smoothed progress per section, so nothing can drift out of sync:
//  1. Handover windows: the new section takes over while its top moves 80% -> 35% of the
//     viewport, so the ring settles on each section even when several fit on a tall
//     screen. clamp() keeps every window inside the scroll range (the last section
//     always completes).
//  2. Anchors: each section names the free space beside (or above) its copy.
//  3. Collision guard: the ring shrinks near text (never below 60%, never vanishing);
//     text is layered above the ring, so it is always readable.
const sections = [...document.querySelectorAll('[data-ring]')];
const handovers = sections.map((sec, i) => (i === 0 ? null
  : ScrollTrigger.create({ trigger: sec, start: 'clamp(top 80%)', end: 'clamp(top 35%)' })));

const nav = document.getElementById('nav');
const rect = (sel) => document.querySelector(sel).getBoundingClientRect();
const isRTL = () => document.documentElement.dir === 'rtl';
const GAP = 24;
const PHONE = 640; // below this the copy spans the full width, so the ring goes above it
// Free space above a block, between `ceiling` (or the nav) and the block's top.
const above = (sel, ceiling) => {
  const top = Math.max(ceiling, nav.getBoundingClientRect().bottom);
  const bottom = rect(sel).top - GAP;
  return { x: window.innerWidth / 2, y: (top + bottom) / 2, w: window.innerWidth, h: Math.max(0, bottom - top) };
};
// Free column beside a text block (left of it in Arabic, right of it in English);
// on phones, the space above it inside its section.
const beside = (sel) => {
  const r = rect(sel);
  const w = window.innerWidth;
  if (w < PHONE) return above(sel, document.querySelector(sel).closest('section').getBoundingClientRect().top);
  const [l, rr] = isRTL() ? [0, r.left - GAP] : [r.right + GAP, w];
  return { x: (l + rr) / 2, y: r.top + r.height / 2, w: Math.max(0, rr - l), h: Math.max(r.height, window.innerHeight * 0.5) };
};
const ANCHORS = {
  hero: () => above('.hero__copy', 0),
  story: () => beside('.story .panel__copy'),
  // small accent in the corner opposite the heading
  collections: () => { const r = rect('.collections .section-head'); const w = window.innerWidth; return { x: isRTL() ? w * 0.14 : w * 0.86, y: r.top + r.height / 2, w: Math.max(w * 0.18, 90), h: r.height * 1.5 }; },
  craft: () => beside('.craft .panel__copy'),
  bridal: () => above('.bridal__copy', rect('.bridal').top),
  visit: () => beside('.visit .panel__copy'),
};
// Text the ring must never cover.
const COPY = ['.hero__copy', '.story .panel__copy', '.collections .section-head', '.cards',
  '.craft .panel__copy', '.bridal__copy', '.visit .panel__copy'].map((s) => document.querySelector(s));
const distToRect = (x, y, r) => Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom));
const MARGIN = 12;

const quadInOut = (p) => (p < 0.5 ? 2 * p * p : 1 - 2 * (1 - p) * (1 - p));
const STATE_KEYS = Object.keys(STATES.hero);
const BOX_KEYS = ['x', 'y', 'w', 'h'];
const SCRUB = 0.4;              // seconds to catch up with the scroll
const progress = sections.map(() => 0);
const canvas = document.getElementById('ring-canvas');
let ringOpacity = 1;
const entrance = { k: 0, spin: -Math.PI * 2 }; // ring grows + spins in; played by the intro timeline

gsap.ticker.add((_time, deltaMs) => {
  const vh = window.innerHeight;
  // time-based smoothing (same feel at 60 or 120 Hz); none under reduced motion
  const follow = reduceMotion ? 1 : 1 - Math.exp(-(deltaMs / 1000) / SCRUB);
  const state = { ...STATES[sections[0].dataset.ring] };
  const box = ANCHORS[sections[0].dataset.ring]();
  for (let i = 1; i < sections.length; i++) {
    progress[i] += (handovers[i].progress - progress[i]) * follow;
    if (progress[i] < 1e-4) continue;
    const k = quadInOut(progress[i]);
    const to = STATES[sections[i].dataset.ring];
    const next = ANCHORS[sections[i].dataset.ring]();
    STATE_KEYS.forEach((key) => { state[key] += (to[key] - state[key]) * k; });
    BOX_KEYS.forEach((key) => { box[key] += (next[key] - box[key]) * k; });
  }
  box.y = Math.min(vh * 0.88, Math.max(vh * 0.12, box.y));

  // Collision guard: largest radius around the centre that stays clear of text and the nav.
  const navBottom = nav.getBoundingClientRect().bottom;
  box.ceil = navBottom;
  let free = box.y - navBottom;
  for (const el of COPY) {
    const r = el.getBoundingClientRect();
    if (r.bottom > 0 && r.top < vh) free = Math.min(free, distToRect(box.x, box.y, r));
  }
  box.r = Math.max(0, free - MARGIN);

  // Behind text the ring dims, especially over contact details, so the words stay easy to read.
  const ringR = ring.footprint?.r;
  const clear = ringR ? Math.min(1, Math.max(0, box.r / ringR)) : 1;
  const minimum = 0.5 - 0.45 * progress[progress.length - 1];
  const targetOpacity = minimum + (1 - minimum) * clear * clear * (3 - 2 * clear);
  ringOpacity += (targetOpacity - ringOpacity) * follow;
  canvas.style.opacity = ringOpacity.toFixed(3);

  Object.assign(ring.state, state, { s: state.s * entrance.k, ry: state.ry + entrance.spin });
  ring.anchor = box;
});

// ---------- Reveals ----------
gsap.utils.toArray('[data-reveal]').forEach((el) => {
  if (el.closest('.hero')) return;
  gsap.from(el, {
    y: 50, opacity: 0, duration: 1.1, ease: 'power3.out',
    scrollTrigger: { trigger: el, start: 'top 88%' },
  });
});

// Cards rise in flat (no 3D tilt) and always end exactly in place, so the row stays aligned.
gsap.from('[data-card]', {
  y: 40, opacity: 0, duration: 0.9, ease: 'power3.out', stagger: 0.08, clearProps: 'transform,opacity',
  scrollTrigger: { trigger: '.cards', start: 'top 85%', once: true },
});

// 3D pieces on the collection cards. Each card already shows a still of its piece, so the live
// 3D is an upgrade, skipped where it would cost more than it gives: data saver, slow (2G/3G)
// connections, and reduced motion (a piece that does not turn looks just like its still).
// The model files download (low priority) while the intro plays, without holding the intro up;
// the GPU side starts once the hero has settled (idle) or as soon as the grid comes near.
const cardGrid = document.querySelector('.cards');
const conn = navigator.connection;
const lowData = !!conn && (conn.saveData || /2g|3g/.test(conn.effectiveType || ''));
const cardJewels = cardGrid && !reduceMotion && !lowData;
let startCardJewels = () => {};
if (cardJewels) {
  let started = false;
  const start = () => {
    if (started) return;
    started = true;
    import('./card-jewels.js')
      .then((m) => { near.disconnect(); m.initCardJewels(cardGrid, { reduceMotion }); })
      .catch(() => { started = false; }); // try again when the grid next comes near
  };
  const near = new IntersectionObserver(([e]) => { if (e.isIntersecting) start(); }, { rootMargin: '600px 0px' });
  near.observe(cardGrid);
  startCardJewels = () => (window.requestIdleCallback ? requestIdleCallback(start, { timeout: 600 }) : setTimeout(start, 300));
}
function prefetchCardJewels() {
  if (!cardJewels) return;
  const base = import.meta.env.BASE_URL;
  const models = [...cardGrid.querySelectorAll('[data-card][data-model]')]
    .map((card) => base + card.dataset.model);
  prefetchJewels(models);
  import('./card-jewels.js').catch(() => {}); // fetch the code too (runs nothing until started)
}

// Bridal headline scales in as the ring takes centre stage
gsap.fromTo('.bridal .h2--xl', { scale: 0.85, letterSpacing: '0.2em' }, {
  scale: 1, letterSpacing: '0em', ease: 'none',
  scrollTrigger: { trigger: '.bridal', start: 'top bottom', end: 'center center', scrub: true },
});

// Use the light navigation across the ivory collections and craft sections.
// (only over the solid cream, not its dark fade-in/fade-out edges)
const craftEl = document.querySelector('.craft');
const craftFade = () => parseFloat(getComputedStyle(craftEl).paddingTop) * 0.7;
ScrollTrigger.create({
  trigger: '.collections',
  endTrigger: craftEl,
  start: 'top 48px',
  end: () => `bottom-=${craftFade()} 60px`,
  invalidateOnRefresh: true,
  toggleClass: { targets: '#nav', className: 'nav--light' },
});

// Marquee: constant drift, sped up by scroll velocity
const marquee = gsap.to('#marquee', { xPercent: -33.333, duration: 28, ease: 'none', repeat: -1 });
if (lenis) {
  lenis.on('scroll', ({ velocity }) => {
    gsap.to(marquee, { timeScale: 1 + Math.min(Math.abs(velocity) * 0.25, 6), duration: 0.3, overwrite: true });
  });
}

// Nav background after leaving the top
ScrollTrigger.create({
  start: 40, end: 'max',
  onToggle: (self) => document.getElementById('nav').classList.toggle('nav--solid', self.isActive),
});

// ---------- Intro ----------
const bar = document.getElementById('loader-bar');
const intro = gsap.timeline({ paused: true });
intro
  .to(bar, { scaleX: 1, duration: 0.9, ease: 'power2.inOut' })
  .to('#loader', { opacity: 0, duration: 0.7, ease: 'power2.out', onComplete: () => { document.getElementById('loader')?.remove(); startCardJewels(); } })
  .to(entrance, { k: 1, spin: 0, duration: 2.2, ease: 'expo.out' }, '-=0.5')
  .from('.hero [data-reveal]', { y: 40, opacity: 0, duration: 1.2, ease: 'power3.out', stagger: 0.15 }, '-=1.7')
  .from('.nav, .scroll-cue', { opacity: 0, duration: 1 }, '-=1');

// never leave the loader up: if fonts or the hero stall, open the site anyway after 4 s
Promise.race([Promise.all([document.fonts.ready, ring.ready()]), new Promise((r) => setTimeout(r, 4000))]).then(() => {
  ScrollTrigger.refresh();
  prefetchCardJewels();
  if (reduceMotion) {
    intro.progress(1);
  } else {
    intro.play();
  }
});
