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

test('CSP blocks inline and third-party scripts', () => {
  assert.match(CSP, /script-src 'self'(;|$)/);
  assert.match(CSP, /object-src 'none'/);
  assert.doesNotMatch(CSP, /unsafe-inline|unsafe-eval/);
});
