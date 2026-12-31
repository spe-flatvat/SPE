"""Fetch a fixed commit fresh and compare every delivered file with its MANIFEST.  usage: verify.py <commit> <subdir or .>"""
import csv, hashlib, subprocess, sys, tempfile, os
DEST='handoff/claude-v1-investment-capacity-response-20261231'
commit, sub = sys.argv[1], sys.argv[2]
if sub != '.': DEST += '/' + sub
def git(*a, cwd): return subprocess.run(['/usr/bin/git', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
url = git('remote', 'get-url', 'origin', cwd='/home/claude/h4/n').strip()
d = tempfile.mkdtemp(dir='/home/claude/h12/tmp')
git('init', '-q', cwd=d); git('remote', 'add', 'origin', url, cwd=d); git('config', 'core.autocrlf', 'false', cwd=d)
git('sparse-checkout', 'set', '--no-cone', f'/{DEST}/', cwd=d)
git('fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', commit, cwd=d); git('checkout', '-q', 'FETCH_HEAD', cwd=d)
rows = list(csv.DictReader(open(os.path.join(d, DEST, 'MANIFEST.csv'))))
bad = []
for r in rows:
    b = open(os.path.join(d, DEST, r['path']), 'rb').read()
    if len(b) != int(r['size']) or hashlib.sha256(b).hexdigest() != r['sha256']: bad.append(r['path'])
print('files', len(rows), 'mismatch', bad)
print(git('ls-remote', 'origin', 'refs/heads/main', 'refs/heads/work/claude-handoff', 'refs/heads/work/chatgpt-handoff', cwd=d))
