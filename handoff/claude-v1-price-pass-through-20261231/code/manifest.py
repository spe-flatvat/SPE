import csv, hashlib
from pathlib import Path
H = Path('/home/claude/h16'); D = H / 'd'; R = Path('/home/claude/h14/st6/runs')
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ALL = sorted(p.name for p in R.glob('X_P*'))
MAIN = [r for r in ALL if r.split('_')[1] in ('P', 'PW', 'PWK', 'PM')]
DIAG = [r for r in ALL if r not in MAIN]
rows = []
for stage, runs in (('raw/main', MAIN), ('raw/diagnostics', DIAG)):
    for run in runs:
        files = sorted((R / run).glob('*.csv')); assert files, run
        rows += [dict(stage=stage, run=run, file=f.name, size=f.stat().st_size, sha256=h(f)) for f in files]
with open(D / 'Raw_Index.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
m = [dict(path=p.relative_to(D).as_posix(), size=p.stat().st_size, sha256=h(p)) for p in sorted(D.rglob('*')) if p.is_file() and p.name != 'MANIFEST.csv']
with open(D / 'MANIFEST.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['path', 'size', 'sha256'], lineterminator='\n'); w.writeheader(); w.writerows(m)
import os
for stage, runs in (('main', MAIN), ('diagnostics', DIAG)):
    for r in rows:
        if r['stage'] == 'raw/' + stage:
            d = H / 'rawstage' / stage / r['run']; d.mkdir(parents=True, exist_ok=True)
            if not (d / r['file']).exists(): os.link(R / r['run'] / r['file'], d / r['file'])
    x = [r for r in rows if r['stage'] == 'raw/' + stage]; print(stage, len(ALL), len(x), round(sum(r['size'] for r in x) / 1e6), 'MB')
print('delivery files', len(m))
