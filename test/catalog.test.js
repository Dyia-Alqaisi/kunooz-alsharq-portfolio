import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validateCatalog, renderCollectionPage, renderHomeCards, esc } from '../build/catalog.js';
import { CSP } from '../build/vite-plugins.js';

const cols = [
  { slug: 'rings', order: 1, name: { ar: 'الخواتم', en: 'Rings' }, tagline: { ar: 'خواتم', en: 'Rings' } },
  { slug: 'sets', order: 2, name: { ar: 'الأطقم', en: 'Sets' }, tagline: { ar: 'أطقم', en: 'Sets' } },
];
const piece = (over = {}) => ({
  file: `${over.id ?? 'ring-001'}.json`,
  data: { id: 'ring-001', collection: 'rings', name: { ar: 'خاتم', en: 'Ring' }, image: 'catalog/ring-001.jpg', karat: '18', ...over },
});

test('escapes HTML special characters', () => {
  assert.equal(esc(`<script>"x"&'y'</script>`), '&lt;script&gt;&quot;x&quot;&amp;&#39;y&#39;&lt;/script&gt;');
});

test('valid catalog passes and hides sold pieces', () => {
  const c = validateCatalog(cols, [piece(), piece({ id: 'ring-002', sold: true })]);
  assert.equal(c.collections.length, 2);
  assert.deepEqual(c.pieces.map((p) => p.id), ['ring-001']);
});

test('rejects unsafe or wrong data', () => {
  const bad = [
    [{ image: 'javascript:alert(1)' }, /image/],
    [{ image: 'https://evil.example/x.jpg' }, /image/],
    [{ image: 'catalog/../../secret.jpg' }, /image/],
    [{ collection: 'shoes' }, /collection/],
    [{ karat: '99' }, /karat/],
    [{ id: 'Ring 1' }, /id/],
    [{ name: { ar: '', en: 'x' } }, /name\.ar/],
  ];
  for (const [over, re] of bad) assert.throws(() => validateCatalog(cols, [piece(over)]), re, JSON.stringify(over));
  assert.throws(() => validateCatalog([...cols, cols[0]], []), /twice/);
  assert.throws(() => validateCatalog(cols, [piece()], { imageExists: () => false }), /not found/);
});

test('rendered page escapes catalog text', () => {
  const c = validateCatalog(cols, [piece({ name: { ar: '<img src=x onerror=alert(1)>', en: '"><script>' } })]);
  const html = renderCollectionPage(c.collections[0], c);
  assert.ok(!html.includes('<img src=x'));
  assert.ok(!html.includes('"><script>'));
  assert.ok(html.includes('&lt;img src=x onerror=alert(1)&gt;'));
  assert.match(html, /rel="noopener noreferrer"/);
  assert.match(html, /aria-current="page"/);
});

test('empty collection shows the WhatsApp fallback', () => {
  const c = validateCatalog(cols, []);
  const html = renderCollectionPage(c.collections[1], c);
  assert.match(html, /data-i18n="page\.empty"/);
  assert.doesNotMatch(html, /class="grid"/);
});

test('home cards link to every collection page', () => {
  const html = renderHomeCards(validateCatalog(cols, []).collections);
  assert.match(html, /href="collections\/rings\/"/);
  assert.match(html, /href="collections\/sets\/"/);
});

test('home cards show the 3D still when one exists, else the photo', () => {
  const { collections } = validateCatalog(cols, []);
  const html = renderHomeCards(collections, [], { stillExists: (slug) => slug === 'rings' });
  assert.match(html, /card__media--3d"><img class="card__still" src="\/3d\/stills\/rings\.webp"/);
  assert.equal((html.match(/card__still/g) || []).length, 1);
});

test('CSP blocks inline and third-party scripts', () => {
  // only our own scripts; WebAssembly is allowed for the Draco decoder (3D card models)
  assert.match(CSP, /script-src 'self' 'wasm-unsafe-eval'(;|$)/);
  assert.match(CSP, /object-src 'none'/);
  assert.doesNotMatch(CSP, /unsafe-inline|'unsafe-eval'/);
});

test('accepts a piece saved from the admin page', () => {
  const c = validateCatalog(cols, [{
    file: 'rings-a1b2c3.json',
    data: { collection: 'rings', name: { ar: 'خاتم', en: 'Ring' }, image: '/catalog/20261209-a1b2.webp',
      karat: '', weight: '', order: null, alt: { ar: '', en: '' }, sold: false },
  }]);
  assert.equal(c.pieces[0].id, 'rings-a1b2c3');
  assert.equal(c.pieces[0].image, 'catalog/20261209-a1b2.webp');
  assert.equal(c.pieces[0].karat, null);
  assert.equal(c.pieces[0].alt, null);
  assert.throws(() => validateCatalog(cols, [{ file: 'x.json', data: { collection: 'rings', name: { ar: 'a', en: 'b' }, image: '//evil.example/catalog/x.jpg' } }]), /image/);
});

test('several photos per piece, collection covers', () => {
  const c = validateCatalog(
    [{ ...cols[0], cover: '/catalog/cover.webp' }, cols[1]],
    [piece({ images: ['/catalog/a.webp', 'catalog/b.webp'] }), piece({ id: 'set-001', collection: 'sets', image: 'catalog/s.jpg' })],
  );
  assert.deepEqual(c.pieces.find((p) => p.id === 'ring-001').images, ['catalog/a.webp', 'catalog/b.webp']);
  assert.equal(c.collections[0].cover, 'catalog/cover.webp');
  const home = renderHomeCards(c.collections, c.pieces);
  assert.match(home, /src="catalog\/cover\.webp"/);   // cover wins
  assert.match(home, /src="catalog\/s\.jpg"/);        // no cover: first piece photo
  const page = renderCollectionPage(c.collections[0], c);
  assert.match(page, /data-gallery="\.\.\/\.\.\/catalog\/a\.webp\|\.\.\/\.\.\/catalog\/b\.webp"/);
  assert.throws(() => validateCatalog(cols, [piece({ images: Array(11).fill('catalog/a.jpg') })]), /at most 10/);
  assert.throws(() => validateCatalog(cols, [piece({ images: ['catalog/a.jpg', 'javascript:x'] })]), /images\[1\]/);
  assert.throws(() => validateCatalog([{ ...cols[0], cover: 'https://evil.example/x.jpg' }], []), /cover/);
});
