"""Privacy and secret exposure checks. Report categories and counts, never values."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / '_site'
LIMIT = 2_000_000
TEXT = {'.html', '.htm', '.js', '.cjs', '.mjs', '.css', '.svg', '.json', '.xml', '.txt', '.md', '.py', '.yml', '.yaml', '.toml', '.ini', '.csv', '.sh'}
AI = {'llms.txt', 'llms-full.txt', 'about.md', 'services.md', 'asnm.md', 'nolco.md'}
INTERNAL = {'MASTER_PROMPT.md','DEPLOY.md','QA_REPORT.md','CONTENT_REVIEW.md','BRAND_GUIDE.md'}
SECRETS = {
    'private-key': r'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----',
    'github-token': r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b',
    'openai-style-key': r'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b',
    'google-api-key': r'\bAIza[0-9A-Za-z_-]{35}\b',
    'aws-access-key': r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'slack-token': r'\bxox[baprs]-[A-Za-z0-9-]{15,}\b',
    'stripe-live-secret': r'\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b',
}
EMAIL = re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', re.I)
PHONE = re.compile(r'(?<!\d)(?:\+82[- .]?)?0?10[- .]?\d{4}[- .]?\d{4}(?!\d)')
RRN = re.compile(r'(?<!\d)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])[- ]?[1-8]\d{6}(?!\d)')
PREVIEW = re.compile(r'https://[a-z0-9.-]+\.chatgpt\.site', re.I)
LINKEDIN = re.compile(r'https?://(?:www\.)?linkedin\.com/in/', re.I)
blocked = 0
warnings = 0

# Public logs include only aggregate counts, never filenames or finding values.
finding_counts = {}

def report(level, scope, path, kind, count=1):
    global blocked, warnings
    if level == 'BLOCK':
        blocked += 1
    else:
        warnings += 1
    key = (level, scope, kind)
    finding_counts[key] = finding_counts.get(key, 0) + 1

def print_findings():
    for (level, scope, kind), total in sorted(finding_counts.items()):
        print(f'{level} [{scope}] {kind}: {total} finding(s)')

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)

def inspect_text(value, scope, path, ai=False, history=False):
    for kind, pattern in SECRETS.items():
        hits = len(re.findall(pattern, value))
        if hits:
            report('WARN' if history else 'BLOCK', scope, path, kind, hits)
    if history:
        return
    # Keep official business addresses and obvious test placeholders separate.
    emails = {x.lower() for x in EMAIL.findall(value)}
    other = {x for x in emails if x != 'hello.asnm@gmail.com' and not x.endswith(('@iflabnext.com', '@example.com', '@example.org', '@example.net'))}
    if other:
        report('BLOCK' if ai else 'WARN', scope, path, 'non-brand-email-review', len(other))
    if ai and emails - other:
        report('BLOCK', scope, path, 'email-not-permitted-in-ai-reference', len(emails-other))
    for label, pattern in [('mobile-pattern', PHONE), ('identity-number-pattern', RRN), ('preview-site-reference', PREVIEW), ('linkedin-profile-link', LINKEDIN)]:
        n = len(pattern.findall(value))
        if n:
            report('BLOCK' if ai else 'WARN', scope, path, label, n)
    if ai and re.search(r'\b[0-9a-f]{32,}\b|\bG-[A-Z0-9]{8,}\b', value, re.I):
        report('BLOCK', scope, path, 'identifier-not-permitted-in-ai-reference')

def unsafe_path(path):
    p = Path(path)
    n = p.name.lower()
    return ((n.startswith('.env') and n not in {'.env.example', '.env.sample'})
            or n in {'id_rsa','id_ed25519','credentials.json','service-account.json'}
            or p.suffix.lower() in {'.pem','.key','.p12','.pfx','.kdbx','.bak','.sql','.zip','.tar','.gz'}
            or any(x in {'.git','node_modules','__pycache__'} for x in p.parts))

def read_file(p, scope, rel):
    if p.is_symlink():
        report('BLOCK', scope, rel, 'symbolic-link-review-required')
        return
    if unsafe_path(rel):
        report('BLOCK', scope, rel, 'unexpected-sensitive-or-backup-file')
    if scope == 'public' and Path(rel).name in INTERNAL:
        report('BLOCK', scope, rel, 'internal-document-in-public-artifact')
    if scope == 'repository' and str(rel) in INTERNAL:
        report('WARN', scope, rel, 'internal-document-in-public-repository')
    if not p.is_file():
        report('WARN', scope, rel, 'unreadable-file')
        return
    if p.suffix.lower() == '.pdf':
        if scope == 'repository':
            # The same PDFs are checked in the deployment artifact below.
            return
        if not shutil.which('pdftotext') or not shutil.which('pdfinfo'):
            report('BLOCK', scope, rel, 'pdf-inspection-tools-unavailable')
            return
        try:
            extracted = subprocess.check_output(['pdftotext', '-layout', str(p), '-'], stderr=subprocess.DEVNULL, timeout=30)
            metadata = subprocess.check_output(['pdfinfo', str(p)], stderr=subprocess.DEVNULL, timeout=30)
            if not extracted.strip():
                report('WARN', scope, rel, 'pdf-no-extractable-text-manual-review')
            inspect_text((extracted+metadata).decode('utf-8', errors='replace'), scope, rel)
        except (subprocess.SubprocessError, OSError):
            report('BLOCK', scope, rel, 'pdf-inspection-failed')
        return
    if p.suffix.lower() not in TEXT and p.name not in {'.gitignore','_headers'}:
        return
    if p.stat().st_size > LIMIT:
        report('WARN', scope, rel, 'large-text-file-manual-review')
        return
    inspect_text(p.read_text(encoding='utf-8', errors='replace'), scope, rel, ai=(scope == 'public' and str(rel) in AI))

def history_scan():
    # Scan unique reachable text blobs from the checked-out main/PR history.
    # Historical findings are warnings: previously rotated credentials may remain.
    objects = git('rev-list','--objects','HEAD').decode('utf-8', errors='replace').splitlines()
    count = 0
    skipped = 0
    for entry in objects:
        oid, sep, path = entry.partition(' ')
        if not sep or Path(path).suffix.lower() not in TEXT:
            continue
        if git('cat-file','-t',oid).strip() != b'blob':
            continue
        if int(git('cat-file','-s',oid)) > LIMIT:
            skipped += 1
            continue
        raw = git('cat-file','blob',oid)
        if b'\x00' in raw:
            skipped += 1
            continue
        inspect_text(raw.decode('utf-8', errors='replace'), 'history', path, history=True)
        count += 1
    print(f'History: {count} reachable text blobs checked; {skipped} large/binary blobs skipped. Other branches, forks, images and historical PDFs not covered.')

def main():
    tracked = [p for p in git('ls-files','-z').decode('utf-8').split('\x00') if p]
    for p in tracked:
        read_file(ROOT/p, 'repository', p)
    if not SITE.is_dir():
        raise SystemExit('Missing prepared public artifact')
    published = [p for p in SITE.rglob('*') if p.is_file() or p.is_symlink()]
    for p in published:
        read_file(p, 'public', p.relative_to(SITE).as_posix())
    history_scan()
    print_findings()
    print(f'Audit summary: {len(tracked)} tracked files; {len(published)} deployment files; {blocked} blocking findings; {warnings} review warnings.')
    print('This is a pattern-based audit, not a comprehensive security certification. No finding values are printed.')
    return 1 if blocked else 0

if __name__ == '__main__':
    sys.exit(main())
