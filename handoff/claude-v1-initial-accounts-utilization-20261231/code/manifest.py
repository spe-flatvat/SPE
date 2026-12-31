"""MANIFEST.csv for the delivery folder and Raw_Index.csv for the run outputs."""
import csv, hashlib
from pathlib import Path
H = Path('/home/claude/h12'); D = H / 'd'; R = H / 'st4/runs'
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
MAIN = ['X_P_SQ', 'X_I_SQ', 'X_C_SQ', 'X_I_F2', 'X_C_F2', 'X_I_N3', 'X_C_N3', 'X_I30_SQ', 'X_C30_SQ', 'X_I30_F2', 'X_C30_F2', 'X_I30_N3', 'X_C30_N3']
DIAG = ['X_D_BASE', 'X_D_GOV', 'X_D_EXP', 'X_D_GE', 'X_D_SHIFT', 'X_D_DW', 'X_D_SP', 'X_D_IM', 'X_D_WAGE', 'X_D_NR', 'X_D_AC0']
rows = []
for stage, runs in (('raw/main', MAIN), ('raw/diagnostics', DIAG)):
    for run in runs:
        files = sorted((R / run).glob('*.csv'))
        assert files, run
        rows += [dict(stage=stage, run=run, file=f.name, size=f.stat().st_size, sha256=h(f)) for f in files]
with open(D / 'Raw_Index.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
m = [dict(path=p.relative_to(D).as_posix(), size=p.stat().st_size, sha256=h(p)) for p in sorted(D.rglob('*')) if p.is_file() and p.name != 'MANIFEST.csv']
with open(D / 'MANIFEST.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['path', 'size', 'sha256'], lineterminator='\n'); w.writeheader(); w.writerows(m)
for s in ('raw/main', 'raw/diagnostics'):
    x = [r for r in rows if r['stage'] == s]; print(s, len(x), round(sum(r['size'] for r in x) / 1e6), 'MB')
print('delivery files', len(m))
