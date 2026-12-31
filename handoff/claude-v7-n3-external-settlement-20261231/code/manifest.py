import csv, hashlib, os
from pathlib import Path
H = Path('/home/claude/h17'); D = H / 'd'; R = H / 'st/runs'
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
MAIN = ['X_B_N3', 'X_R_N3', 'X_BM_N3', 'X_RM_N3', 'X_B_SQ', 'X_R_SQ', 'X_B_F2', 'X_R_F']
DIAG = ['X_BM_SQ', 'X_RM_SQ', 'X_RX_N3', 'X_O_N3', 'X_R30_N3']
rows = []
for stage, runs in (('main', MAIN), ('diagnostics', DIAG)):
    for run in runs:
        files = sorted((R / run).glob('*.csv')); assert files, run
        for f in files:
            rows.append(dict(stage='raw/' + stage, run=run, file=f.name, size=f.stat().st_size, sha256=h(f)))
            d = H / 'rawstage' / stage / run; d.mkdir(parents=True, exist_ok=True)
            if not (d / f.name).exists():
                os.link(f, d / f.name)
with open(D / 'Raw_Index.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
m = [dict(path=p.relative_to(D).as_posix(), size=p.stat().st_size, sha256=h(p)) for p in sorted(D.rglob('*')) if p.is_file() and p.name != 'MANIFEST.csv']
with open(D / 'MANIFEST.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['path', 'size', 'sha256'], lineterminator='\n'); w.writeheader(); w.writerows(m)
for s in ('raw/main', 'raw/diagnostics'):
    x = [r for r in rows if r['stage'] == s]; print(s, len(x), round(sum(r['size'] for r in x) / 1e6), 'MB')
print('delivery files', len(m))
