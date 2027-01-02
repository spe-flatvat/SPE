#!/usr/bin/env python3
"""verify.py <checkout>  -- size and SHA-256 of every delivered file and of every fixed original referenced by the raw
index, the comparison sources and the control list.  Missing blobs of a partial clone are fetched first."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

csv.field_size_limit(10**9)
root = Path(sys.argv[1])
d = root / 'handoff/claude-m26j-provisional-integration-20270102'


def git(*a, data=None):
    return subprocess.run(['git', '-C', str(root), *a], input=data, check=True, capture_output=True).stdout


def check(b, size, digest):
    return len(b) == int(size) and hashlib.sha256(b).hexdigest() == digest


man = list(csv.DictReader(open(d / 'Manifest_SHA256.csv')))
listed = {r['path'] for r in man}
actual = {str(p.relative_to(d)) for p in d.rglob('*') if p.is_file()} - {'Manifest_SHA256.csv'}
bad = [r['path'] for r in man if not check((d / r['path']).read_bytes(), r['size'], r['sha256'])]
print('delivered', len(actual) + 1, 'bytes', sum(p.stat().st_size for p in d.rglob('*') if p.is_file()),
      'mismatch', bad[:5], 'missing', sorted(listed - actual)[:5], 'extra', sorted(actual - listed)[:5])

index = list(csv.DictReader(open(d / 'Raw_Index.csv')))
refs = {(r['ref_commit'], r['ref_path'], r['size'], r['sha256']) for r in index if r['ref_commit']}
for n in ('Sources_Comparison', 'Sources_Diagnostic'):
    refs |= {(r['ref_commit'], r['ref_path'], r['bytes'], r['sha256']) for r in csv.DictReader(open(d / 'data' / (n + '.csv')))}
refs |= {(r['commit'], r['path'], r['bytes'], r['sha256']) for r in csv.DictReader(open(d / 'data/Control_References.csv'))}
trees = {}
for commit in sorted({r[0] for r in refs}):
    out = git('ls-tree', '-r', commit, '--', 'handoff', 'engine').decode()
    trees[commit] = {line.split('\t', 1)[1]: line.split()[2] for line in out.splitlines()}
missing = [(c, p) for c, p, _, _ in refs if p not in trees[c]]
oids = sorted({trees[c][p] for c, p, _, _ in refs if p in trees[c]})
git('-c', 'fetch.negotiationAlgorithm=noop', 'fetch', 'origin', '--no-tags', '--no-write-fetch-head',
    '--recurse-submodules=no', '--filter=blob:none', '--stdin', data=('\n'.join(oids) + '\n').encode())
blobs = subprocess.run(['git', '-C', str(root), 'cat-file', '--batch'], input=('\n'.join(oids) + '\n').encode(),
                       check=True, capture_output=True).stdout
info, pos = {}, 0
while pos < len(blobs):
    end = blobs.index(b'\n', pos)
    oid, _, size = blobs[pos:end].split()
    body = blobs[end + 1:end + 1 + int(size)]
    info[oid.decode()] = (int(size), hashlib.sha256(body).hexdigest())
    pos = end + 2 + int(size)
refbad = [(c, p) for c, p, s, h in refs if p in trees[c] and info[trees[c][p]] != (int(s), h)]
stored = [r for r in index if r['stored_path']]
storedbad = [r['stored_path'] for r in stored if not check((d / r['stored_path']).read_bytes(), r['size'], r['sha256'])]
print('references', len(refs), 'unique blobs', len(oids), 'missing', missing[:3], 'bad', refbad[:3],
      '| raw index rows', len(index), 'stored', len(stored), 'bad', storedbad[:3])
