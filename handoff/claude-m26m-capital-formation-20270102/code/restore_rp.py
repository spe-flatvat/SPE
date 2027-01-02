#!/usr/bin/env python3
"""restore_rp.py <git clone> <out dir>: restore every CSV of the 12 R and 12 P fixed originals and check size + SHA-256.
R comes from the M-26i raw index, P from the M-26j raw index.  Writes <out>/<r|p>/<case>/ and <out>/Sources.csv."""
import csv
import hashlib
import io
import subprocess
import sys
from pathlib import Path

csv.field_size_limit(10**9)
REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2])
M26I = '3469a97acf583c2ba9d966d6523f0da6bd3db4f6'
M26J = '03676af84e4b32db6c8a8a6bf8e6975c22c45d69'
DI = 'handoff/claude-m26i-expansion-investment-20270102'
DJ = 'handoff/claude-m26j-provisional-integration-20270102'


def git(*args, data=None):
    return subprocess.run(['git', '-C', str(REPO), *args], input=data, check=True, capture_output=True).stdout


wanted = []
for commit, base, head, gen in ((M26I, DI, 'R_', 'r'), (M26J, DJ, 'P_', 'p')):
    for r in csv.DictReader(io.StringIO(git('show', '%s:%s/Raw_Index.csv' % (commit, base)).decode('utf-8-sig'))):
        if not r['run'].startswith(head):
            continue
        c = r['ref_commit'] or commit
        p = r['ref_path'] or (r['stored_path'] if r['stored_path'].startswith('handoff/') else base + '/' + r['stored_path'])
        wanted.append(dict(generation=gen, case=r['run'][len(head):], file=r['file'], bytes=int(r['size']), sha256=r['sha256'],
                           ref_commit=c, ref_path=p, index='%s:%s/Raw_Index.csv' % (commit, base)))
trees = {}
for c in sorted({w['ref_commit'] for w in wanted}):
    trees[c] = {line.split('\t', 1)[1]: line.split()[2]
                for line in git('ls-tree', '-r', c, '--', 'handoff').decode().splitlines()}
for w in wanted:
    w['oid'] = trees[w['ref_commit']][w['ref_path']]
oids = sorted({w['oid'] for w in wanted})
git('-c', 'fetch.negotiationAlgorithm=noop', 'fetch', 'origin', '--no-tags', '--no-write-fetch-head',
    '--recurse-submodules=no', '--filter=blob:none', '--stdin', data=('\n'.join(oids) + '\n').encode())
raw = git('cat-file', '--batch', data=('\n'.join(oids) + '\n').encode())
blob, pos = {}, 0
while pos < len(raw):
    end = raw.index(b'\n', pos)
    oid, _, size = raw[pos:end].split()
    blob[oid.decode()] = raw[end + 1:end + 1 + int(size)]
    pos = end + 2 + int(size)
for w in wanted:
    b = blob[w['oid']]
    assert len(b) == w['bytes'] and hashlib.sha256(b).hexdigest() == w['sha256'], w
    d = OUT / w['generation'] / w['case']
    d.mkdir(parents=True, exist_ok=True)
    (d / w['file']).write_bytes(b)
with open(OUT / 'Sources.csv', 'w', newline='') as h:
    wr = csv.DictWriter(h, fieldnames=['generation', 'case', 'file', 'bytes', 'sha256', 'ref_commit', 'ref_path', 'index'],
                        lineterminator='\n', extrasaction='ignore')
    wr.writeheader()
    wr.writerows(wanted)
print('files', len(wanted), 'unique', len(oids), 'runs', len({(w['generation'], w['case']) for w in wanted}))
