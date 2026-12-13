import * as THREE from 'three';

// Engraving for the bangles, drawn in the browser as tiling normal maps (no image downloads).
// One tile = one repeat around the band. u: 0..1 along the band, v: 0.1..0.9 across the outer
// face (v < 0.1 is the plain inner surface). Heights are 0..1; the normal map is their slope.

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const groove = (dist, w) => Math.exp(-((dist / w) ** 2));

/** Beaded borders along both edges of the outer face, shared by every pattern. */
function borders(u, y, beadsPerTile) {
  const edge = Math.abs(y) - 0.86;                       // y: -1..1 across the face
  const bead = 0.5 + 0.5 * Math.cos(2 * Math.PI * u * beadsPerTile);
  const rail = groove(Math.abs(y) - 0.74, 0.025);        // engraved line inside the beads
  return groove(edge, 0.07) * (0.45 + 0.55 * bead) - 0.6 * rail;
}

const PATTERNS = {
  // interlaced ogee lattice (two phase-shifted wave families) with a dot in every cell
  ogee(u, y) {
    if (Math.abs(y) > 0.7) return borders(u, y, 6);
    const a = Math.sin(2 * Math.PI * u) * 0.62;
    const d1 = Math.abs(y - a), d2 = Math.abs(y + a);
    const lines = Math.max(groove(d1, 0.085), groove(d2, 0.085));
    const cell = groove(Math.hypot((u % 0.5) - 0.25, y * 0.5) , 0.05);
    return 0.55 - 0.8 * lines + 0.35 * cell;
  },
  // six-petal rosette per tile, leaves between, on a lightly hammered ground
  rosette(u, y) {
    if (Math.abs(y) > 0.7) return borders(u, y, 5);
    const x = (u - 0.5) * 1.6, r = Math.hypot(x, y), phi = Math.atan2(y, x);
    const petal = 0.6 * (0.55 + 0.45 * Math.abs(Math.cos(3 * phi)));
    const inside = 1 - smooth(petal - 0.04, petal + 0.02, r);
    const outline = groove(r - petal, 0.04);
    const heart = groove(r, 0.07);
    const lx = Math.abs(u - 0.5) > 0.36 ? (Math.abs(u - 0.5) - 0.5) * 2.2 : 9;
    const leaf = 1 - smooth(0.06, 0.1, Math.abs(lx) + Math.abs(y) * 0.35);
    return 0.35 + 0.35 * inside - 0.5 * outline + 0.4 * heart + 0.3 * leaf;
  },
  // twisted rope: diagonal flutes, rounded
  rope(u, y) {
    if (Math.abs(y) > 0.78) return borders(u, y, 4);
    const t = (((u * 2 + y * 0.7) % 1) + 1) % 1;
    return 0.5 + 0.25 * Math.cos(2 * Math.PI * t) * (1 - smooth(0.6, 0.78, Math.abs(y)));
  },
};

const cache = new Map();

/** Normal map for a pattern name (e.g. "ogee"), size w x h, cached. */
export function patternNormalMap(name, w = 512, h = 256) {
  if (cache.has(name)) return cache.get(name);
  const fn = PATTERNS[name];
  if (!fn) return null;
  const H = new Float32Array(w * h);
  for (let j = 0; j < h; j++) {
    const v = (j + 0.5) / h;                          // canvas row 0 = v 0 (flipY off)
    for (let i = 0; i < w; i++) {
      const u = (i + 0.5) / w;
      H[j * w + i] = v < 0.1 || v > 0.9 ? 0.5 : fn(u, ((v - 0.1) / 0.8) * 2 - 1);
    }
  }
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = h;
  const ctx = cv.getContext('2d');
  const img = ctx.createImageData(w, h);
  const strength = 3.0;
  for (let j = 0; j < h; j++) {
    for (let i = 0; i < w; i++) {
      const hl = H[j * w + ((i - 1 + w) % w)], hr = H[j * w + ((i + 1) % w)];
      const hd = H[Math.max(0, j - 1) * w + i], hu = H[Math.min(h - 1, j + 1) * w + i];
      const n = new THREE.Vector3((hl - hr) * strength, (hd - hu) * strength, 1).normalize();
      const k = 4 * (j * w + i);
      img.data[k] = (n.x * 0.5 + 0.5) * 255;
      img.data[k + 1] = (n.y * 0.5 + 0.5) * 255;
      img.data[k + 2] = (n.z * 0.5 + 0.5) * 255;
      img.data[k + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(cv);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.flipY = false;
  tex.colorSpace = THREE.NoColorSpace;
  tex.anisotropy = 8;
  cache.set(name, tex);
  return tex;
}
