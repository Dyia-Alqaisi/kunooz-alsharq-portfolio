// Collection pages: static HTML from build/catalog.js. No 3D here, so they load fast on phones.
import { initI18n } from './i18n.js';

initI18n();

// Fade pieces in as they enter the viewport.
const items = document.querySelectorAll('.piece');
if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add('is-in');
      io.unobserve(e.target);
    });
  }, { rootMargin: '0px 0px -8% 0px' });
  items.forEach((el) => { el.classList.add('will-reveal'); io.observe(el); });
}
