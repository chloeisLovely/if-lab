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
(output / 'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: ' + base + '/sitemap.xml\n', encoding='utf-8')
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
linkedin_url = 'https://www.linkedin.com/in/kyungsim-chloe-lee-452a392a6/'
website_id = base + '/#website'
iflab_id = base + '/#iflab'
nolco_id = base + '/impact.html#nolco'
asnm_id = base + '/asnm.html#asnm'
profile_roles = ['IF LAB (ASNM) 대표', 'NOLCO 대표', '코드클럽한국위원회 융합·AI 분과장']
profile_roles_en = ['Head of IF LAB (ASNM)', 'Head of NOLCO', 'Head of the AI Convergence Division, Code Club Korea']
topics = ['Artificial Intelligence', 'Generative AI', 'Data Analytics', 'AI Transformation', 'AI Agents', 'Business Automation', 'Curriculum Design', 'Startup Simulation', 'Cybersecurity', 'Digital Ethics', 'Aerospace and Engineering Education', 'Technology Management']
meta_specs = {
    'index.html': ('이경심(Chloe Lee) | IF LAB · NOLCO 대표, AI·데이터 교육', '이경심(Kyungsim Lee, Chloe Lee)의 공식 홈페이지. IF LAB(ASNM)·NOLCO 대표, 코드클럽한국위원회 융합·AI 분과장. AI·데이터 교육, AX, 업무자동화 및 기술·창업 프로젝트.'),
    'kyungsim-lee.html': ('이경심 (Kyungsim Lee · Chloe Lee) | IF LAB · NOLCO 대표', '이경심의 공식 한글 프로필. IF LAB(ASNM)·NOLCO 대표, 코드클럽한국위원회 융합·AI 분과장. AI·데이터 교육, 업무자동화, 정보보안·디지털 윤리, 항공우주 융합교육과 외부 활동 근거.'),
    'kyungsim-lee-en.html': ('Kyungsim Lee (Chloe Lee) | IF LAB & NOLCO | Official Profile', 'Official profile of Kyungsim (Chloe) Lee, head of IF LAB (ASNM) and NOLCO and AI Convergence Division head at Code Club Korea. Applied AI, data education, automation and technology entrepreneurship.'),
    'services.html': ('AI·데이터 교육, AX·업무자동화 및 융합교육 | IF LAB', '공공기관·기업·대학을 위한 생성형 AI, AI 에이전트, 데이터 분석, 업무자동화 및 항공우주·공학·비즈니스 융합교육과 커리큘럼 개발.'),
    'asnm.html': ('ASNM | AI 기반 창업 의사결정 지원 프로젝트 | IF LAB', 'Adaptive Startup Navigation Model: 시장과 아이디어 탐색, 창업가 특성 및 사업 위험을 검토하는 AI 기반 창업 내비게이션 MVP·프로토타입.'),
    'impact.html': ('NOLCO(놀코) | AI·SW 융합교육 및 사회적 가치 | IF LAB', 'NOLCO의 AI·SW 융합교육과 지역사회·미래세대 교육 기회 확대 활동. 프로젝트 기반 학습과 기술을 통한 사회적 가치.'),
    'resources.html': ('AI·데이터·창업 실무 무료 자료 | IF LAB Resources', 'AI 업무 혁신 체크리스트, 데이터 기반 의사결정 스타터, 창업 아이디어 검증 캔버스 및 IF LAB 소개서를 PDF와 Markdown으로 제공하는 무료 자료실.'),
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
    lang = 'en' if filename == 'kyungsim-lee-en.html' else 'ko'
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
        doc = doc.replace('Founder · Educator · AI &amp; Technology Innovator', 'IF LAB (ASNM) · NOLCO 대표 | 코드클럽한국위원회 융합·AI 분과장')
        # Add a direct link to the owner's public professional profile.
        connect_link = '<a href="#contact">Contact</a>'
        assert connect_link in doc, 'Homepage footer anchor missing'
        doc = doc.replace(connect_link, connect_link + '<a href="' + linkedin_url + '" target="_blank" rel="noopener noreferrer">LinkedIn</a>', 1)
        # Extend the existing visible FAQ with concise, factual answers.
        faq = '<div class="faq-list">'
        if faq in doc:
            extra = (
                '<details><summary>이경심(Chloe Lee)은 어떤 일을 하나요?</summary>'
                '<p>이경심(Kyungsim Lee, Chloe Lee)은 IF LAB(ASNM)과 NOLCO의 대표이자 코드클럽한국위원회 융합·AI 분과장입니다. '
                'AI·데이터 교육, 업무자동화, 기술 기반 창업 프로젝트를 기획하고 운영합니다. '
                '<a href="kyungsim-lee.html">공식 프로필과 활동 근거</a>에서 자세히 확인할 수 있습니다.</p></details>'
                '<details><summary>IF LAB, NOLCO, ASNM은 어떤 관계인가요?</summary>'
                '<p>IF LAB은 AI·데이터·기술과 비즈니스를 연결하는 브랜드이며, NOLCO는 AI·SW 교육과 사회적 가치를 실천합니다. '
                'ASNM은 IF LAB의 AI 기반 창업 의사결정 지원 프로토타입입니다.</p></details>'
            )
            doc = doc.replace(faq, faq + extra, 1)

    if filename == 'kyungsim-lee.html':
        doc = doc.replace('NOLCO 대표이자 IF LAB 브랜드 기획자입니다.', 'IF LAB(ASNM)과 NOLCO의 대표이며 코드클럽한국위원회 융합·AI 분과장입니다. 전문 분야는 AI·데이터 분석, 정보보안·사이버보안, 디지털 윤리, 항공우주·공학 융합교육과 기술경영입니다.')
    if filename == 'kyungsim-lee-en.html':
        doc = doc.replace('NOLCO leader, IF LAB brand creator, and an applied AI · data education strategist based in South Korea.', 'head of IF LAB (ASNM) and NOLCO, and head of the AI Convergence Division at Code Club Korea, based in South Korea. Her fields of practice include AI and data analytics, cybersecurity, digital ethics, aerospace and engineering education, and technology management.')

    if filename.startswith('kyungsim-lee'):
        # Add the owner-confirmed LinkedIn profile to the visible profile links.
        github_link = '<a href="https://github.com/chloeisLovely" target="_blank" rel="noopener noreferrer">GitHub</a>'
        linkedin_link = '<a href="' + linkedin_url + '" target="_blank" rel="noopener noreferrer">LinkedIn</a>'
        assert github_link in doc, filename + ': profile footer anchor missing'
        doc = doc.replace(github_link, github_link + ' · ' + linkedin_link, 1)
        # Preserve existing independent references and the shared Person identifier.
        def enrich_profile(match):
            data = json.loads(match.group(1))
            if data.get('@type') != 'ProfilePage':
                return match.group(0)
            entity = data['mainEntity']
            entity['jobTitle'] = profile_roles_en if lang == 'en' else profile_roles
            entity['description'] = description
            entity['knowsAbout'] = topics
            entity['sameAs'] = list(dict.fromkeys(entity.get('sameAs', []) + [linkedin_url]))
            entity['worksFor'] = [{'@id': iflab_id}, {'@id': nolco_id}]
            entity['affiliation'] = {'@type': 'Organization', 'name': 'Code Club Korea' if lang == 'en' else '코드클럽한국위원회'}
            data['name'] = title
            data['isPartOf'] = {'@id': website_id}
            data['description'] = description
            data['dateModified'] = '2026-12-08'
            return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
        doc = re.sub(r'<script type="application/ld\+json">(.*?)</script>', enrich_profile, doc, flags=re.S)
    else:
        kind = 'CollectionPage' if filename == 'resources.html' else ('AboutPage' if filename == 'impact.html' else 'WebPage')
        node = {'@type': kind, '@id': page_url + '#webpage', 'url': page_url, 'name': title,
                'description': description, 'inLanguage': lang, 'isPartOf': {'@id': website_id}}
        if filename == 'index.html':
            node['about'] = [{'@id': person_id}, {'@id': iflab_id}, {'@id': nolco_id}, {'@id': asnm_id}]
        elif filename == 'asnm.html':
            node['about'] = {'@id': asnm_id}
        elif filename == 'impact.html':
            node['about'] = {'@id': nolco_id}
        else:
            node['about'] = {'@id': iflab_id}
        graph = [node]
        if filename == 'index.html':
            graph += [
                {'@type': 'Organization', '@id': iflab_id, 'name': 'IF LAB', 'url': base + '/', 'email': 'contact@iflabnext.com', 'description': 'AI·데이터 교육, 기술·비즈니스 프로젝트 브랜드'},
                {'@type': 'Organization', '@id': nolco_id, 'name': 'NOLCO', 'alternateName': '놀코', 'url': base + '/impact.html', 'description': 'AI·SW 융합교육 및 사회적 가치 활동'},
                {'@type': 'CreativeWork', '@id': asnm_id, 'name': 'ASNM', 'alternateName': 'Adaptive Startup Navigation Model', 'url': base + '/asnm.html', 'description': 'AI 기반 창업 의사결정 지원 프로토타입', 'creator': {'@id': iflab_id}},
            ]
        elif filename == 'asnm.html':
            graph.append({'@type': 'CreativeWork', '@id': asnm_id, 'name': 'ASNM', 'alternateName': 'Adaptive Startup Navigation Model', 'url': page_url, 'description': 'AI 기반 창업 의사결정 지원 MVP·프로토타입'})
        elif filename == 'impact.html':
            graph.append({'@type': 'Organization', '@id': nolco_id, 'name': 'NOLCO', 'alternateName': '놀코', 'url': page_url})
        doc = add_jsonld(doc, graph)
    page.write_text(doc, encoding='utf-8')

# Route public web enquiries to the newly verified brand inbox.
for page in output.glob('*.html'):
    doc = page.read_text(encoding='utf-8')
    page.write_text(doc.replace('chloehappylee@gmail.com', 'contact@iflabnext.com'), encoding='utf-8')
js = output / 'assets' / 'site.js'
js.write_text(js.read_text(encoding='utf-8').replace('chloehappylee@gmail.com', 'contact@iflabnext.com'), encoding='utf-8')

# Refresh the profile modification dates in the published sitemap only.
tree = ET.parse(sitemap)
ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
ET.register_namespace('', ns['s'])
for item in tree.getroot().findall('s:url', ns):
    loc = item.find('s:loc', ns)
    if loc is not None and loc.text and loc.text.endswith(('/kyungsim-lee.html', '/kyungsim-lee-en.html')):
        modified = item.find('s:lastmod', ns)
        if modified is not None:
            modified.text = '2026-12-08'
tree.write(sitemap, encoding='utf-8', xml_declaration=True)

# Fail the public deployment if the canonical/indexability/JSON-LD contract breaks.
for filename in meta_specs:
    doc = (output / filename).read_text(encoding='utf-8')
    expected = base + ('/' if filename == 'index.html' else '/' + filename)
    assert '<link rel="canonical" href="' + expected + '">' in doc, filename + ': canonical mismatch'
    assert not re.search(r'<meta[^>]*name="robots"[^>]*noindex', doc, flags=re.I), filename + ': unexpectedly noindex'
    for match in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
        data = json.loads(match.group(1))
        if filename.startswith('kyungsim-lee') and data.get('@type') == 'ProfilePage':
            assert linkedin_url in data['mainEntity']['sameAs'], filename + ': LinkedIn sameAs missing'
    if filename == 'index.html' or filename.startswith('kyungsim-lee'):
        assert 'href="' + linkedin_url + '"' in doc, filename + ': LinkedIn link missing'
assert 'naver-site-verification' in (output / 'index.html').read_text(encoding='utf-8'), 'Naver verification tag missing'
assert all(item.text and item.text.startswith(base + '/') for item in tree.getroot().findall('s:url/s:loc', ns)), 'Noncanonical sitemap URL'
assert len(tree.getroot().findall('s:url', ns)) == len(meta_specs), 'Unexpected sitemap page count'
assert 'contact@iflabnext.com' in js.read_text(encoding='utf-8')
print('PASS: public SEO, canonical URLs, sitemap, JSON-LD, Naver verification and contact route validated')
