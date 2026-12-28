#!/bin/bash
set -euo pipefail
C=75b0db52fbfcf05fb54066fda741d075300a54ab
P=handoff/claude-post-m24-dividend-financial-structure-20261228
AT=post-fixed/handoff/claude-m24at-final-credit-closure-20261227
PKG=fixed/handoff/chatgpt-m22-integrated-runtime-20261224
git -C spe archive "$C" "$P/Runtime" "$P/Code" "$P/Config" "$P/Manifest.csv" "$P/Report.md" "$P/Evidence_Ledger.md" "$P/Independent_Verification_Handoff.md" "$P/Reuse_Register.csv" | tar -x -C c-source
D=c-source/$P
head -2 "$D/Manifest.csv"
python - "$D" <<'PY'
import csv, hashlib, sys
from pathlib import Path
root=Path(sys.argv[1])
rows=list(csv.DictReader((root/'Manifest.csv').open()))
print(rows[0],flush=True)
files={str(p.relative_to(root)):p for p in root.rglob('*') if p.is_file()}
checked=0
for row in rows:
    path=row['path'].split(root.name+'/')[-1]
    if path in files:
        data=files[path].read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha256'],path
        assert len(data)==int(row.get('bytes',row.get('size','0'))),path
        checked+=1
print('SHA256 and size checked',checked,flush=True)
assert checked>=len(list((root/'Runtime').rglob('*.py')))+len(list((root/'Config').glob('*')))
PY
cp -a "$D/Runtime/bank_cb" c-run/stages/
cp -a "$D/Config/." c-delivery/Config/
python - "$D" "$AT" <<'PY'
import sys,re
from pathlib import Path
d,at=map(Path,sys.argv[1:])
jobs={}
for path in sorted((d/'Config').glob('Jobs*.txt')):
    for line in path.read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            tag=line.split()[0]
            assert tag not in jobs or jobs[tag]==line,tag
            jobs[tag]=line
out=Path('c-delivery/Config')
a=[f'C3_GM_{c}_P_{p}' for c in ('PZ','CP') for p in ('SQ','F','N3')]+['C3_G0_PZ_P_N3','C3_GM_NA_P_SQ']
b=[f'{v}_GM_{c}_P_{p}' for v in ('C1','C2') for c in ('PZ','CP') for p in ('SQ','F','N3')]
b+=['C3P_GM_CP_P_SQ','C3R_GM_CP_P_SQ','C1_G0_PZ_P_N3','C2_G0_PZ_P_N3']
s=[tag for tag in jobs if tag in ('C3P_GM_CP_P_F','C3NF_GM_CP_P_N3') or re.fullmatch(r'C1\w+_GM_(?:CP|PZ)_P_N3',tag)]
c=[tag for tag in jobs if re.fullmatch(r'C3_(?:GM|G0)_\w+_P_(?:SQ|F|N3)',tag) and tag not in a]
print('A',a,'B',b,'S',s,'C',c,flush=True)
base=next(line for line in (at/'Config/Jobs.txt').read_text().splitlines() if line.startswith('GM_CP_P_SQ '))
order=['C3P_GM_CP_P_SQ','C3R_GM_CP_P_SQ',*a,*[k for k in b if k not in ('C3P_GM_CP_P_SQ','C3R_GM_CP_P_SQ')],*s]
(out/'Independent_Jobs.txt').write_text('OFF_'+base+'\n'+'\n'.join(jobs[k] for k in order)+'\n')
(out/'Remaining_C3_Jobs.txt').write_text('\n'.join(jobs[k] for k in c)+'\n')
PY
export PATH="$PWD/post-uv/venv/bin:$PATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -c 'import sys,numpy,pandas,scipy;print(sys.version,numpy.__version__,pandas.__version__,scipy.__version__)' | tee c-delivery/Logs/Environment.txt
bash "$AT/Repro_Code/repro.sh" "$PKG" c-run c-delivery/Config/Independent_Jobs.txt "$AT/Config" 7 | tee c-delivery/Logs/Execution.log
