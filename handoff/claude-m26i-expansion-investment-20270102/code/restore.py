#!/usr/bin/env python3
"""restore.py <sparse clone> <out dir> <label_case>=<run> ...: restore fixed originals listed in the M-26h Raw_Index.

A run is copied to <out>/X_<label_case>; size and SHA-256 are checked against the index."""
import csv
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

H = 'handoff/claude-m26h-price-demand-calibration-20270102'


def main(repo, out, pairs):
    repo, out = Path(repo), Path(out)
    rows = list(csv.DictReader(open(repo / H / 'Raw_Index.csv', encoding='utf-8')))
    want = dict(p.split('=') for p in pairs)            # target label -> run name in the index
    sel = {t: [r for r in rows if r['run'] == run] for t, run in want.items()}
    missing = [t for t, v in sel.items() if not v]
    if missing:
        raise SystemExit('not in the index: %s' % missing)
    path = lambda r: r['ref_path'] if r['ref_commit'] else H + '/' + r['stored_path']
    need = sorted({'/' + path(r) for v in sel.values() for r in v})
    subprocess.run(['git', '-C', str(repo), 'sparse-checkout', 'add', '--stdin'], input='\n'.join(need), text=True,
                   check=True, capture_output=True)
    n = 0
    for target, v in sel.items():
        d = out / ('X_' + target)
        d.mkdir(parents=True, exist_ok=True)
        for r in v:
            data = (repo / path(r)).read_bytes()
            if len(data) != int(r['size']) or hashlib.sha256(data).hexdigest() != r['sha256']:
                raise SystemExit('differs: %s %s' % (r['run'], r['file']))
            (d / r['file']).write_bytes(data)
            n += 1
    print('restored runs', len(sel), 'files', n)


main(sys.argv[1], sys.argv[2], sys.argv[3:])
