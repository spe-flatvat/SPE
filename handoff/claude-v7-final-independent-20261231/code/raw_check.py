"""Independent size/SHA-256 check of every row of data/Raw_Index.csv against the bytes at its source commit."""
import csv, hashlib, subprocess, sys, os
repo, cand, out = sys.argv[1:4]
rows = list(csv.DictReader(open(f'{cand}/data/Raw_Index.csv', encoding='utf-8')))
p = subprocess.Popen(['/usr/bin/git', '-C', repo, 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
res = []
for r in rows:
    p.stdin.write(f"{r['source_commit']}:{r['source_path']}\n".encode()); p.stdin.flush()
    head = p.stdout.readline().split()
    if head[-1] == b'missing':
        res.append(dict(r, got_bytes='', got_sha256='', result='MISSING')); continue
    n = int(head[2]); data = p.stdout.read(n); p.stdout.read(1)
    h = hashlib.sha256(data).hexdigest()
    res.append(dict(r, got_bytes=n, got_sha256=h, result='MATCH' if (n == int(r['bytes']) and h == r['sha256']) else 'DIFF'))
    if os.environ.get('SAVE'):
        d = os.path.join(os.environ['SAVE'], r['path']); os.makedirs(os.path.dirname(d), exist_ok=True); open(d, 'wb').write(data)
p.stdin.close()
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(res[0]), lineterminator='\n'); w.writeheader(); w.writerows(res)
from collections import Counter
print(len(res), Counter(x['result'] for x in res))
print('by kind', Counter((x['custody_kind'], x['source_commit'][:8], x['case']) for x in res))
