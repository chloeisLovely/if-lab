(() => {
  'use strict';
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('[data-gallery]').forEach(gallery => {
    const parent = gallery.parentElement;
    const controls = parent.querySelector('.gallery-controls');
    if (!controls) return;
    const prev = controls.querySelector('[data-gallery-prev]');
    const next = controls.querySelector('[data-gallery-next]');
    const update = () => {
      const max = gallery.scrollWidth - gallery.clientWidth;
      controls.hidden = max < 4;
      prev.disabled = gallery.scrollLeft <= 3;
      next.disabled = gallery.scrollLeft >= max - 3;
    };
    const step = (direction) => {
      const slide = gallery.querySelector('.field-slide');
      if (!slide) return;
      const gap = parseFloat(getComputedStyle(gallery).columnGap) || 0;
      gallery.scrollBy({left: direction * (slide.getBoundingClientRect().width + gap), behavior: reduced ? 'instant' : 'smooth'});
    };
    prev.addEventListener('click', () => step(-1));
    next.addEventListener('click', () => step(1));
    gallery.addEventListener('scroll', update, {passive: true});
    gallery.addEventListener('keydown', e => {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault(); step(e.key === 'ArrowLeft' ? -1 : 1);
      }
    });
    if ('ResizeObserver' in window) new ResizeObserver(update).observe(gallery);
    else window.addEventListener('resize',update,{passive:true});
    update();
  });
})();
