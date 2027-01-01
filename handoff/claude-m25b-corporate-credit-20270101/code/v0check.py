import hashlib,sys
from pathlib import Path
B=Path('/home/claude/h27/work/base'); R=Path('/dev/shm/m25b_runs'); P=Path('/dev/shm/m25b_prev')
def files(d): return {str(p.relative_to(d)):hashlib.sha256(p.read_bytes()).hexdigest() for p in d.rglob('*') if p.is_file() and p.relative_to(d).parts[0] not in ('job','stage')}
rows=['case,comparison,files_a,files_b,identical,different,only_a,only_b,different_names']
for c in ['ZERO_SQ','ZERO_F','ZERO_N3','M05_SQ','M05_F','M05_N3']:
    for label,a,b in [('official_vs_V0',B/c,R/f'X_V0_{c}'),('FULL_previous_code_vs_final',P/f'X_FULL_{c}',R/f'X_FULL_{c}')]:
        x,y=files(a),files(b); both=set(x)&set(y)
        diff=sorted(k for k in both if x[k]!=y[k])
        rows.append(f"{c},{label},{len(x)},{len(y)},{len(both)-len(diff)},{len(diff)},{len(set(x)-set(y))},{len(set(y)-set(x))},{';'.join(diff)}")
Path('NonImpact.csv').write_text('\n'.join(rows)+'\n'); print('\n'.join(rows))
