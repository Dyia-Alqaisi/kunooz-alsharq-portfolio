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

// Photo viewer: pieces with more than one photo get a button; it opens a full-screen
// viewer you can swipe (phone) or step through with the arrows / keyboard (desktop).
const viewer = document.createElement('dialog');
viewer.className = 'viewer';
viewer.innerHTML = `
  <div class="viewer__track" tabindex="0"></div>
  <button class="viewer__btn viewer__close" type="button" aria-label="Close">×</button>
  <button class="viewer__btn viewer__prev" type="button" aria-label="Previous photo">‹</button>
  <button class="viewer__btn viewer__next" type="button" aria-label="Next photo">›</button>
  <p class="viewer__count" dir="ltr" aria-live="polite"></p>`;
document.body.append(viewer);
const track = viewer.querySelector('.viewer__track');
const count = viewer.querySelector('.viewer__count');
const current = () => Math.round(Math.abs(track.scrollLeft) / track.clientWidth);
const go = (i) => {
  const slides = track.children;
  const n = Math.max(0, Math.min(slides.length - 1, i));
  slides[n]?.scrollIntoView({ behavior: 'smooth', inline: 'start', block: 'nearest' });
};
track.addEventListener('scroll', () => { count.textContent = `${current() + 1} / ${track.children.length}`; }, { passive: true });
// In RTL the "next" photo is to the left, so the arrows follow the reading direction.
viewer.querySelector('.viewer__next').addEventListener('click', () => go(current() + 1));
viewer.querySelector('.viewer__prev').addEventListener('click', () => go(current() - 1));
viewer.querySelector('.viewer__close').addEventListener('click', () => viewer.close());
viewer.addEventListener('click', (e) => { if (e.target === viewer) viewer.close(); });
viewer.addEventListener('keydown', (e) => {
  const rtl = document.documentElement.dir === 'rtl';
  if (e.key === 'ArrowRight') go(current() + (rtl ? -1 : 1));
  if (e.key === 'ArrowLeft') go(current() + (rtl ? 1 : -1));
});
viewer.addEventListener('close', () => { track.replaceChildren(); document.documentElement.style.overflow = ''; });

document.querySelectorAll('.piece__more').forEach((btn) => {
  btn.addEventListener('click', () => {
    const alt = btn.closest('.piece').querySelector('img').alt;
    track.replaceChildren(...btn.dataset.gallery.split('|').map((src, i) => {
      const fig = document.createElement('figure');
      const img = new Image();
      img.src = src; img.alt = i === 0 ? alt : ''; img.decoding = 'async';
      if (i > 1) img.loading = 'lazy';
      fig.append(img);
      return fig;
    }));
    document.documentElement.style.overflow = 'hidden';
    viewer.showModal();
    track.scrollLeft = 0;
    count.textContent = `1 / ${track.children.length}`;
    track.focus();
  });
});
