import csv, hashlib, json, shutil, sys
from pathlib import Path
t, driver = sys.argv[1], sys.argv[2]
W = Path('/dev/shm/as')
ref = {r['file']: (int(r['bytes']), r['sha256']) for r in csv.DictReader(open(W/'del/handoff/claude-m24ar-final-comparison-20261227/Results/Raw_Run_Hashes.csv')) if r['tag'] == t}
src = W/'root/runs'/('X_'+t)
got = {p.name: (p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(src.glob('*.csv'))} if src.is_dir() else {}
res = dict(tag=t, driver=driver, reference=len(ref), regenerated=len(got), match=sum(got.get(k) == v for k, v in ref.items()),
           differ=sorted(k for k in ref if k in got and got[k] != ref[k]), missing=sorted(set(ref)-set(got)), extra=sorted(set(got)-set(ref)),
           other_files=sorted(str(p.relative_to(src)) for p in src.rglob('*') if p.is_file() and p.suffix != '.csv') if src.is_dir() else [])
(W/'verify'/(t+'.json')).write_text(json.dumps(res))
if src.is_dir():
    # keep only the recorded CSV files; the rest of the run directory is scratch and fills the memory-backed store
    dest = W/'raw'/t
    dest.mkdir(parents=True, exist_ok=True)
    for q in src.glob('*.csv'):
        shutil.copyfile(q, dest/q.name)
    if res['match'] == res['reference']:
        shutil.rmtree(src)
print(t, 'match', res['match'], '/', res['reference'], 'differ', len(res['differ']), 'missing', len(res['missing']), 'extra', len(res['extra']), flush=True)
