"""Publish the public IndexNow verification file and notify only changed URLs."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlsplit, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HOST = 'iflabnext.com'
BASE = 'https://' + HOST
KEY = '14c08a61679242aab42228cf12517c76'
KEY_URL = BASE + '/' + KEY + '.txt'
ENDPOINT = 'https://api.indexnow.org/indexnow'
NS = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
WORKFLOW = '.github/workflows/deploy-pages.yml'

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True)

def locations(xml, public=False):
    paths = set()
    for node in ET.fromstring(xml).findall('s:url/s:loc', NS):
        u = urlsplit((node.text or '').strip())
        if public and (u.scheme != 'https' or u.netloc != HOST):
            raise ValueError('Unexpected live sitemap host')
        if u.path.startswith('/') and not u.query and not u.fragment and (u.path == '/' or u.path.endswith('.html')):
            paths.add('/' if u.path == '/index.html' else u.path)
    return paths

def prepare():
    output = ROOT / '_site'
    sitemap = output / 'sitemap.xml'
    assert sitemap.is_file(), 'Prepare the Pages artifact first'
    assert locations(sitemap.read_text(encoding='utf-8'), public=True), 'No public URLs'
    target = output / (KEY + '.txt')
    target.write_text(KEY, encoding='utf-8')
    assert target.read_text(encoding='utf-8') == KEY
    print('PASS: public IndexNow verification file prepared')

def read_live(url):
    req = Request(url, headers={'User-Agent': 'IFLAB-IndexNow/1.0', 'Cache-Control': 'no-cache'})
    with urlopen(req, timeout=15) as response:
        if response.status != 200 or urlsplit(response.geturl()).netloc != HOST:
            raise RuntimeError('Unexpected public response for ' + url)
        return response.read(2_000_000).decode('utf-8-sig')

def notify():
    if os.environ.get('GITHUB_EVENT_NAME') != 'push':
        print('IndexNow skipped: no push change set for this run.')
        return
    before = os.environ.get('INDEXNOW_BEFORE', '')
    head = os.environ.get('GITHUB_SHA', 'HEAD')
    if not before or set(before) == {'0'}:
        print('IndexNow skipped: no reliable previous revision.')
        return
    current = locations((ROOT / 'dist/sitemap.xml').read_text(encoding='utf-8'))
    old = locations(git('show', before + ':dist/sitemap.xml'))
    changes = set(git('diff', '--name-only', '--no-renames', before, head, '--').splitlines())
    previous_workflow = git('show', before + ':' + WORKFLOW)
    first = 'scripts/indexnow.py notify' not in previous_workflow
    # First setup covers the recently updated public pages. Later, only changed
    # sitemap entries, directly changed public pages, or shared content changes.
    selected = set(current if first else current ^ old)
    if 'scripts/prepare_pages.py' in changes:
        selected.update(current)
    for p in current | old:
        source = 'dist/index.html' if p == '/' else 'dist' + p
        if source in changes:
            selected.add(p)
    if any(p.startswith('dist/resources/') for p in changes):
        if '/resources.html' in current:
            selected.add('/resources.html')
        # Public PDF documents can be added, changed or deleted independently.
        for p in changes:
            if p.startswith('dist/resources/') and p.lower().endswith('.pdf'):
                selected.add('/' + quote(p[len('dist/'):], safe='/'))
    if not selected:
        print('IndexNow skipped: no changed public content URLs.')
        return
    # Confirm the key and sitemap are actually published before notifying.
    for attempt in range(3):
        try:
            if read_live(KEY_URL).strip() != KEY:
                raise RuntimeError('Public verification file content mismatch')
            live = locations(read_live(BASE + '/sitemap.xml'), public=True)
            if live != current:
                raise RuntimeError('Public sitemap does not yet match this deployment')
            break
        except (HTTPError, URLError, RuntimeError, ValueError) as exc:
            if attempt == 2:
                raise
            print('Public artifact not ready:', exc)
            time.sleep(10)
    urls = [BASE + p for p in sorted(selected)]
    payload = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': KEY_URL, 'urlList': urls}).encode('utf-8')
    request = Request(ENDPOINT, data=payload, headers={'Content-Type': 'application/json; charset=utf-8', 'User-Agent': 'IFLAB-IndexNow/1.0'}, method='POST')
    try:
        with urlopen(request, timeout=30) as response:
            status = response.status
    except HTTPError as exc:
        raise SystemExit('IndexNow HTTP ' + str(exc.code) + ': ' + exc.read(500).decode('utf-8', errors='replace'))
    if status not in (200, 202):
        raise SystemExit('Unexpected IndexNow response: ' + str(status))
    print('IndexNow HTTP', status, '- URLs accepted' if status == 200 else '- received, key validation pending')
    for u in urls:
        print(u)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['prepare', 'notify'])
    args = parser.parse_args()
    (prepare if args.mode == 'prepare' else notify)()
