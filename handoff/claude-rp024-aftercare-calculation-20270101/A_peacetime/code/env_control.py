"""Same runtime, same interpreter: compound-risk reruns (made during the earlier independent check) minus the formal originals.
usage: python3 -I -B env_control.py <candidate package> <formal raw dir> <rerun runs dir> <batch log> <out csv>"""
import sys
from pathlib import Path
source = (Path(__file__).with_name('extract_a.py')).read_text()
head = source[:source.index("USED = ['Kernel_ON_Annual'")]
exec(compile(head, 'extract_a_head', 'exec'))
rows = []
for tag in ('ZERO', 'M05'):
    for policy in ('SQ', 'F', 'N3'):
        case = f'{tag}_{policy}'
        a, _, _ = table(formal / f'X_{case}')
        b, _, _ = table(pzruns / f'X_{case}')
        for key in KEYS:
            d = (b[key].astype(float) - a[key].astype(float)).abs()
            rel = d / a[key].astype(float).abs().where(a[key].astype(float).abs() > 1e-9)
            rows.append(dict(case=case, indicator=key, max_abs=d.max(), max_relative=rel.max()))
r = pd.DataFrame(rows)
r.to_csv(out, index=False, float_format='%.6g')
print(r.groupby('case')[['max_relative']].max().to_string())
print(r.sort_values('max_relative', ascending=False).head(5).to_string(index=False))
print(r.groupby('indicator').max_abs.max().sort_values(ascending=False).head(6).to_string())
