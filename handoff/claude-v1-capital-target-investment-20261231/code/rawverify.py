"""Fetch a fixed commit and compare raw files with Raw_Index.csv.  usage: rawverify.py <commit> <stage: raw/main|raw/diagnostics>"""
import csv, hashlib, subprocess, sys, tempfile, os
DEST = 'handoff/claude-v1-capital-target-investment-20261231'
commit, stage = sys.argv[1], sys.argv[2]
def git(*a, cwd): return subprocess.run(['/usr/bin/git', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
url = git('remote', 'get-url', 'origin', cwd='/home/claude/h4/n').strip()
d = tempfile.mkdtemp(dir='/home/claude/h14/tmp')
git('init', '-q', cwd=d); git('remote', 'add', 'origin', url, cwd=d); git('config', 'core.autocrlf', 'false', cwd=d)
git('sparse-checkout', 'set', '--no-cone', f'/{DEST}/{stage}/', f'/{DEST}/Raw_Index.csv', cwd=d)
git('fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', commit, cwd=d); git('checkout', '-q', 'FETCH_HEAD', cwd=d)
rows = [r for r in csv.DictReader(open(os.path.join(d, DEST, 'Raw_Index.csv'))) if r['stage'] == stage]
bad = []
for r in rows:
    p = os.path.join(d, DEST, stage, r['run'], r['file'])
    if not os.path.exists(p): bad.append(('missing', p)); continue
    b = open(p, 'rb').read()
    if len(b) != int(r['size']) or hashlib.sha256(b).hexdigest() != r['sha256']: bad.append(('differs', p))
print(stage, 'files', len(rows), 'mismatch', len(bad), bad[:5])
