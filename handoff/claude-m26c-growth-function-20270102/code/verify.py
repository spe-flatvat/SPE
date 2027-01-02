#!/usr/bin/env python3
"""verify.py <fresh checkout>  -- size/SHA256 of every delivered file and of every fixed reference."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
d = root / 'handoff/claude-m26c-growth-function-20270102'


def check(p, size, digest):
    b = p.read_bytes()
    return len(b) == int(size) and hashlib.sha256(b).hexdigest() == digest


man = list(csv.DictReader(open(d / 'Manifest_SHA256.csv')))
listed = {r['path'] for r in man}
actual = {str(p.relative_to(d)) for p in d.rglob('*') if p.is_file()} - {'Manifest_SHA256.csv'}
bad = [r['path'] for r in man if not check(d / r['path'], r['size'], r['sha256'])]
print('delivered', len(actual) + 1, 'bytes', sum(p.stat().st_size for p in d.rglob('*') if p.is_file()),
      'mismatch', bad[:5], 'missing', sorted(listed - actual)[:5], 'extra', sorted(actual - listed)[:5])
trees = {}


def blob(commit, path):
    if commit not in trees:
        out = subprocess.run(['/usr/bin/git', 'ls-tree', '-r', commit, '--', 'handoff'], cwd=root, capture_output=True, text=True, check=True).stdout
        trees[commit] = {line.split('\t', 1)[1]: line.split()[2] for line in out.splitlines()}
    return trees[commit].get(path)


refs = [(r['source_commit'], r['source_path'], r['size'], r['sha256']) for n in ('Base_Reference', 'SAIDX_Reference') for r in csv.DictReader(open(d / ('results/%s.csv' % n)))]
index = list(csv.DictReader(open(d / 'Raw_Index.csv')))
refs += [(r['ref_commit'], r['ref_path'], r['size'], r['sha256']) for r in index if r['ref_commit']]
refbad = sorted({(c, p) for c, p, s, h in set(refs) if blob(c, p) is None or blob(c, p) != blob('HEAD', p) or not check(root / p, s, h)})
stored = [r for r in index if not r['ref_commit']]
storedbad = [r['stored_path'] for r in stored if not check(d / r['stored_path'], r['size'], r['sha256'])]
print('references', len(set(refs)), 'bad', refbad[:5], '| raw index rows', len(index), 'stored-in-delivery bad', storedbad[:5])
