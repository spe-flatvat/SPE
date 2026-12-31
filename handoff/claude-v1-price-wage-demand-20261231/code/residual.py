"""Output identity on the volume basis, for every run under the given folders."""
import sys,glob,numpy as np,pandas as pd
from pathlib import Path
rows=[]
for root in sys.argv[1:]:
    for d in sorted(glob.glob(root+'/X_*')):
        f=Path(d)/'Kernel_ON_Annual.csv'
        if not f.exists(): continue
        k=pd.read_csv(f).set_index('year').loc[2027:]
        d_=k.defl; m=k.capital_import_share
        u=(1-m)*k.STRUCT_gov_unexecuted/d_ if 'STRUCT_gov_unexecuted' in k else 0*d_
        old=k.real_volume-np.minimum(k.capacity,k.desired_real-u)
        new=k.real_volume-np.minimum(k.capacity,k.desired_volume-u)
        wedge=k.desired_volume-k.desired_real-((1-m)*k.STRUCT_gov_unexecuted/d_ if 'STRUCT_gov_unexecuted' in k else 0)
        rows.append(dict(root=Path(root).parent.name+'/'+Path(root).name,run=Path(d).name,years=len(k),below=int((k.real_volume<k.capacity-1e-6).sum()),
            old_formula_max=old.abs().max(),volume_formula_max=new.abs().max(),price_wedge_in_desired_real_max=((k.desired_real-(k.desired_volume-u))).abs().max()))
t=pd.DataFrame(rows)
print(t[(t.old_formula_max>1e-6)|(t.volume_formula_max>1e-6)].to_string(index=False))
print('runs',len(t),'volume_formula_max_all',t.volume_formula_max.max(),'years_below_total',t.below.sum())
t.to_csv('out/Output_Identity.csv',index=False,float_format='%.6g')
