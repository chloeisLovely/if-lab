(() => {
  'use strict';
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const en = document.documentElement.lang === 'en';
  const t = (ko, english) => en ? english : ko;
  const menuBtn = $('.menu-toggle'), menu = $('#mobile-menu');
  function closeMenu(returnFocus = false) {
    if (!menu || !menuBtn) return;
    menu.hidden = true; menuBtn.setAttribute('aria-expanded', 'false'); menuBtn.setAttribute('aria-label', t('메뉴 열기','Open menu'));
    if (returnFocus) menuBtn.focus();
  }
  if (menuBtn && menu) {
    menuBtn.addEventListener('click', () => {
      const open = menuBtn.getAttribute('aria-expanded') !== 'true';
      menuBtn.setAttribute('aria-expanded', String(open)); menuBtn.setAttribute('aria-label', open ? t('메뉴 닫기','Close menu') : t('메뉴 열기','Open menu')); menu.hidden = !open;
    });
    $$('a', menu).forEach(a => a.addEventListener('click', () => closeMenu()));
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !menu.hidden) closeMenu(true); });
    document.addEventListener('click', e => { if (!menu.hidden && !menu.contains(e.target) && !menuBtn.contains(e.target)) closeMenu(); });
    window.matchMedia(en ? '(min-width:1101px)' : '(min-width:781px)').addEventListener('change', e => { if (e.matches) closeMenu(); });
  }
  if ($('#year')) $('#year').textContent = new Date().getFullYear();
  const reduced = window.matchMedia('(prefers-reduced-motion:reduce)').matches;
  if ('IntersectionObserver' in window && !reduced) {
    document.documentElement.classList.add('js-reveal');
    const observer = new IntersectionObserver(entries => entries.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('is-visible'); observer.unobserve(e.target); }
    }), {threshold: .06});
    $$('.reveal').forEach(e => observer.observe(e));
  }
  $$('.case-filters button').forEach(button => button.addEventListener('click', () => {
    $$('.case-filters button').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    let count = 0;
    $$('.case-card').forEach(card => {
      card.hidden = !(button.dataset.filter === 'all' || card.dataset.category === button.dataset.filter);
      if (!card.hidden) { count++; card.classList.add('is-visible'); }
    });
    $('#case-status').textContent = `${button.textContent} · ${count}${en ? "" : "건"}`;
  }));
  const form = $('#inquiry-form');
  if (!form) return;
  const service = $('#service'), status = $('#form-status');
  const serviceMap = { ai:'AI·AX 교육 / 워크숍', data:'데이터 분석 / AI 솔루션', learning:'교육과정 / 콘텐츠 개발', future:'항공우주·공학·창업 융합교육', asnm:'ASNM 서비스 문의' };
  const hints = {
    'AI·AX 교육 / 워크숍':'대상자의 AI 활용 경험, 다루고 싶은 실제 업무, 교육 목표를 알려주세요.',
    '데이터 분석 / AI 솔루션':'분석할 데이터의 종류, 해결할 질문, 필요한 결과물을 알려주세요. 개인정보·기밀 원자료는 입력하지 마세요.',
    '교육과정 / 콘텐츠 개발':'교육 대상, 과정의 길이, 필요한 교안·실습 자료를 알려주세요.',
    '항공우주·공학·창업 융합교육':'대상 연령, 관심 주제, 직접 만들어 보고 싶은 프로젝트를 알려주세요.',
    'ASNM 서비스 문의':'ASNM 사용 중 궁금한 점이나 개선 의견을 알려주세요. 개인정보·영업 비밀은 입력하지 마세요.',
    '기타 협업 / 강연':'함께 만들고 싶은 변화와 협업 아이디어를 알려주세요.'
  };
  const englishHints = {
    'AI·AX 교육 / 워크숍':'Tell us about your audience, current AI experience, workplace tasks and learning goals.',
    '데이터 분석 / AI 솔루션':'Describe the data, question and desired output. Please do not share confidential or personal raw data.',
    '교육과정 / 콘텐츠 개발':'Tell us about the audience, course length, lesson materials and exercises you need.',
    '항공우주·공학·창업 융합교육':'Tell us about the age group, areas of interest and hands-on projects.',
    'ASNM 서비스 문의':'Tell us what you want to ask about ASNM. Do not enter personal or confidential business information.',
    '기타 협업 / 강연':'Share your collaboration ideas and the change you want to create.'
  };
  function adaptForm() {
    $('#message').placeholder = (en ? englishHints : hints)[service.value] || (en ? englishHints : hints)['기타 협업 / 강연'];
    const field = $('#participants-field'); field.hidden = service.value === serviceMap.data;
    $('#participants').disabled = field.hidden;
    $('#inquiry-recipient').textContent = service.value === serviceMap.asnm ? t('ASNM 문의: hello.asnm@gmail.com · contact@iflabnext.com','ASNM inquiries: hello.asnm@gmail.com · contact@iflabnext.com') : t('IF LAB 문의: contact@iflabnext.com','IF LAB inquiries: contact@iflabnext.com');
  }
  const selected = serviceMap[new URLSearchParams(location.search).get('service')];
  if (selected) service.value = selected;
  service.addEventListener('change', adaptForm); adaptForm();
  $$('[data-service]').forEach(a => a.addEventListener('click', () => { service.value = a.dataset.service; adaptForm(); }));
  const submit = $('#inquiry-submit');
  const originalLabel = submit.innerHTML;
  let sending = false;
  const setStatus = (message, error = false) => {
    status.textContent = message;
    status.dataset.error = String(error);
  };
  submit.disabled = false;
  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (sending) return;
    if (location.origin !== 'https://iflabnext.com') {
      setStatus(t('공식 홈페이지에서 문의를 보내 주세요: iflabnext.com','Please submit inquiries on our official website: iflabnext.com'), true); return;
    }
    const keys = ['organization','name','email','service','message','schedule','participants','budget'];
    for (const key of ['organization','name','email','message']) form.elements[key].value = form.elements[key].value.trim();
    if (!form.reportValidity()) { setStatus(t('필수 항목과 개인정보 동의를 확인해 주세요.','Please check the required fields and privacy consent.'), true); return; }
    const token = form.querySelector('[name="cf-turnstile-response"]')?.value;
    if (!token) { setStatus(t('보안 확인을 완료한 후 다시 보내 주세요. 확인이 나오지 않으면 잠시 기다려 주세요.','Please complete the security check and try again. If it has not appeared, wait a moment.'), true); return; }
    const payload = Object.fromEntries(keys.map(key => [key, form.elements[key].disabled ? '' : form.elements[key].value.trim()]));
    payload.consent = $('#inquiry-consent').checked;
    payload.token = token;
    sending = true; submit.disabled = true; submit.textContent = t('보내는 중…','Sending…');
    setStatus(t('문의를 전송하고 있습니다.','Sending your inquiry.'));
    try {
      const response = await fetch('https://inquiry.iflabnext.com/api/inquiry', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),credentials:'omit'});
      const result = await response.json();
      if (!response.ok || result.ok !== true) {
        const messages = {rate_limit:t('잠시 후 다시 시도해 주세요.','Please try again shortly.'),verification:t('보안 확인이 만료되었습니다. 다시 확인한 후 보내 주세요.','The security check expired. Please complete it again and resend.'),invalid:t('필수 항목과 입력 내용을 확인해 주세요.','Please check the required fields and your entries.')};
        setStatus(messages[result.code] || t('지금 문의를 보낼 수 없습니다. 입력한 내용은 그대로 유지됩니다. 잠시 후 다시 시도해 주세요.','We could not send your inquiry. Your entries are preserved. Please try again later.'), true);
        return;
      }
      form.reset(); adaptForm();
      setStatus(t('문의가 정상적으로 접수되었습니다. 감사합니다!','Your inquiry has been received. Thank you!'));
      document.dispatchEvent(new Event('iflab-inquiry-sent'));
    } catch {
      setStatus(t('전송 결과를 확인하지 못했습니다. 입력 내용은 유지됩니다. 연결 상태를 확인해 주세요.','We could not confirm the result. Your entries are preserved; please check your connection.'), true);
    } finally {
      sending = false; submit.disabled = false; submit.innerHTML = originalLabel;
      try { window.turnstile?.reset(); } catch {}
    }
  });
})();
