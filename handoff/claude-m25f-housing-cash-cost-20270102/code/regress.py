#!/usr/bin/env python3
"""Byte-for-byte switch-off regression.  usage: regress.py RUNS_DIR SP_RAW_DIR HS_RAW_DIR OUT_CSV
RUNS_DIR: X_RG_<name> reruns made with the new stage and SPE_M25F_OWNER_COST unset."""
import csv
import hashlib
import sys
from pathlib import Path

runs, sp, hs, out = map(Path, sys.argv[1:5])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows = []
for run in sorted(runs.glob('X_RG_*')):
    name = run.name[5:]
    fixed_dir = (hs if name.startswith('HS') else sp) / name
    fixed = {p.name: sha(p) for p in fixed_dir.glob('*.csv')}
    new = {p.name: sha(p) for p in run.glob('*.csv')}
    diff = sorted(n for n in fixed if n in new and new[n] != fixed[n])
    missing = sorted(set(fixed) - set(new))
    extra = sorted(set(new) - set(fixed))
    rows.append(dict(run=name, fixed_files=len(fixed), different=len(diff), missing=len(missing), extra=len(extra),
                     names=';'.join(diff + missing + extra),
                     status='PASS' if fixed and not (diff or missing or extra) else 'DIFF'))
with out.open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r['run'], r['fixed_files'], r['different'], r['missing'], r['extra'], r['status'], r['names'][:200])
