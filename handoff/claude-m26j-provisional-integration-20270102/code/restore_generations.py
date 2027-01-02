#!/usr/bin/env python3
"""restore_generations.py <git clone> <out dir>: restore the fixed originals used for the comparison data.

For every generation and case the file list, commit, path, size and SHA-256 come from the fixed index of that
generation.  Blobs are fetched in one batch, checked against the index and written to <out>/<generation>/<case>/.
Sources.csv lists every file used.  Nothing is recalculated here."""
import csv
import hashlib
import io
import os
import subprocess
import sys
from pathlib import Path

csv.field_size_limit(10**9)
REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2])
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
FULL = set(a for a in sys.argv[3:])  # <generation>/<case> restored with every file (regression comparisons)
FILES = ('Kernel_ON_Annual', 'Volume_Measure_Annual', 'Investment_Price_Annual', 'Credit_Annual',
         'External_Finance_Annual', 'Native_Government_Scopes', 'Kernel_ON_Fiscal')
V70 = 'd8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74'
PZ = '753e0457250c4269f9c5bc19ecde8c2f088fc732'
M25 = 'b37a1c501dbd2e2af0c27acedc6cfda52ad08c50'
LIM = '3cdaa021a9edc6c04686b878a6c3dc74326d19b2'
M26I = '3469a97acf583c2ba9d966d6523f0da6bd3db4f6'
M26H = '2b9646e3802bc218656d787e7549b1f4afa026b9'
D25 = 'handoff/claude-m25f-housing-cash-cost-20270102'
DLIM = 'handoff/chatgpt-m25f-limited-verification-compare-20270102'
DPZ = 'handoff/claude-rp024-aftercare-calculation-20270101/A_peacetime'
DI = 'handoff/claude-m26i-expansion-investment-20270102'
DH = 'handoff/claude-m26h-price-demand-calibration-20270102'


def git(*args, data=None):
    return subprocess.run(['git', '-C', str(REPO), *args], input=data, check=True, capture_output=True).stdout


def table(commit, path):
    return list(csv.DictReader(io.StringIO(git('show', '%s:%s' % (commit, path)).decode('utf-8-sig'))))


wanted = []  # generation, case, file, commit, path, bytes, sha256, index


def want(gen, case, name, commit, path, size, sha, index):
    wanted.append(dict(generation=gen, case=case, file=name, ref_commit=commit, ref_path=path,
                       bytes=int(size), sha256=sha, index=index))


names = {f + '.csv' for f in FILES}
# v7.0 compound: formal raw index (cases without the DF_ prefix)
idx = '%s:engine/m24_v7_candidate/data/Raw_Index.csv' % V70
for r in table(V70, 'engine/m24_v7_candidate/data/Raw_Index.csv'):
    n = r['path'].split('/')[-1]
    if n in names:
        want('v70', 'DF_' + r['case'], n, r['source_commit'], r['source_path'], r['bytes'], r['sha256'], idx)
# v7.0 peacetime
idx = '%s:%s/Raw_Index_PZ.csv' % (PZ, DPZ)
for r in table(PZ, DPZ + '/Raw_Index_PZ.csv'):
    n = r['path'].split('/')[-1]
    if n in names:
        want('v70', 'DFC_' + r['case'], n, PZ, '%s/%s' % (DPZ, r['path']), r['bytes'], r['sha256'], idx)
# M-25: fixed M-25f originals; the two cases completed by the limited verification use its index
lim = table(LIM, DLIM + '/evidence/New_Raw_Index.csv')
limited = {r['tag'] for r in lim}
for r in lim:
    if r['file'] in names:
        path = r['source_path']
        commit = r['source_commit'] or LIM
        if commit == 'delivery':  # stored inside the limited-verification delivery itself
            commit, path = LIM, '%s/%s' % (DLIM, path)
        want('m25', r['tag'], r['file'], commit, path, r['bytes'], r['sha256'],
             '%s:%s/evidence/New_Raw_Index.csv' % (LIM, DLIM))
listing = git('ls-tree', '-r', M25, D25 + '/raw').decode().splitlines()
manifest = {r['path' if 'path' in r else 'file']: r for r in table(M25, D25 + '/Manifest.csv')}
for line in listing:
    meta, path = line.split('\t')
    case, n = path.split('/')[-2:]
    if case in CASES and case not in limited and n in names:
        key = path if path in manifest else path[len(D25) + 1:]
        m = manifest.get(key)
        want('m25', case, n, M25, path, (m.get('bytes') or m.get('size')) if m else -1, m['sha256'] if m else '',
             '%s:%s/Manifest.csv' % (M25, D25))
# M-26i R and W (W = the P settings, three cases)
for r in table(M26I, DI + '/Raw_Index.csv'):
    head = r['run'].split('_')[0]
    if head in ('R', 'W', 'WVT', 'C') and (head != 'C' or 'c/' + r['run'].split('_', 1)[1] in FULL) and (r['file'] in names or {'R': 'r', 'W': 'w', 'WVT': 'wvt', 'C': 'c'}[head] + '/' + r['run'].split('_', 1)[1] in FULL):
        commit = r['ref_commit'] or M26I
        path = r['ref_path'] or (r['stored_path'] if r['stored_path'].startswith('handoff/') else DI + '/' + r['stored_path'])
        want({'R': 'r', 'W': 'w', 'WVT': 'wvt', 'C': 'c'}[head], r['run'].split('_', 1)[1], r['file'], commit, path, r['size'], r['sha256'],
             '%s:%s/Raw_Index.csv' % (M26I, DI))
for r in table(M26H, DH + '/Raw_Index.csv'):
    if r['run'].startswith('K04_') and r['file'] in names:
        commit = r['ref_commit'] or M26H
        path = r['ref_path'] or (r['stored_path'] if r['stored_path'].startswith('handoff/') else DH + '/' + r['stored_path'])
        want('k04', r['run'][4:], r['file'], commit, path, r['size'], r['sha256'], '%s:%s/Raw_Index.csv' % (M26H, DH))

if os.getenv('DIAG'):
    wanted = []
    for r in table(M26I, DI + '/Raw_Index.csv'):
        head = r['run'].split('_')[0]
        if head in ('C', 'CK') and r['file'] in names:
            commit = r['ref_commit'] or M26I
            path = r['ref_path'] or (r['stored_path'] if r['stored_path'].startswith('handoff/') else DI + '/' + r['stored_path'])
            want(head.lower(), r['run'].split('_', 1)[1], r['file'], commit, path, r['size'], r['sha256'], '%s:%s/Raw_Index.csv' % (M26I, DI))
    for r in table(M26H, DH + '/Raw_Index.csv'):
        if r['run'].startswith('K_') and r['file'] in names:
            commit = r['ref_commit'] or M26H
            path = r['ref_path'] or (r['stored_path'] if r['stored_path'].startswith('handoff/') else DH + '/' + r['stored_path'])
            want('k', r['run'][2:], r['file'], commit, path, r['size'], r['sha256'], '%s:%s/Raw_Index.csv' % (M26H, DH))

# resolve blob ids from the trees, fetch missing blobs once, then read and check
by_commit = {}
for w in wanted:
    by_commit.setdefault(w['ref_commit'], []).append(w)
for commit, group in by_commit.items():
    paths = sorted({w['ref_path'] for w in group})
    found = {}
    for line in git('ls-tree', commit, '--', *paths).decode().splitlines():
        meta, path = line.split('\t')
        found[path] = meta.split()[2]
    for w in group:
        w['oid'] = found[w['ref_path']]
oids = sorted({w['oid'] for w in wanted})
subprocess.run(['git', '-C', str(REPO), '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', 'origin', '--no-tags',
                '--no-write-fetch-head', '--recurse-submodules=no', '--filter=blob:none', '--stdin'],
               input=('\n'.join(oids) + '\n').encode(), check=True, capture_output=True)
for w in wanted:
    raw = git('cat-file', 'blob', w['oid'])
    sha = hashlib.sha256(raw).hexdigest()
    if w['bytes'] < 0:
        w['bytes'] = len(raw)
    assert len(raw) == w['bytes'], (w, len(raw))
    if w['sha256']:
        assert sha == w['sha256'], (w, sha)
        w['checked'] = 'size+sha256'
    else:
        w['checked'] = 'size+git_blob'
        w['sha256'] = sha
    d = OUT / w['generation'] / w['case']
    d.mkdir(parents=True, exist_ok=True)
    (d / w['file']).write_bytes(raw)
with open(OUT / 'Sources.csv', 'w', newline='') as h:
    keys = ['generation', 'case', 'file', 'bytes', 'sha256', 'ref_commit', 'ref_path', 'index', 'checked']
    wr = csv.DictWriter(h, fieldnames=keys, lineterminator='\n', extrasaction='ignore')
    wr.writeheader()
    wr.writerows(sorted(wanted, key=lambda w: (w['generation'], w['case'], w['file'])))
count = {}
for w in wanted:
    count.setdefault(w['generation'], set()).add(w['case'])
print({k: (len(v), sum(1 for w in wanted if w['generation'] == k)) for k, v in sorted(count.items())})
print(sum(w['checked'] == 'size+git_blob' for w in wanted), 'files without a listed SHA-256')
