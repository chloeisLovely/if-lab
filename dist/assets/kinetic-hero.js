(() => {
  'use strict';
  const hero = document.querySelector('[data-kinetic-hero]');
  if (!hero) return;
  const toggle = hero.querySelector('[data-motion-toggle]');
  const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  let enabled = !prefersReduced.matches;
  let frame = 0;
  const reset = () => {
    ['--px','--py'].forEach(key => hero.style.setProperty(key,'0px'));
    ['--rx','--ry'].forEach(key => hero.style.setProperty(key,'0deg'));
  };
  const sync = () => {
    hero.dataset.motion = enabled && !prefersReduced.matches ? 'on' : 'off';
    if (toggle) {
      toggle.hidden = prefersReduced.matches;
      toggle.setAttribute('aria-pressed', String(!enabled));
      toggle.querySelector('[data-motion-icon]').textContent = enabled ? 'Ⅱ' : '▶';
      toggle.querySelector('[data-motion-label]').textContent = enabled ? toggle.dataset.pauseLabel : toggle.dataset.playLabel;
    }
    if (!enabled || prefersReduced.matches) reset();
  };
  if (toggle) toggle.addEventListener('click', () => { enabled = !enabled; sync(); });
  hero.addEventListener('pointermove', event => {
    if (!enabled || prefersReduced.matches || !finePointer.matches) return;
    const bounds = hero.getBoundingClientRect();
    const x = Math.max(-1,Math.min(1,(event.clientX - bounds.left) / bounds.width * 2 - 1));
    const y = Math.max(-1,Math.min(1,(event.clientY - bounds.top) / bounds.height * 2 - 1));
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      if (!enabled || prefersReduced.matches) return;
      hero.style.setProperty('--px', (x*16).toFixed(1)+'px');
      hero.style.setProperty('--py', (y*12).toFixed(1)+'px');
      hero.style.setProperty('--rx', (-y*7).toFixed(1)+'deg');
      hero.style.setProperty('--ry', (x*10).toFixed(1)+'deg');
    });
  }, {passive:true});
  hero.addEventListener('pointerleave', () => { cancelAnimationFrame(frame); reset(); }, {passive:true});
  prefersReduced.addEventListener('change', () => { enabled = !prefersReduced.matches; sync(); });
  sync();
})();
