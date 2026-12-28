import csv,hashlib,os,sys
from pathlib import Path
R=Path('r/handoff'); d=R/'chatgpt-post-m24-final-integration-20261229'; md=R/'claude-m24at-final-credit-closure-20261227'
rs={r['path']:r['sha256'] for r in csv.DictReader(open(d/'Raw_Source_Manifest.csv'))}
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for run in sorted(Path('root/runs').glob('X_*')):
    tag=run.name[2:]
    if not (run/'Kernel_ON_Annual.csv').exists(): continue
    mine={p.name:h(p) for p in run.glob('*.csv')}
    if tag.startswith('FINAL'):
        ref={k.split('/')[2]:v for k,v in rs.items() if k.split('/')[1]==tag}
    elif tag.startswith('OFF_'):
        ref={p.name:h(p) for p in (md/'Raw'/tag[4:]).glob('*.csv')}
    else: continue
    common=set(mine)&set(ref); diff=sorted(k for k in common if mine[k]!=ref[k])
    print(tag,'mine',len(mine),'ref',len(ref),'identical',len(common)-len(diff),'differ',diff[:8],len(diff),'only_mine',sorted(set(mine)-set(ref))[:5],'only_ref',sorted(set(ref)-set(mine))[:5])
