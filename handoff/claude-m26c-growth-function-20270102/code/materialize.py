#!/usr/bin/env python3
"""materialize.py <repo> <out>: fixed originals (OFF = M-25f, SAIDX = M-26b) as folders of links, SHA-256 checked."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
A = repo / 'handoff/claude-m26b-government-expenditure-20270102'
B = repo / 'handoff/claude-m26b-followup-20270102'
cache, bad, count = {}, [], 0


def source(commit, path, digest):
    p = repo / path
    if p.is_file():
        return p
    p = out / 'blobs' / digest
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(subprocess.run(['git', 'show', commit + ':' + path], cwd=repo, check=True,
                                     capture_output=True).stdout)
    return p


def put(kind, name, file, src, digest):
    global count
    if src not in cache:
        cache[src] = hashlib.sha256(src.read_bytes()).hexdigest()
    if cache[src] != digest:
        bad.append((kind, name, file))
    t = out / kind / name / file
    t.parent.mkdir(parents=True, exist_ok=True)
    if not t.is_symlink():
        t.symlink_to(src.resolve())
    count += 1


for r in csv.DictReader(open(A / 'results/Base_Reference.csv')):
    put('fixed', r['case'], r['file'], source(r['source_commit'], r['source_path'], r['sha256']), r['sha256'])
for delivery, prefix in ((A, 'S1_DF_M05_'), (B, 'S1_')):
    for r in csv.DictReader(open(delivery / 'Raw_Index.csv')):
        if not r['run'].startswith(prefix):
            continue
        src = (source(r['ref_commit'], r['ref_path'], r['sha256']) if r['ref_commit']
               else delivery / r['stored_path'])
        put('saidx', r['run'][3:], r['file'], src, r['sha256'])
print('files', count, 'mismatch', len(bad), bad[:3])
for k in ('fixed', 'saidx'):
    print(k, sorted((d.name, len(list(d.iterdir()))) for d in (out / k).iterdir()))
