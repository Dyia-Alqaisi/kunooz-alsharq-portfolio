// Catalog: reads content/*.json, validates it, and renders one static page per
// collection (collections/<slug>/index.html) plus the home page cards.
// Everything is rendered at build time and HTML-escaped, so catalog data can
// never inject markup or scripts into the live site.
import fs from 'node:fs';
import path from 'node:path';

export const WHATSAPP = '962797168113';

const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const IMAGE = /^catalog\/[a-z0-9][a-z0-9._-]*\.(?:jpe?g|png|webp|avif)$/i;
const KARAT = /^(?:9|10|14|18|21|22|24)$/;
const WEIGHT = /^\d{1,4}(?:\.\d{1,2})?$/;

// ---------- Escaping ----------
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const esc = (v) => String(v).replace(/[&<>"']/g, (c) => ESC[c]);

// ---------- Validation ----------
function text(v, where, max) {
  if (typeof v !== 'string' || !v.trim()) throw new Error(`${where}: required text`);
  if (v.length > max) throw new Error(`${where}: longer than ${max} characters`);
  return v.trim();
}
// The admin form saves an untouched optional field as "" (or { ar: "", en: "" }).
const blank = (v) => v == null || v === '' || (typeof v === 'object' && !Array.isArray(v) && Object.values(v).every(blank));
function bilingual(v, where, max, optional = false) {
  if (optional && blank(v)) return null;
  if (!v || typeof v !== 'object') throw new Error(`${where}: needs { ar, en }`);
  return { ar: text(v.ar, `${where}.ar`, max), en: text(v.en, `${where}.en`, max) };
}

// Image paths: catalog/<file>. The admin page saves /catalog/<file>; both are accepted.
const MAX_IMAGES = 10;
function imagePath(v, where, imageExists) {
  const img = typeof v === 'string' ? v.replace(/^\//, '') : v;
  if (typeof img !== 'string' || !IMAGE.test(img) || img.includes('..')) throw new Error(`${where}: must look like catalog/name.jpg`);
  if (!imageExists(img)) throw new Error(`${where}: public/${img} not found`);
  return img;
}

export function validateCatalog(rawCollections, rawPieces, { imageExists = () => true } = {}) {
  if (!Array.isArray(rawCollections) || !rawCollections.length) throw new Error('collections.json: must be a non-empty list');
  const seen = new Set();
  const collections = rawCollections.map((c, i) => {
    const where = `collections.json[${i}]`;
    if (typeof c?.slug !== 'string' || !SLUG.test(c.slug) || c.slug.length > 40) throw new Error(`${where}.slug: lowercase letters, digits and dashes only`);
    if (seen.has(c.slug)) throw new Error(`${where}.slug: "${c.slug}" is used twice`);
    seen.add(c.slug);
    return {
      slug: c.slug,
      order: Number.isFinite(c.order) ? c.order : i,
      name: bilingual(c.name, `${where}.name`, 60),
      tagline: bilingual(c.tagline, `${where}.tagline`, 200),
      cover: blank(c.cover) ? null : imagePath(c.cover, `${where}.cover`, imageExists),
    };
  }).sort((a, b) => a.order - b.order);

  const ids = new Set();
  const pieces = rawPieces.map(({ file, data }) => {
    let p = data;
    const where = `pieces/${file}`;
    if (!p || typeof p !== 'object') throw new Error(`${where}: not a JSON object`);
    // Pieces saved from the admin page have no id: the file name is the id.
    // Images saved there are root-relative (/catalog/x.webp); pages use catalog/x.webp.
    p = { ...p, id: p.id ?? file?.replace(/\.json$/, '') };
    for (const k of ['karat', 'weight', 'order']) if (blank(p[k])) p[k] = null;
    if (typeof p.id !== 'string' || !SLUG.test(p.id) || p.id.length > 60) throw new Error(`${where}.id: lowercase letters, digits and dashes only`);
    if (file && file !== `${p.id}.json`) throw new Error(`${where}: file name must be ${p.id}.json`);
    if (ids.has(p.id)) throw new Error(`${where}.id: "${p.id}" is used twice`);
    ids.add(p.id);
    if (!seen.has(p.collection)) throw new Error(`${where}.collection: "${p.collection}" is not in collections.json`);
    // Photos: `images` (list, first = main photo) from the admin page, or a single `image`.
    const rawImages = Array.isArray(p.images) && p.images.length ? p.images : [p.image];
    if (rawImages.length > MAX_IMAGES) throw new Error(`${where}.images: at most ${MAX_IMAGES} photos`);
    const images = rawImages.map((img, i) => imagePath(img, `${where}.image${rawImages.length > 1 ? `s[${i}]` : ''}`, imageExists));
    if (p.karat != null && !KARAT.test(String(p.karat))) throw new Error(`${where}.karat: one of 9, 10, 14, 18, 21, 22, 24`);
    if (p.weight != null && !WEIGHT.test(String(p.weight))) throw new Error(`${where}.weight: grams, e.g. 3.25`);
    if (p.sold != null && typeof p.sold !== 'boolean') throw new Error(`${where}.sold: true or false`);
    return {
      id: p.id,
      collection: p.collection,
      name: bilingual(p.name, `${where}.name`, 80),
      alt: bilingual(p.alt, `${where}.alt`, 160, true),
      image: images[0],
      images,
      karat: p.karat != null ? String(p.karat) : null,
      weight: p.weight != null ? String(p.weight) : null,
      sold: p.sold === true,
      order: Number.isFinite(p.order) ? p.order : 9999,
    };
  });

  return { collections, pieces: pieces.filter((p) => !p.sold).sort((a, b) => a.order - b.order || a.id.localeCompare(b.id)) };
}

export function loadCatalog(root) {
  const dir = path.join(root, 'content');
  const readJson = (file) => {
    try { return JSON.parse(fs.readFileSync(file, 'utf8').replace(/^﻿/, '')); } // tolerate Windows BOM
    catch (e) { throw new Error(`${path.relative(root, file)}: invalid JSON (${e.message})`); }
  };
  const piecesDir = path.join(dir, 'pieces');
  const files = fs.existsSync(piecesDir) ? fs.readdirSync(piecesDir).filter((f) => f.endsWith('.json')).sort() : [];
  return validateCatalog(
    readJson(path.join(dir, 'collections.json')),
    files.map((file) => ({ file, data: readJson(path.join(piecesDir, file)) })),
    { imageExists: (img) => fs.existsSync(path.join(root, 'public', img)) },
  );
}

// ---------- Rendering ----------
// Bilingual data text: Arabic in the page, English in data-en (swapped with textContent).
const bi = (tag, v, cls = '') => `<${tag}${cls ? ` class="${cls}"` : ''} data-en="${esc(v.en)}">${esc(v.ar)}</${tag}>`;

const LOGO_SYMBOL = `<svg class="sr-symbols" width="0" height="0" aria-hidden="true">
    <symbol id="logo-mark" viewBox="0 0 64 80">
      <path d="M20 6h24l8 9-20 16-20-16z" fill="currentColor" />
      <path d="M20 6l6 9h12l6-9M12 15h40M26 15l6 16 6-16" fill="none" stroke="var(--bg)" stroke-width="1.4" />
      <circle cx="32" cy="52" r="22" fill="none" stroke="currentColor" stroke-width="3" />
      <circle cx="32" cy="52" r="17" fill="none" stroke="currentColor" stroke-width="1" />
      <text x="32" y="60" text-anchor="middle" font-family="Cormorant Garamond, serif" font-style="italic" font-size="22" fill="currentColor">K</text>
    </symbol>
  </svg>`;

// Card photo: a still of the collection's 3D piece (shown instantly, then the live 3D fades in over it),
// else the collection's cover, else the first piece's main photo, else a placeholder.
export const stillPath = (slug) => `/3d/stills/${slug}.webp`;
export function renderHomeCards(collections, pieces = [], { stillExists = () => false, version = () => '' } = {}) {
  return collections.map((c) => {
    const img = c.cover ?? pieces.find((p) => p.collection === c.slug)?.image;
    const model = `3d/${c.slug}.glb`;
    const media = stillExists(c.slug)
      ? `<div class="card__media card__media--photo card__media--3d"><img class="card__still" src="${esc(stillPath(c.slug) + version(stillPath(c.slug)))}" alt="" loading="lazy" decoding="async" width="640" height="640" /></div>`
      : img
      ? `<div class="card__media card__media--photo"><img src="${esc(img)}" alt="" loading="lazy" decoding="async" width="800" height="1000" /></div>`
      : '<div class="card__media" data-placeholder><span data-i18n="placeholder">صورة المنتج الحقيقية قريباً</span></div>';
    return `
        <a class="card" data-card data-model="${esc(model + version(model))}" href="collections/${c.slug}/">
          ${media}
          ${bi('h3', c.name, 'card__title')}
          ${bi('p', c.tagline, 'card__text')}
          <span class="card__more" data-i18n="col.more">تصفّح المجموعة</span>
        </a>`;
  }).join('');
}

// ---------- Social links ----------
// DEMO: url null = account not shared yet; the icon shows but links nowhere.
// Fill in each real https:// profile URL once the client sends them.
export const SOCIAL = [
  { id: 'instagram', label: 'Instagram', ar: 'إنستغرام', url: null,
    icon: '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.4" cy="6.6" r="0.6" fill="currentColor"/>' },
  { id: 'facebook', label: 'Facebook', ar: 'فيسبوك', url: null,
    icon: '<path d="M14.5 21v-7.5h2.6l.4-3h-3V8.6c0-.9.3-1.5 1.5-1.5h1.6V4.4A21 21 0 0 0 15.3 4.3c-2.3 0-3.8 1.4-3.8 4v2.2H9v3h2.5V21"/>' },
  { id: 'whatsapp', label: 'WhatsApp', ar: 'واتساب', url: `https://wa.me/${WHATSAPP}`,
    icon: '<path d="M4 20l1.2-4.1A8.5 8.5 0 1 1 8.4 19z"/><path d="M9 8.6c0 3.3 3 6.4 6.4 6.4l1-1.3-2-1-.9.8c-1-.5-1.9-1.4-2.4-2.4l.8-.9-1-2z" fill="currentColor" stroke="none"/>' },
];

// Variants: 'row' = icon circles (hero on phones, footer); 'nav' = compact icons in the
// top bar (tablet/desktop); 'list' = icon + name (visit section, skips WhatsApp,
// which already has its own gold button there).
export function renderSocial(variant = 'row') {
  const links = variant === 'list' ? SOCIAL.filter((s) => s.id !== 'whatsapp') : SOCIAL;
  const items = links.map((s) => {
    const svg = `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${s.icon}</svg>`;
    const name = variant === 'list' ? `<span data-en="${esc(s.label)}">${esc(s.ar)}</span>` : '';
    return s.url
      ? `<a class="social__link" href="${esc(s.url)}" target="_blank" rel="noopener noreferrer" aria-label="${esc(s.label)}">${svg}${name}</a>`
      : `<a class="social__link" role="link" aria-disabled="true" aria-label="${esc(s.label)}" title="${esc(s.label)}">${svg}${name}</a>`;
  });
  return `<nav class="social social--${variant}" aria-label="Social media">${items.join('')}</nav>`;
}

function waLink(piece) {
  const msg = `مرحباً، أود الاستفسار عن القطعة: ${piece.name.ar} (${piece.id})`;
  return `https://wa.me/${WHATSAPP}?text=${encodeURIComponent(msg)}`;
}

function renderPiece(p) {
  const alt = p.alt ?? p.name;
  const meta = [
    p.karat && `<span><span data-i18n="piece.karat">عيار</span> ${esc(p.karat)}</span>`,
    p.weight && `<span>${esc(p.weight)} <span data-i18n="piece.grams">غرام</span></span>`,
  ].filter(Boolean).join('<i aria-hidden="true">·</i>');
  return `
        <li class="piece">
          <figure class="piece__media">
            <img src="../../${esc(p.image)}" alt="${esc(alt.ar)}" data-alt-en="${esc(alt.en)}" loading="lazy" decoding="async" width="800" height="1000" />
            ${p.images.length > 1 ? `<button class="piece__more" type="button" data-gallery="${esc(p.images.map((i) => `../../${i}`).join('|'))}" aria-label="${p.images.length} photos">
              <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="13" height="13" rx="2"/><path d="M4 16V5a1 1 0 0 1 1-1h11"/></svg>${p.images.length}
            </button>` : ''}
          </figure>
          ${bi('h2', p.name, 'piece__name')}
          ${meta ? `<p class="piece__meta">${meta}</p>` : ''}
          <a class="piece__ask" href="${esc(waLink(p))}" target="_blank" rel="noopener noreferrer" data-i18n="piece.ask">استفسر عبر واتساب</a>
        </li>`;
}

export function renderCollectionPage(col, { collections, pieces }) {
  const items = pieces.filter((p) => p.collection === col.slug);
  const others = collections.map((c) =>
    `<a href="../${c.slug}/"${c.slug === col.slug ? ' aria-current="page"' : ''}>${bi('span', c.name)}</a>`);
  const titleAr = `${col.name.ar} | مجوهرات كنوز الشرق`;
  const titleEn = `${col.name.en} | Kunooz Al-Sharq Jewellery`;

  const body = items.length
    ? `<ul class="grid" role="list">${items.map(renderPiece).join('')}
      </ul>`
    : `<div class="empty">
        <p class="lead" data-i18n="page.empty">نضيف قطع هذه المجموعة قريباً. تواصلوا معنا لمعرفة المتوفر في المعرض.</p>
        <a class="btn btn--gold" href="https://wa.me/${WHATSAPP}" target="_blank" rel="noopener noreferrer" data-i18n="visit.wa">تواصل عبر واتساب</a>
      </div>`;

  return `<!doctype html>
<html lang="ar" dir="rtl" data-title-ar="${esc(titleAr)}" data-title-en="${esc(titleEn)}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${esc(titleAr)}</title>
  <meta name="description" content="${esc(col.tagline.ar)} — مجوهرات كنوز الشرق، ماركا الشمالية، عمّان." />
  <meta name="theme-color" content="#0b0906" />
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Ccircle cx='32' cy='40' r='18' fill='none' stroke='%23c9a15e' stroke-width='4'/%3E%3Cpath d='M22 14h20l6 7-16 12-16-12z' fill='%23c9a15e'/%3E%3C/svg%3E" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=Jost:wght@300;400;500&family=Tajawal:wght@300;400;500&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/src/style.css" />
</head>
<body class="sub">
  ${LOGO_SYMBOL}

  <header class="nav nav--solid" id="nav">
    <a href="../../" class="nav__brand" aria-label="Kunooz Al-Sharq Jewellery">
      <svg class="nav__mark" viewBox="0 0 64 80" aria-hidden="true"><use href="#logo-mark" /></svg>
      <span class="nav__name" data-i18n="brand">مجوهرات كنوز الشرق</span>
    </a>
    ${renderSocial('nav')}
    <button class="nav__lang" id="lang-toggle" type="button" aria-label="Switch language">EN</button>
  </header>

  <main class="page" id="content">
    <nav class="crumbs" aria-label="Breadcrumb">
      <a href="../../" data-i18n="page.home">الرئيسية</a>
      <span aria-hidden="true">/</span>
      <a href="../../#collections" data-i18n="nav.collections">المجموعات</a>
      <span aria-hidden="true">/</span>
      <span aria-current="page" data-en="${esc(col.name.en)}">${esc(col.name.ar)}</span>
    </nav>

    <header class="page-head">
      ${bi('h1', col.name, 'h2 page-head__title')}
      ${bi('p', col.tagline, 'lead')}
      ${renderSocial('row')}
    </header>

    <nav class="chips" aria-label="Collections">
      ${others.join('\n      ')}
    </nav>

    ${body}
  </main>

  <footer class="footer">
    <svg class="footer__mark" viewBox="0 0 64 80" aria-hidden="true"><use href="#logo-mark" /></svg>
    ${renderSocial()}
    <p data-i18n="footer">© مجوهرات كنوز الشرق — عمّان، الأردن</p>
  </footer>

  <script type="module" src="/src/collection.js"></script>
</body>
</html>
`;
}

// Writes collections/<slug>/index.html (generated, gitignored). Returns the catalog.
export function generatePages(root) {
  const catalog = loadCatalog(root);
  const outDir = path.join(root, 'collections');
  fs.rmSync(outDir, { recursive: true, force: true });
  for (const col of catalog.collections) {
    fs.mkdirSync(path.join(outDir, col.slug), { recursive: true });
    fs.writeFileSync(path.join(outDir, col.slug, 'index.html'), renderCollectionPage(col, catalog));
  }
  return catalog;
}
