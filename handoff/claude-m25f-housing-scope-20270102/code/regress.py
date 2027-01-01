#!/usr/bin/env python3
"""Byte-for-byte switch-off regression.  usage: regress.py RUNS_DIR CAL_RAW_DIR M25E_MANIFEST M25B_MANIFEST OUT_CSV
RUNS_DIR: reruns made with the new stage and SPE_M25F_HH_RECON unset."""
import hashlib, sys
from pathlib import Path
import pandas as pd

runs, cal = Path(sys.argv[1]), Path(sys.argv[2])
m25e = pd.read_csv(sys.argv[3]).set_index('path')
m25b = pd.read_csv(sys.argv[4]).set_index('path')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows = []
for run in sorted(runs.glob('X_*')):
    name = run.name[2:]
    if name.startswith('CAL'):
        fixed = {p.name: sha(p) for p in (cal / name).glob('*.csv')}
    else:
        table, key = (m25b, 'V0_' + name[2:] if name in ('O_ZERO_SQ', 'O_ZERO_F') else 'CTRL_' + name[2:]) if name.startswith('O_') else (m25e, name)
        prefix = 'raw/%s/' % key
        fixed = {p[len(prefix):]: table.sha256[p] for p in table.index if p.startswith(prefix) and p.endswith('.csv')}
    diff = [n for n, h in fixed.items() if not (run / n).exists() or sha(run / n) != h]
    extra = sorted(p.name for p in run.glob('*.csv') if p.name not in fixed)
    rows.append(dict(run=name, fixed_files=len(fixed), different=len(diff), extra=len(extra),
                     different_names=';'.join(diff), status='PASS' if fixed and not diff and not extra else 'DIFF'))
pd.DataFrame(rows).to_csv(sys.argv[5], index=False, lineterminator='\n')
print(pd.DataFrame(rows)[['run', 'fixed_files', 'different', 'extra', 'status']].to_string(index=False))
