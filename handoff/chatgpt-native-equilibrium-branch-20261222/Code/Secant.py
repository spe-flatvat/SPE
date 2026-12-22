"""Secants of the true annual residual on fixed-opening-state trial endpoints."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

out=Path(sys.argv[1])
v=pd.read_csv(out/"State_Vector_Comparison.csv",float_precision="round_trip")
s=pd.read_csv(out/"Cases_2041.csv").set_index("case")
base=v[v.case.eq("BOTH_BASE")].set_index("component")
rows=[]
for name in ["BOTH_DAMP22","BOTH_SEED08","BOTH_SEED09","BOTH_SEED11","BOTH_SEED12",
             "BOTH_DAMP50","BOTH_NO_STEP","BOTH_PROJECT","BOTH_PROJECT08"]:
    a=v[v.case.eq(name)].set_index("component")
    if a.empty:
        continue
    move=(a.x-base.x).abs().max()
    d_residual=(a.residual-base.residual).abs().max()
    rows.append(dict(case=name,label=s.at[name,"active"],same_label=s.at[name,"active"]==s.at["BOTH_BASE","active"],
        state_move_inf=move,true_residual_change_inf=d_residual,gain=d_residual/move if move else np.nan))
pd.DataFrame(rows).to_csv(out/"Secant_True_Residual.csv",index=False)
