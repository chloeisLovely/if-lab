"""Prepare an isolated public GitHub Pages artifact without changing dist/."""
import argparse
from pathlib import Path
import re
import shutil
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--base-url', default='https://iflabnext.com')
args = parser.parse_args()
base = args.base_url.rstrip('/')
url = urlparse(base)
if url.scheme != 'https' or not url.netloc or url.query or url.fragment:
    raise SystemExit('base-url must be an HTTPS origin and optional path')
output = ROOT / '_site'
if output.exists():
    shutil.rmtree(output)
shutil.copytree(ROOT / 'dist', output)
old = 'https://if-lab-human-potential.glassyharp3.chatgpt.site'
for page in output.glob('*.html'):
    body = page.read_text(encoding='utf-8').replace(old, base)
    if page.name != '404.html':
        body = re.sub(r'<meta name="robots" content="noindex, nofollow">', '', body)
    else:
        # A 404 can be served at any depth; resolve links against the site root.
        body = body.replace('<head>', '<head><base href="' + base + '/">', 1)
    page.write_text(body, encoding='utf-8')
sitemap = output / 'sitemap.xml'
sitemap.write_text(sitemap.read_text().replace(old, base), encoding='utf-8')
# Public crawl preferences: search and AI answers allowed, model training restricted.
robots_policy = (
    '# Content usage preferences: search indexing and AI answers are permitted;\n'
    '# model training is not permitted. These are voluntary crawler directives.\n'
    'User-agent: *\n'
    'Content-Signal: search=yes, ai-input=yes, ai-train=no\n'
    'Allow: /\n\n'
    'User-agent: GPTBot\n'
    'Disallow: /\n\n'
    'User-agent: ClaudeBot\n'
    'Disallow: /\n\n'
    'Sitemap: ' + base + '/sitemap.xml\n'
)
(output / 'robots.txt').write_text(robots_policy, encoding='utf-8')
from urllib.robotparser import RobotFileParser
robots_check = RobotFileParser()
robots_check.parse(robots_policy.splitlines())
for crawler in ('Googlebot', 'Bingbot', 'Yeti', 'OAI-SearchBot', 'PerplexityBot', 'Claude-SearchBot', 'Claude-User'):
    assert robots_check.can_fetch(crawler, base + '/'), 'Unexpected search crawler restriction: ' + crawler
for crawler in ('GPTBot', 'ClaudeBot'):
    assert not robots_check.can_fetch(crawler, base + '/'), 'Training crawler preference missing: ' + crawler
print('PASS: Content Signals and search/training crawler rules validated')
(output / '.nojekyll').touch()
# _headers belongs to a different host, not to GitHub Pages.
(output / '_headers').unlink(missing_ok=True)
print('Prepared GitHub Pages artifact:', output)
print('Base URL:', base)


# Public-site SEO: leave the private preview and its noindex policy untouched.
import html
import json
import xml.etree.ElementTree as ET

person_id = base + '/kyungsim-lee.html#person'
website_id = base + '/#website'
iflab_id = base + '/#iflab'
nolco_id = base + '/impact.html#nolco'
asnm_id = base + '/asnm.html#asnm'
# Public website aliases, not a new legal entity or a brand rename.
brand_aliases = ['IF LAB NEXT', 'iflabnext', 'iflabnext.com']
brand_description = 'IF LAB은 이경심(Chloe Lee)이 이끄는 AI·데이터·기술·교육 융합 브랜드입니다. 공식 웹사이트는 iflabnext.com이며 IF LAB NEXT(iflabnext)는 이 사이트의 검색 식별명입니다.'
brand_description_en = 'IF LAB is an applied AI, data, technology and education brand led by Kyungsim (Chloe) Lee in South Korea. IF LAB NEXT (iflabnext) identifies its official website, iflabnext.com.'
profile_roles = ['IF LAB (ASNM) 대표', 'NOLCO 대표', '코드클럽 코리아 코드@52 융합AI 분과장']
profile_roles_en = ['Head of IF LAB (ASNM)', 'Head of NOLCO', 'Head of the AI Convergence Division, Code@52, Code Club Korea']
topics = ['Artificial Intelligence', 'Generative AI', 'Data Analytics', 'AI Transformation', 'AI Agents', 'Business Automation', 'Curriculum Design', 'Startup Simulation', 'Cybersecurity', 'Digital Ethics', 'Aerospace and Engineering Education', 'Technology Management']
meta_specs = {
    'index.html': ('IF LAB | IF LAB NEXT 공식 홈페이지 · 이경심(Chloe Lee)', brand_description + ' AI·데이터 교육, AX, 업무자동화 및 기술·창업 프로젝트.'),
    'kyungsim-lee.html': ('이경심 (Kyungsim Lee · Chloe Lee) | IF LAB · NOLCO 대표', '이경심의 공식 한글 프로필. IF LAB(ASNM)·NOLCO 대표, 코드클럽한국위원회 융합·AI 분과장. AI·데이터 교육, 업무자동화, 정보보안·디지털 윤리, 항공우주 융합교육과 외부 활동 근거.'),
    'kyungsim-lee-en.html': ('Kyungsim Lee (Chloe Lee) | IF LAB & NOLCO | Official Profile', 'Official profile of Kyungsim (Chloe) Lee, head of IF LAB (ASNM) and NOLCO and AI Convergence Division head at Code Club Korea. Applied AI, data education, automation and technology entrepreneurship.'),
    'services.html': ('AI·데이터 교육, AX·업무자동화 및 융합교육 | IF LAB', '공공기관·기업·대학을 위한 생성형 AI, AI 에이전트, 데이터 분석, 업무자동화 및 항공우주·공학·비즈니스 융합교육과 커리큘럼 개발.'),
    'asnm.html': ('ASNM | AI 기반 창업 의사결정 지원 플랫폼 | IF LAB', '예비·초기 창업자와 스타트업, 창업지원기관을 위한 시장 기회 탐색, 창업 전략 점검, AI 인사이트 및 디지털 트윈 시뮬레이션 서비스.'),
    'impact.html': ('NOLCO(놀코) | AI·SW 융합교육 및 사회적 가치 | IF LAB', 'NOLCO의 AI·SW 융합교육과 지역사회·미래세대 교육 기회 확대 활동. 프로젝트 기반 학습과 기술을 통한 사회적 가치.'),
    'resources.html': ('AI·데이터·창업 실무 무료 자료 | IF LAB Resources', 'AI 업무 혁신 체크리스트, 데이터 기반 의사결정 스타터, 창업 아이디어 검증 캔버스 및 IF LAB 소개서를 PDF와 Markdown으로 제공하는 무료 자료실.'),
    'en.html': ('IF LAB | Applied AI, Data, Technology & Education | Chloe Lee', brand_description_en + ' Discover AI transformation, automation, education, technology entrepreneurship, and collaboration.'),
    'services-en.html': ('AI Training, Data Analytics & Learning Design | IF LAB', 'Tailored practical AI and AX training, data analysis, automation, learning and curriculum design, aerospace and engineering education.'),
    'asnm-en.html': ('ASNM | AI-Powered Startup Decision Support | IF LAB', 'AI insights, market opportunity discovery, strategy review and digital twin simulation for aspiring and early-stage founders, startup teams and entrepreneurship organizations.'),
    'impact-en.html': ('NOLCO | Technology Education & Social Impact | IF LAB', 'NOLCO expands software and AI learning opportunities for communities and future generations.'),
    'resources-en.html': ('Free AI, Data & Startup Resources | IF LAB', 'Explore the IF LAB resource library, with Korean PDF and Markdown templates for AI workflows, data-driven decisions and startup idea validation.'),
}
def set_meta(doc, key, name, value):
    pattern = r'<meta\b[^>]*\b' + key + r'="' + re.escape(name) + r'"[^>]*>'
    tag = '<meta ' + key + '="' + name + '" content="' + html.escape(value, quote=True) + '">'
    if re.search(pattern, doc, flags=re.I):
        return re.sub(pattern, lambda _: tag, doc, count=1, flags=re.I)
    return doc.replace('</head>', tag + '\n</head>', 1)

def add_jsonld(doc, graph):
    payload = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('<', '\\u003c')
    return doc.replace('</head>', '<script type="application/ld+json">' + payload + '</script>\n</head>', 1)

for filename, (title, description) in meta_specs.items():
    page = output / filename
    doc = page.read_text(encoding='utf-8')
    lang = 'en' if filename == 'en.html' or filename.endswith('-en.html') else 'ko'
    page_url = base + ('/' if filename == 'index.html' else '/' + filename)
    doc = re.sub(r'<title>.*?</title>', lambda _: '<title>' + html.escape(title) + '</title>', doc, count=1, flags=re.S)
    for key, name, value in [
        ('name', 'description', description),
        ('property', 'og:type', 'profile' if filename.startswith('kyungsim-lee') else 'website'),
        ('property', 'og:title', title),
        ('property', 'og:description', description),
        ('property', 'og:url', page_url),
        ('property', 'og:site_name', 'IF LAB'),
        ('property', 'og:locale', 'en_US' if lang == 'en' else 'ko_KR'),
        ('property', 'og:image', base + '/assets/og-cover.png'),
        ('name', 'twitter:card', 'summary_large_image'),
        ('name', 'twitter:title', title),
        ('name', 'twitter:description', description),
        ('name', 'twitter:image', base + '/assets/og-cover.png'),
    ]:
        doc = set_meta(doc, key, name, value)

    if filename == 'index.html':
        # Enrich the existing WebSite node, rather than creating a competing one.
        def enrich_website(match):
            data = json.loads(match.group(1))
            if data.get('@type') != 'WebSite':
                return match.group(0)
            data.update({'@id': website_id, 'url': base + '/', 'name': 'IF LAB',
                         'alternateName': brand_aliases, 'description': brand_description,
                         'publisher': {'@id': iflab_id},
                         'about': [{'@id': iflab_id}, {'@id': person_id}]})
            return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
        doc = re.sub(r'<script type="application/ld\+json">(.*?)</script>', enrich_website, doc, flags=re.S)
        # Use existing typography and FAQ components; no new styling or layout.
        lead = '<p class="lead">IF LAB은 서로 다른 세계를 연결합니다.</p>'
        assert lead in doc, 'Brand introduction source changed'
        # The concise corporate introduction remains visible; search aliases are explained in the FAQ.
        doc = doc.replace('Founder · Educator · AI &amp; Technology Innovator', 'IF LAB (ASNM) · NOLCO 대표 | 코드클럽한국위원회 융합·AI 분과장')
        # Extend the existing visible FAQ with concise, factual answers.
        faq = '<div class="faq-list">'
        if faq in doc:
            extra = (
                '<details><summary>IF LAB NEXT 또는 iflabnext는 무엇인가요?</summary>'
                '<p>' + html.escape(brand_description) + ' <a href="kyungsim-lee.html">이경심 공식 프로필</a> · '
                '<a href="kyungsim-lee-en.html" hreflang="en">English profile</a></p></details>'
                '<details><summary>IF LAB, NOLCO, ASNM은 어떤 관계인가요?</summary>'
                '<p>IF LAB은 AI·데이터·기술과 비즈니스를 연결하는 브랜드이며, NOLCO는 AI·SW 교육과 사회적 가치를 실천합니다. '
                'ASNM은 IF LAB의 AI 기반 창업 의사결정 지원 서비스입니다.</p></details>'
            )
            doc = doc.replace(faq, faq + extra, 1)

    if filename == 'kyungsim-lee.html':
        doc = doc.replace('NOLCO 대표이자 IF LAB 브랜드 기획자입니다.', 'IF LAB(ASNM)과 NOLCO의 대표이며 코드클럽한국위원회 융합·AI 분과장입니다. 전문 분야는 AI·데이터 분석, 정보보안·사이버보안, 디지털 윤리, 항공우주·공학 융합교육과 기술경영입니다.')
    if filename == 'kyungsim-lee-en.html':
        doc = doc.replace('NOLCO leader, IF LAB brand creator, and an applied AI · data education strategist based in South Korea.', 'head of IF LAB (ASNM) and NOLCO, and head of the AI Convergence Division at Code Club Korea, based in South Korea. Her fields of practice include AI and data analytics, cybersecurity, digital ethics, aerospace and engineering education, and technology management.')

    if filename.startswith('kyungsim-lee'):
        profile_lang_marker = '<p class="profile-lang">'
        assert profile_lang_marker in doc, 'Profile language navigation source changed'
        alias_intro = ('IF LAB 공식 웹사이트: ' if lang == 'ko' else 'Official IF LAB website: ')
        doc = doc.replace(profile_lang_marker, '<p class="profile-lang">' + alias_intro +
                          '<a href="' + base + ('/en.html' if lang == 'en' else '/') + '">IF LAB NEXT (iflabnext)</a></p>' + profile_lang_marker, 1)
        # Preserve existing independent references and the shared Person identifier.
        def enrich_profile(match):
            data = json.loads(match.group(1))
            if data.get('@type') != 'ProfilePage':
                return match.group(0)
            entity = data['mainEntity']
            entity['jobTitle'] = profile_roles_en if lang == 'en' else profile_roles
            entity['description'] = description + (' IF LAB 공식 웹사이트: IF LAB NEXT (iflabnext.com).' if lang == 'ko' else ' Official IF LAB website: IF LAB NEXT (iflabnext.com).')
            entity['@id'] = person_id
            entity['knowsAbout'] = topics
            entity['worksFor'] = [{'@id': iflab_id}, {'@id': nolco_id}]
            entity['affiliation'] = {'@type': 'Organization', 'name': 'Code Club Korea' if lang == 'en' else '코드클럽한국위원회'}
            data['name'] = title
            data['isPartOf'] = {'@id': website_id}
            data['description'] = description
            data['dateModified'] = '2026-12-14'
            data['inLanguage'] = lang
            return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
        doc = re.sub(r'<script type="application/ld\+json">(.*?)</script>', enrich_profile, doc, flags=re.S)
    else:
        kind = 'CollectionPage' if filename in ('resources.html','resources-en.html') else ('AboutPage' if filename in ('impact.html','impact-en.html') else 'WebPage')
        node = {'@type': kind, '@id': page_url + '#webpage', 'url': page_url, 'name': title,
                'description': description, 'inLanguage': lang, 'isPartOf': {'@id': website_id}}
        if filename in ('index.html','en.html'):
            node['about'] = [{'@id': person_id}, {'@id': iflab_id}, {'@id': nolco_id}, {'@id': asnm_id}]
        elif filename in ('asnm.html','asnm-en.html'):
            node['about'] = {'@id': asnm_id}
        elif filename in ('impact.html','impact-en.html'):
            node['about'] = {'@id': nolco_id}
        else:
            node['about'] = {'@id': iflab_id}
        graph = [node]
        if filename == 'index.html':
            graph += [
                {'@type': 'Organization', '@id': iflab_id, 'name': 'IF LAB', 'alternateName': brand_aliases[:2], 'url': base + '/', 'email': 'contact@iflabnext.com', 'description': brand_description, 'slogan': 'INNOVATION FOR PEOPLE', 'subjectOf': {'@id': website_id}},
                {'@type': 'Organization', '@id': nolco_id, 'name': 'NOLCO', 'alternateName': '놀코', 'url': base + '/impact.html', 'description': 'AI·SW 융합교육 및 사회적 가치 활동'},
                {'@type': 'CreativeWork', '@id': asnm_id, 'name': 'ASNM', 'alternateName': 'Adaptive Startup Navigation Model', 'url': base + '/asnm.html', 'description': 'AI 인사이트와 시뮬레이션을 활용한 창업 의사결정 지원 서비스', 'creator': {'@id': iflab_id}},
            ]
        elif filename == 'asnm.html':
            graph.append({'@type': 'CreativeWork', '@id': asnm_id, 'name': 'ASNM', 'alternateName': 'Adaptive Startup Navigation Model', 'url': page_url, 'description': '예비·초기 창업자, 스타트업 및 창업지원기관을 위한 AI 기반 창업 의사결정 지원 서비스'})
        elif filename == 'impact.html':
            graph.append({'@type': 'Organization', '@id': nolco_id, 'name': 'NOLCO', 'alternateName': '놀코', 'url': page_url})
        doc = add_jsonld(doc, graph)
    page.write_text(doc, encoding='utf-8')

js = output / 'assets' / 'site.js'

# Refresh the profile modification dates in the published sitemap only.
tree = ET.parse(sitemap)
ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
ET.register_namespace('', ns['s'])
for item in tree.getroot().findall('s:url', ns):
    loc = item.find('s:loc', ns)
    if loc is not None and loc.text in tuple(base + suffix for suffix in ('/', '/en.html', '/services.html', '/services-en.html', '/asnm.html', '/asnm-en.html', '/impact.html', '/impact-en.html')):
        modified = item.find('s:lastmod', ns)
        if modified is not None:
            modified.text = '2026-12-17'
    elif loc is not None and loc.text in (base + '/kyungsim-lee.html', base + '/kyungsim-lee-en.html', base + '/resources-en.html'):
        modified = item.find('s:lastmod', ns)
        if modified is not None:
            modified.text = '2026-12-16'
tree.write(sitemap, encoding='utf-8', xml_declaration=True)

# Fail the public deployment if the canonical/indexability/JSON-LD contract breaks.
for filename in meta_specs:
    doc = (output / filename).read_text(encoding='utf-8')
    expected = base + ('/' if filename == 'index.html' else '/' + filename)
    assert '<link rel="canonical" href="' + expected + '">' in doc, filename + ': canonical mismatch'
    assert not re.search(r'<meta[^>]*name="robots"[^>]*noindex', doc, flags=re.I), filename + ': unexpectedly noindex'
    for match in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
        json.loads(match.group(1))
assert 'naver-site-verification' in (output / 'index.html').read_text(encoding='utf-8'), 'Naver verification tag missing'
assert all(item.text and item.text.startswith(base + '/') for item in tree.getroot().findall('s:url/s:loc', ns)), 'Noncanonical sitemap URL'
assert len(tree.getroot().findall('s:url', ns)) == len(meta_specs), 'Unexpected sitemap page count'
assert 'contact@iflabnext.com' in js.read_text(encoding='utf-8')
assert 'hello.asnm@gmail.com' in js.read_text(encoding='utf-8')
for filename in ('index.html', 'asnm.html', 'kyungsim-lee.html', 'kyungsim-lee-en.html', 'en.html', 'asnm-en.html'):
    doc = (output / filename).read_text(encoding='utf-8')
    assert 'https://asnm.iflabnext.com/' in doc, filename + ': official ASNM link missing'
    assert 'chloeislovely.github.io/adaptive-startup-navigation/' not in doc, filename + ': outdated ASNM link'
print('PASS: public SEO, canonical URLs, sitemap, JSON-LD, Naver verification and contact route validated')


# Optional, consent-gated analytics on the official public domain only.
if base == 'https://iflabnext.com':
    analytics_js = r"""
(() => {
  'use strict';
  const id = 'G-ZMDVMTP0KH';
  const key = 'iflab_analytics_consent_v1';
  const en = document.documentElement.lang.startsWith('en');
  const t = (ko, english) => en ? english : ko;
  const pages = new Set(['/', '/index.html', '/services.html', '/asnm.html', '/impact.html', '/resources.html', '/kyungsim-lee.html', '/kyungsim-lee-en.html', '/privacy.html', '/en.html', '/services-en.html', '/asnm-en.html', '/impact-en.html', '/resources-en.html', '/privacy-en.html']);
  if (location.origin !== 'https://iflabnext.com' || !pages.has(location.pathname)) return;
  let choice = null, started = false;
  try { choice = localStorage.getItem(key); } catch (_) {}
  const remember = value => { choice = value; try { localStorage.setItem(key, value); } catch (_) {} };
  const disable = 'ga-disable-' + id;
  window[disable] = choice !== 'granted';
  const denied = {analytics_storage:'denied', ad_storage:'denied', ad_user_data:'denied', ad_personalization:'denied'};
  const canonical = p => p === '/index.html' ? '/' : p;
  let referrer = '';
  try {
    if (document.referrer) {
      const u = new URL(document.referrer);
      if (u.protocol === 'https:' || u.protocol === 'http:') referrer = u.origin + (u.origin === location.origin && pages.has(u.pathname) ? canonical(u.pathname) : '/');
    }
  } catch (_) {}
  const pageInfo = {page_location: location.origin + canonical(location.pathname), page_referrer: referrer};
  function gtag(){ window.dataLayer.push(arguments); }
  function start(){
    if (started || choice !== 'granted') return;
    started = true;
    window[disable] = false;
    window.dataLayer = window.dataLayer || [];
    gtag('consent','default',denied);
    gtag('consent','update',{...denied,analytics_storage:'granted'});
    gtag('js',new Date());
    gtag('set',pageInfo);
    gtag('config',id,{...pageInfo,send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false});
    gtag('event','page_view',pageInfo);
    const tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.append(tag);
  }
  function event(name, params = {}){
    if (started && choice === 'granted') gtag('event',name,{...pageInfo,...params});
  }
  function clearCookies(){
    for (const entry of document.cookie.split(';')){
      const name = entry.split('=')[0].trim();
      if (!/^_ga(?:_|$)/.test(name)) continue;
      for (const domain of ['', '; domain=' + location.hostname, '; domain=.iflabnext.com']){
        document.cookie = name + '=; Max-Age=0; path=/' + domain + '; Secure; SameSite=Lax';
      }
    }
  }
  const panel = document.createElement('section');
  panel.id='iflab-analytics-panel';
  panel.setAttribute('aria-label',t('방문 통계 설정','Analytics preferences'));
  panel.className='iflab-analytics-panel';
  panel.hidden = true;
  const heading = document.createElement('strong');
  heading.textContent=t('방문 통계 설정','Analytics preferences');
  const desc = document.createElement('p');
  desc.textContent=t('동의하시면 Google Analytics로 방문 통계와 콘텐츠 이용을 분석합니다. 거부해도 모든 홈페이지 기능을 이용할 수 있습니다.','With your consent, Google Analytics measures visits and content use. Declining does not limit site features.');
  const privacy = document.createElement('a');
  privacy.href=en ? '/privacy-en.html' : '/privacy.html';
  privacy.textContent=t('개인정보 처리 안내','Privacy notice');
  const controls=document.createElement('div');
  controls.className='iflab-analytics-controls';
  function button(label,action){ const b=document.createElement('button'); b.type='button'; b.textContent=label; b.addEventListener('click',action); return b; }
  const settings=button(t('방문 통계 설정','Analytics preferences'),()=>{panel.hidden=!panel.hidden;settings.setAttribute('aria-expanded',String(!panel.hidden));if(!panel.hidden) decline.focus();});
  settings.className='iflab-analytics-settings';
  settings.setAttribute('aria-controls',panel.id);
  const close=()=>{panel.hidden=true;settings.setAttribute('aria-expanded','false');settings.focus();};
  const accept=button(t('동의','Accept'),()=>{remember('granted');close();start();});
  const decline=button(t('거부','Decline'),()=>{
    const wasStarted=started;
    remember('denied');window[disable]=true;
    clearCookies();close();
    if(wasStarted) location.reload();
  });
  controls.append(decline,accept);
  panel.append(heading,desc,privacy,controls);
  document.body.append(panel);
  const footer=document.querySelector('footer');
  (footer || document.body).append(settings);
  if (choice==='granted') start();
  else if(choice!=='denied') panel.hidden=false;
  settings.setAttribute('aria-expanded',String(!panel.hidden));
  // Only fixed event names and allowlisted file identifiers are sent by this code.
  const files=new Set(['if-lab-introduction.pdf','ai-workflow-kit.pdf','data-decision-starter.pdf','idea-validation-canvas.pdf','if-lab-introduction.md','ai-workflow-kit.md','data-decision-starter.md','idea-validation-canvas.md']);
  document.addEventListener('click', e=>{
    const a=e.target.closest && e.target.closest('a[href]');
    if(!a) return;
    const href=a.getAttribute('href') || '';
    if(/^mailto:/i.test(href)){event('contact_click');return;}
    try {
      const u=new URL(href,location.href);
      const file=u.pathname.split('/').pop();
      if(u.origin===location.origin && u.pathname.startsWith('/resources/') && files.has(file)) event('resource_download_click',{file_name:file});
      else if(u.origin==='https://asnm.iflabnext.com') event('asnm_click');
    } catch (_) {}
  });
  document.addEventListener('iflab-inquiry-sent',()=>event('inquiry_sent'));
  let scrolled=false;
  window.addEventListener('scroll',()=>{
    if(choice!=='granted'||scrolled)return;
    const h=document.documentElement.scrollHeight-window.innerHeight;
    if(h>0 && window.scrollY/h>=0.9){scrolled=true;event('scroll_depth_90');}
  },{passive:true});
})();
"""
    analytics_css = """
.iflab-analytics-panel{position:fixed;z-index:10000;right:16px;bottom:16px;width:min(360px,calc(100vw - 32px));box-sizing:border-box;background:#fff;color:#20252c;border:1px solid #cdd2d9;border-radius:12px;padding:18px;box-shadow:0 4px 24px #0002;font:14px/1.5 system-ui,sans-serif}
.iflab-analytics-panel[hidden]{display:none!important}
.iflab-analytics-panel p{margin:8px 0}
.iflab-analytics-panel a{color:#174c8a;text-decoration:underline}
.iflab-analytics-controls{display:flex;gap:8px;margin-top:12px}
.iflab-analytics-controls button{flex:1;background:#fff;color:#14243b;border:1px solid #14243b;padding:9px;border-radius:6px;cursor:pointer;font:inherit}
.iflab-analytics-settings{font:inherit;font-size:12px;cursor:pointer;background:transparent;color:inherit;border:1px solid currentColor;border-radius:5px;padding:5px 10px;margin:10px 16px}
"""
    (output / 'assets' / 'analytics-consent.js').write_text(analytics_js, encoding='utf-8')
    (output / 'assets' / 'analytics-consent.css').write_text(analytics_css, encoding='utf-8')
    for filename in list(meta_specs) + ['privacy.html','privacy-en.html']:
        page = output / filename
        doc = page.read_text(encoding='utf-8')
        assert '</head>' in doc
        doc = doc.replace('</head>', '<link rel="stylesheet" href="/assets/analytics-consent.css"><script defer src="/assets/analytics-consent.js"></script>\n</head>', 1)
        if filename == 'privacy.html':
            old_notice = '현재 사이트 소스에는 자체 광고 추적기, 사용자 행동 분석 도구, 별도 쿠키 설정 코드를 넣지 않았습니다.'
            new_notice = ('방문자가 선택적으로 동의한 경우에만 Google Analytics 4를 로드하여 방문 페이지, 방문 경로, 참여 및 자료 다운로드·문의 버튼 클릭 등의 통계를 수집합니다. '
                          '분석에는 쿠키 및 기기·브라우저 정보 등이 사용될 수 있으며 Google이 데이터를 처리합니다(국외 처리 가능). '
                          '광고 개인화 및 Google Signals는 코드에서 비활성화합니다. 문의 양식의 이름, 이메일, 문의 본문은 자체 분석 이벤트로 전송하지 않습니다. '
                          '페이지 하단의 방문 통계 설정에서 언제든 동의를 거부하거나 철회할 수 있으며, 거부해도 홈페이지 이용에 제한이 없습니다. '
                          '동의 여부는 브라우저의 로컬 저장소에 기록됩니다. 철회 시 향후 분석을 중지하고 접근 가능한 GA 쿠키를 삭제하지만 이미 수집된 데이터가 자동 삭제되지는 않습니다. '
                          'Google의 데이터 처리에 대해서는 <a href="https://policies.google.com/technologies/partner-sites?hl=ko">Google 안내</a>를 참고하세요.')
            assert old_notice in doc, 'Privacy notice source changed'
            doc = doc.replace(old_notice,new_notice,1)
        if filename == 'privacy-en.html':
            old_notice = "Website analytics are described in the published site's notice."
            new_notice = ('Google Analytics 4 is loaded only with your optional consent. It measures page visits, referrers, engagement, resource download clicks and inquiry events. '
                          'Analytics may use cookies and browser or device information; Google may process data outside your country. Advertising personalization and Google Signals are disabled. '
                          'Inquiry names, email addresses and message bodies are not sent through our analytics events. '
                          'You can decline or withdraw consent in Analytics preferences at the bottom of the website without affecting its features. '
                          'Consent is stored in your browser’s local storage. Withdrawal disables future analytics and deletes accessible GA cookies, but does not automatically delete data already collected. '
                          'See <a href="https://policies.google.com/technologies/partner-sites?hl=en">Google’s data processing information</a>.')
            assert old_notice in doc, 'English privacy notice source changed'
            doc = doc.replace(old_notice,new_notice,1)
        page.write_text(doc, encoding='utf-8')
    site_js = js.read_text(encoding='utf-8')
    assert "document.dispatchEvent(new Event('iflab-inquiry-sent'))" in site_js
    # Check the generated scripts in CI, not only the original preview sources.
    import subprocess
    for asset in [output / 'assets' / 'analytics-consent.js', js]:
        subprocess.run(['node', '--check', str(asset)], check=True)
    for filename in list(meta_specs) + ['privacy.html','privacy-en.html']:
        assert '/assets/analytics-consent.js' in (output / filename).read_text(encoding='utf-8')
    print('PASS: consent-gated GA4 assets and privacy notice prepared; live measurement requires browser verification')


# Curated public AI reference documents. Never derive these from raw HTML,
# repository contents, private profiles, downloadable course materials or logs.
# Only manually reviewed, minimal summaries and official public page links.
if base == 'https://iflabnext.com':
    ai_notice = (
        '공개 소개용 요약입니다. 자세한 내용은 연결된 공식 웹페이지를 참고하세요. '
        '기관 활동은 제휴·후원·보증을 의미하지 않습니다.\n'
        'Public reference summary only. Consult the linked official pages for context. '
        'Professional activities do not imply institutional endorsement or partnership.\n'
        'Content-use preferences: search=yes, ai-input=yes, ai-train=no. '
        'These preferences do not grant permission to reproduce or redistribute protected materials.\n'
    )
    ai_about = '''# 이경심 | Kyungsim Lee · Chloe Lee

IF LAB NEXT (iflabnext)는 IF LAB 공식 웹사이트의 검색 식별명입니다.
IF LAB NEXT (iflabnext) identifies the official IF LAB website.

이경심은 IF LAB(ASNM) 및 NOLCO의 대표이며 코드클럽한국위원회 융합·AI 분과장입니다.
AI·데이터 교육, 업무자동화, 정보보안·디지털 윤리, 항공우주·공학 융합교육과 기술경영을 연결하는 활동을 합니다.

Kyungsim (Chloe) Lee leads IF LAB (ASNM) and NOLCO and serves as Head of the AI Convergence Division at Code Club Korea.
Her fields of practice include applied AI, data analytics, cybersecurity, digital ethics, aerospace and engineering education, and technology management.

## Official profiles
- [한국어 공식 프로필](https://iflabnext.com/kyungsim-lee.html)
- [English official profile](https://iflabnext.com/kyungsim-lee-en.html)
'''
    ai_services = '''# IF LAB | Services

IF LAB은 AI·데이터·공학·교육과 비즈니스를 연결하여 사람과 조직의 성장을 돕는 브랜드입니다.

## 공개 전문 분야
- 생성형 AI 및 조직의 AI 전환(AX) 교육
- 데이터 분석·시각화와 의사결정 지원
- 업무자동화 및 교육과정 설계
- 항공우주·공학·기업가정신 융합교육

IF LAB offers applied AI and data education, workplace automation, learning experience design, and interdisciplinary science, engineering and entrepreneurship education.
Engagement scope is determined through consultation.

- [공식 서비스 안내 | Services](https://iflabnext.com/services.html)
'''
    ai_asnm = '''# ASNM | Adaptive Startup Navigation Model

ASNM은 예비·초기 창업자와 스타트업이 기회와 전략을 탐색하고 AI 인사이트와 디지털 트윈 시뮬레이션으로 의사결정을 검토하도록 돕는 IF LAB의 창업 의사결정 플랫폼입니다. 창업지원기관·액셀러레이터·대학에서도 활용할 수 있습니다.
창업 의사결정 지원 서비스이며 일부 기능은 개선 중입니다. 창업 성공, 투자 성과 또는 심리 진단을 보장하지 않습니다.

ASNM is an evolving AI-supported startup decision-making platform from IF LAB for aspiring and early-stage founders, startup teams, and collaboration with entrepreneurship organizations, accelerators and universities. It supports exploration, simulation and reflection; it does not guarantee business or investment outcomes or provide validated psychological diagnoses.

- [공식 프로젝트 소개 | Project overview](https://iflabnext.com/asnm.html)
'''
    ai_nolco = '''# NOLCO | 놀코

NOLCO는 고유번호증을 보유한 비영리 교육단체로, 청소년과 지역사회의 AI·SW 융합교육 기회를 넓히고 사회적 가치를 실천합니다.
IF LAB과 사람 중심의 가치를 공유하며, 두 브랜드가 동일한 법적 조직이라는 의미는 아닙니다.

NOLCO is a nonprofit educational group with a Korean tax identification certificate. It promotes access to interdisciplinary AI and software learning and community-centered educational experiences.
It shares a human-centered philosophy with IF LAB; this does not imply that both are the same legal entity.

- [공식 활동 소개 | Social impact](https://iflabnext.com/impact.html)
'''
    ai_index = '''# IF LAB — IF LAB NEXT (iflabnext)

IF LAB은 공식 브랜드명이며 IF LAB NEXT와 iflabnext는 공식 웹사이트의 검색 식별명입니다.
IF LAB is the official brand name; IF LAB NEXT and iflabnext identify its official website.

> Official public reference for IF LAB, NOLCO, ASNM and Kyungsim (Chloe) Lee. AI, data, education, technology, entrepreneurship and social impact.

IF LAB connects practical technology, learning and business. This directory provides short bilingual summaries and links to the official public website, not full copies of its materials.

## Official pages
- [IF LAB homepage](https://iflabnext.com/): Brand overview.
- [이경심 공식 프로필](https://iflabnext.com/kyungsim-lee.html): Korean professional profile and public references.
- [Kyungsim (Chloe) Lee](https://iflabnext.com/kyungsim-lee-en.html): English professional profile.
- [Services](https://iflabnext.com/services.html): Public service categories.
- [ASNM](https://iflabnext.com/asnm.html): Startup decision-support service.
- [NOLCO](https://iflabnext.com/impact.html): Education and social impact.
- [Resources](https://iflabnext.com/resources.html): Public resource catalog; respect the stated usage terms.

## Optional
- [Concise bilingual reference](https://iflabnext.com/llms-full.txt): Curated overview, not a full-site export.
- [About](https://iflabnext.com/about.md): Professional identity.
- [Services summary](https://iflabnext.com/services.md): Public service categories.
- [ASNM summary](https://iflabnext.com/asnm.md): Public project scope.
- [NOLCO summary](https://iflabnext.com/nolco.md): Public educational mission.
'''
    ai_full = (
        '# IF LAB | IF LAB NEXT (iflabnext) | Curated public reference\n\n'
        'This is a limited bilingual summary, not a full website export.\n\n'
        + ai_about + '\n' + ai_services + '\n' + ai_asnm + '\n' + ai_nolco
        + '\n## Official home and resource catalog\n'
        '- [IF LAB](https://iflabnext.com/)\n'
        '- [Resources](https://iflabnext.com/resources.html)\n'
    )
    ai_docs = {
        'llms.txt': ai_index,
        'llms-full.txt': ai_full,
        'about.md': ai_about,
        'services.md': ai_services,
        'asnm.md': ai_asnm,
        'nolco.md': ai_nolco,
    }
    allowed_paths = {
        '/', '/kyungsim-lee.html', '/kyungsim-lee-en.html', '/services.html',
        '/asnm.html', '/impact.html', '/resources.html', '/llms-full.txt',
        '/about.md', '/services.md', '/asnm.md', '/nolco.md',
    }
    for filename, content in ai_docs.items():
        content = content.rstrip() + '\n\n---\n\n' + ai_notice
        # Defense-in-depth checks for common accidental disclosure patterns;
        # the primary protection is the manually curated text above.
        assert len(content) < 8000, filename + ': excessive reference content'
        assert not re.search(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', content), filename + ': email detected'
        assert not re.search(r'\b(?:\+?82[- ]?)?0?10[- ]?\d{4}[- ]?\d{4}\b', content), filename + ': phone detected'
        assert not re.search(r'\b[0-9a-f]{32,}\b|\bG-[A-Z0-9]{8,}\b', content, re.I), filename + ': identifier detected'
        for href in re.findall(r'https?://[^\s)]+', content):
            parsed = urlparse(href)
            assert parsed.scheme == 'https' and parsed.netloc == 'iflabnext.com' and parsed.path in allowed_paths and not parsed.query and not parsed.fragment, filename + ': unapproved link'
        (output / filename).write_text(content, encoding='utf-8')
    for path in allowed_paths:
        local = output / ('index.html' if path == '/' else path.lstrip('/'))
        assert local.is_file(), 'Missing approved reference target: ' + path
    print('PASS: six curated public AI reference files; allowlisted links and disclosure checks')


# Entity consistency checks use only the generated public HTML and approved names.
home_doc = (output / 'index.html').read_text(encoding='utf-8')
home_nodes = []
for match in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', home_doc, re.S):
    obj = json.loads(match.group(1))
    home_nodes.extend(obj.get('@graph', [obj]))
sites = [node for node in home_nodes if node.get('@type') == 'WebSite']
assert len(sites) == 1, 'Expected one WebSite identity'
assert sites[0]['name'] == 'IF LAB' and sites[0]['alternateName'] == brand_aliases
assert sites[0]['@id'] == website_id and sites[0]['url'] == base + '/'
assert sites[0]['publisher']['@id'] == iflab_id
orgs = [node for node in home_nodes if node.get('@id') == iflab_id]
assert len(orgs) == 1 and orgs[0]['name'] == 'IF LAB'
assert orgs[0]['alternateName'] == brand_aliases[:2]
assert html.escape(brand_description) in home_doc and 'IF LAB NEXT 또는 iflabnext는 무엇인가요?' in home_doc
for name, lang in [('kyungsim-lee.html', 'ko'), ('kyungsim-lee-en.html', 'en')]:
    doc = (output / name).read_text(encoding='utf-8')
    assert '<html lang="' + lang + '">' in doc
    for alternate, target in [('ko', '/kyungsim-lee.html'), ('en', '/kyungsim-lee-en.html'), ('x-default', '/kyungsim-lee.html')]:
        assert '<link rel="alternate" hreflang="' + alternate + '" href="' + base + target + '">' in doc, 'Profile language link mismatch'
    profiles = [json.loads(m.group(1)) for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S)]
    profiles = [p for p in profiles if p.get('@type') == 'ProfilePage']
    assert len(profiles) == 1 and profiles[0]['mainEntity']['@id'] == person_id
    assert profiles[0]['inLanguage'] == lang and {'@id': iflab_id} in profiles[0]['mainEntity']['worksFor']
    assert 'IF LAB NEXT (iflabnext)' in doc
if base == 'https://iflabnext.com':
    for name in ['llms.txt', 'llms-full.txt', 'about.md']:
        content = (output / name).read_text(encoding='utf-8')
        assert 'IF LAB NEXT' in content and 'iflabnext' in content
        assert 'search=yes, ai-input=yes, ai-train=no' in content
print('PASS: Entity SEO site aliases, single WebSite identity, organization, profile hreflang and AI summaries validated')

# Serve content-addressed JavaScript so old browser/CDN caches cannot mix a new
# form with the previous mailto-only submission handler.
import hashlib
for asset in ['site.js', 'analytics-consent.js', 'corporate.js', 'corporate.css', 'innovation.js']:
    source = output / 'assets' / asset
    if not source.is_file():
        continue
    content = source.read_bytes()
    versioned = source.stem + '-' + hashlib.sha256(content).hexdigest()[:12] + source.suffix
    (source.parent / versioned).write_bytes(content)
    for page in output.glob('*.html'):
        doc = page.read_text(encoding='utf-8')
        attr = 'href' if source.suffix == '.css' else 'src'
        new = doc.replace(attr + '="assets/' + asset + '"', attr + '="assets/' + versioned + '"').replace(attr + '="/assets/' + asset + '"', attr + '="/assets/' + versioned + '"')
        if new != doc:
            page.write_text(new, encoding='utf-8')
# A shared mobile-only layer is appended last on every public page.
mobile_source = output / 'assets' / 'mobile.css'
if mobile_source.is_file():
    mobile_name = 'mobile-' + hashlib.sha256(mobile_source.read_bytes()).hexdigest()[:12] + '.css'
    (mobile_source.parent / mobile_name).write_bytes(mobile_source.read_bytes())
    for page in output.glob('*.html'):
        doc = page.read_text(encoding='utf-8')
        doc = doc.replace('</head>', f'<link rel="stylesheet" href="/assets/{mobile_name}"></head>', 1)
        page.write_text(doc, encoding='utf-8')
print('PASS: content-addressed scripts to prevent stale form handlers')

# Public operator identification uses only information already provided for this site.
# Registration status, business address and phone are not inferred.
for page in output.glob('*.html'):
    doc = page.read_text(encoding='utf-8')
    en = page.name == 'en.html' or page.name.endswith('-en.html')
    operator = ('Website operator: Kyungsim (Chloe) Lee' if en else '웹사이트 운영: 이경심(Chloe Lee)')
    contact = 'Contact' if en else '문의'
    info = ('<p class="operator-info">' + operator + '<br>' + contact +
            ': <a href="mailto:contact@iflabnext.com">contact@iflabnext.com</a></p>')
    if '<div class="footer-top"><div>' in doc:
        doc, count = re.subn(r'(<div class="footer-top"><div>.*?</p>)(</div>)',
                             lambda m: m.group(1) + info + m.group(2), doc, count=1, flags=re.S)
        assert count == 1, page.name + ': footer identity insertion failed'
    elif '<footer class="profile-footer">' in doc:
        doc, count = re.subn(r'(<footer class="profile-footer">.*?</p>)',
                             lambda m: m.group(1) + info, doc, count=1, flags=re.S)
        assert count == 1, page.name + ': profile footer identity insertion failed'
    else:
        raise AssertionError(page.name + ': missing footer')
    page.write_text(doc, encoding='utf-8')
print('PASS: confirmed website operator and business contact on every public page')

# Content regressions: accurate attribution, marketing scope and privacy revision.
for name in ('index.html', 'en.html', 'impact.html', 'impact-en.html'):
    doc = (output / name).read_text(encoding='utf-8')
    assert '재구성' not in doc and 'reconstructed learning scene' not in doc, name
for name in ('index.html','services.html'):
    assert '한국규제과학센터 의뢰' in (output / name).read_text(encoding='utf-8'), name
for name in ('en.html','services-en.html'):
    assert 'Korea Regulatory Science Center' in (output / name).read_text(encoding='utf-8'), name
assert '주최: 대한민국 국회' in (output / 'index.html').read_text(encoding='utf-8')
assert 'Hosted by the National Assembly' in (output / 'en.html').read_text(encoding='utf-8')
for name in ('index.html','asnm.html','en.html','asnm-en.html'):
    doc=(output/name).read_text(encoding='utf-8')
    assert '규칙 기반' not in doc and 'rule-based' not in doc and '파일럿' not in doc and 'pilot' not in doc.lower(), name
for name in ('privacy.html','privacy-en.html'):
    doc=(output/name).read_text(encoding='utf-8')
    assert '초안 작성' not in doc and '운영 확정 전 검수 필요' not in doc, name
print('PASS: updated engagement attribution, education illustration scope, ASNM wording and privacy revision')


# Validate reciprocal English/Korean navigation and language-specific inquiry metadata.
language_pairs = [('index.html','en.html'),('services.html','services-en.html'),('asnm.html','asnm-en.html'),('impact.html','impact-en.html'),('resources.html','resources-en.html'),('privacy.html','privacy-en.html'),('kyungsim-lee.html','kyungsim-lee-en.html')]
for ko, english in language_pairs:
    for name, other, lang in ((ko,english,'ko'),(english,ko,'en')):
        doc = (output / name).read_text(encoding='utf-8')
        assert '<html lang="' + lang + '">' in doc, name + ': missing language'
        assert 'class="language-switch" href="' + other + '"' in doc, name + ': missing language switch'
        ko_url = base + ('/' if ko == 'index.html' else '/' + ko)
        en_url = base + '/' + english
        assert 'hreflang="ko" href="' + ko_url + '"' in doc, name + ': missing Korean alternate'
        assert 'hreflang="en" href="' + en_url + '"' in doc, name + ': missing English alternate'
en_doc = (output / 'en.html').read_text(encoding='utf-8')
assert 'https://asnm.iflabnext.com/en/' in en_doc
assert '<option value="ASNM 서비스 문의">ASNM product inquiry</option>' in en_doc
assert 'Send inquiry' in en_doc and 'data-language="en"' in en_doc
assert 'privacy-en.html' in en_doc
print('PASS: bilingual navigation, reciprocal hreflang, and shared inquiry routing contract')
