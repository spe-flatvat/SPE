import sys, json, glob; from pathlib import Path
sys.path.insert(0,'/home/claude/h4/n/handoff/chatgpt-v1-common-circulation-integration-20261229/Code')
import pandas as pd
from Results import check, table
rows=[]
for d in sys.argv[1:]:
    d=Path(d); res=check(d)
    claims=table(d,'External_Finance_Annual'); r=table(d,'ROW_Funding')
    fx=r['fx_converted_exports'] if 'fx_converted_exports' in r else 0.0
    gap=(claims.closing_export_claim-claims.opening_export_claim-claims.export_new_unpaid+claims.export_old_recovery+claims.export_assigned_face+r.issue+fx)
    res['export_claim_roll_gap_max']=gap.abs().max()
    it=table(d,'Iterations').reset_index()
    res['evaluations_total']=len(it)
    py=it.groupby('year').size(); res['evaluations_max_year']=int(py.max()); res['evaluations_max_at']=int(py.idxmax()); res['years_over_1800']=int((py>1800).sum())
    rows.append({'run':d.name if not ('crx/' in str(d) and 'ALL' in d.name) else d.name+'_NOBUF',**res})
out=pd.DataFrame(rows).set_index('run')
out.to_csv('verify_all.csv')
print(out.T.to_string())
