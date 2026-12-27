"""Independently reconcile current tax, premium and benefit events and stocks."""
import sys
from pathlib import Path
import pandas as pd

old, new, out = map(Path, sys.argv[1:])
cases = pd.read_csv(out/"Case_Ledger.csv",keep_default_na=False)
results=[]
for row in cases[cases.status.eq("READY")].itertuples():
    root=(new if row.basis=="M24at independent" else old)/("X_"+row.case)
    t=pd.read_csv(root/"Tax_Settlement_Annual.csv")
    s=pd.read_csv(root/"Public_SS_Bilateral.csv")
    for kind, j in t.groupby("kind"):
        for name, residual in {
            "current":j.accrued-j.current_cash-j.new_unpaid,
            "cash":j.current_cash+j.prior_recovery-j.total_cash,
            "stock":j.opening+j.new_unpaid-j.prior_recovery-j.extinguished-j.closing
        }.items():
            maximum=float(residual.abs().max())
            results.append(dict(case=row.case,check=kind+"_"+name,max_abs=maximum,
                                missing=int(residual.isna().sum()),limit=1e-8,
                                status="PASS" if maximum<=1e-8 and not residual.isna().any() else "FAIL"))
    for item,g in s.groupby("item"):
        gap=(g.unpaid_open+g.new_unpaid-g.old_repaid-g.unpaid_close).abs()
        maximum=float(gap.max())
        results.append(dict(case=row.case,check="scheme_bilateral_"+item,max_abs=maximum,
                            missing=int(gap.isna().sum()),limit=1e-8,
                            status="PASS" if maximum<=1e-8 and not gap.isna().any() else "FAIL"))
pd.DataFrame(results).to_csv(out/"Fiscal_Checks.csv",index=False,float_format="%.12g")
