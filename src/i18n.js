// Arabic is the source text in the HTML; English mirrors it.
// - [data-i18n]: fixed UI strings, English below (trusted, may contain <br />).
// - [data-en]: catalog text, swapped with textContent only (never parsed as HTML).
// - [data-alt-en]: image alt text.
const en = {
  brand: 'Kunooz Al-Sharq',
  'nav.story': 'Story',
  'nav.collections': 'Collections',
  'nav.craft': 'Craft',
  'nav.visit': 'Visit',
  'hero.eyebrow': 'Amman · Marka Al-Shamaliya',
  'hero.title': 'Kunooz Al-Sharq Jewellery',
  'hero.sub': 'Gold crafted to last — a brilliance that carries the heritage of the East',
  'hero.scroll': 'Scroll',
  marquee: 'Gold ◆ Diamonds ◆ Bridal Sets ◆ Rings ◆ Bracelets ◆ Necklaces ◆',
  'story.eyebrow': 'Our Story',
  'story.title': 'Every piece a treasure, every treasure a story',
  'story.p1': 'In the heart of Marka Al-Shamaliya, we choose our gold with care and present it in designs that join Eastern heritage with modern elegance.',
  'story.p2': 'From the engagement ring to the set of a lifetime, we are with you for your most precious moments.',
  'col.eyebrow': 'Collections',
  'col.title': 'A selection of our treasures',
  'col.more': 'Explore the collection',
  placeholder: 'Real product photo coming soon',
  'craft.eyebrow': 'Craft',
  'craft.title': 'Precision in every detail',
  'craft.1': 'Carefully selected gold',
  'craft.1.t': 'Pieces chosen across different karats to suit every taste.',
  'craft.2': 'Eastern & modern design',
  'craft.2.t': 'From heritage engraving to clean contemporary lines.',
  'craft.3': 'Personal service',
  'craft.3.t': 'We help you choose the right piece for every occasion.',
  'bridal.eyebrow': 'The moment of a lifetime',
  'bridal.title': 'A ring where the promise begins',
  'visit.eyebrow': 'Visit Us',
  'visit.title': 'We look forward to welcoming you',
  'visit.addr': 'Marka Al-Shamaliya, Amman – Jordan<br />After Al-Najmeh traffic lights, next to Fida Pharmacy',
  'visit.showroom': 'Showroom',
  'visit.mobile': 'Mobile',
  'visit.wa': 'Chat on WhatsApp',
  'visit.map': 'View on map',
  'page.home': 'Home',
  'page.empty': 'Pieces in this collection are coming soon. Message us to ask what is in the showroom today.',
  'piece.karat': 'Karat',
  'piece.grams': 'g',
  'piece.ask': 'Ask on WhatsApp',
  footer: '© Kunooz Al-Sharq Jewellery — Amman, Jordan',
};

const ar = {}; // filled from the DOM on first run

export function initI18n(onChange) {
  const root = document.documentElement;
  const keyed = [...document.querySelectorAll('[data-i18n]')];
  const data = [...document.querySelectorAll('[data-en]')];
  const alts = [...document.querySelectorAll('[data-alt-en]')];
  keyed.forEach((n) => { ar[n.dataset.i18n] ??= n.innerHTML; });
  data.forEach((n) => { n.dataset.ar ??= n.textContent; });
  alts.forEach((n) => { n.dataset.altAr ??= n.alt; });
  const titles = {
    ar: root.dataset.titleAr || 'مجوهرات كنوز الشرق | Kunooz Al-Sharq Jewellery',
    en: root.dataset.titleEn || 'Kunooz Al-Sharq Jewellery | مجوهرات كنوز الشرق',
  };

  const btn = document.getElementById('lang-toggle');
  let lang = 'ar';
  try { lang = localStorage.getItem('kunooz-lang') === 'en' ? 'en' : 'ar'; } catch {}

  const apply = (next) => {
    lang = next;
    const isEn = lang === 'en';
    const dict = isEn ? en : ar;
    root.lang = lang;
    root.dir = isEn ? 'ltr' : 'rtl';
    keyed.forEach((n) => { if (dict[n.dataset.i18n]) n.innerHTML = dict[n.dataset.i18n]; });
    data.forEach((n) => { n.textContent = isEn ? n.dataset.en : n.dataset.ar; });
    alts.forEach((n) => { n.alt = isEn ? n.dataset.altEn : n.dataset.altAr; });
    btn.textContent = isEn ? 'عربي' : 'EN';
    document.title = titles[lang];
    try { localStorage.setItem('kunooz-lang', lang); } catch {}
    onChange?.(lang);
  };

  btn.addEventListener('click', () => apply(lang === 'ar' ? 'en' : 'ar'));
  apply(lang);
  return () => lang;
}
