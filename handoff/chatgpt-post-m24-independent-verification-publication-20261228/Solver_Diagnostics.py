"""Summarize annual and terminal solver gates from fixed and local attempt traces."""
from pathlib import Path
import ast, sys
import pandas as pd
import numpy as np

fixed, runs, out=map(Path,sys.argv[1:])
fields={"cash_fiscal_delta":1e-8,"price_identity_residual":1e-12,
        "gdp_residual":1e-8,"consumption_residual":1e-8,"income_residual":1e-8,
        "expenditure_residual":1e-8,"household_cash_residual":1e-8,"firm_cash_residual":1e-8}
tags=("B1_G0_PZ_P_N3","B3_G0_PZ_P_N3","B4_G0_PZ_P_N3","B3_GM_NA_P_SQ",
      "DIAG_OFF_G0_PZ_P_N3","DIAG_SEED_G0_PZ_P_N3")
rows=[]
for tag in tags:
    p=runs/("X_"+tag)
    for kind,paths in (("fixed_failed_attempt",sorted((fixed/"Raw_failed_attempts").glob(tag+".*/Iterations.csv"))),
                       ("independent",list(p.glob("Iterations.csv")) or list(p.rglob("Iterations.csv"))[:1])):
        for file in paths:
            x=pd.read_csv(file)
            plain=~x.phase.notna() if "phase" in x else pd.Series(True,index=x.index)
            for year in ([2047, int(x.year.max())] if 2047!=x.year.max() else [2047]):
                trial=x[x.year.eq(year)&plain]
                if trial.empty:
                    continue
                tail=trial.tail(120)
                last=tail.iloc[-1]
                residual_vector=ast.literal_eval(last.residual_vector)
                for field,limit in fields.items():
                    if field not in tail:
                        continue
                    s=tail[field].replace([np.inf,-np.inf],np.nan).dropna()
                    signs=np.sign(s[s!=0])
                    outside=s.abs()>limit
                    rows.append(dict(case=tag,kind=kind,attempt=file.parent.name,year=year,
                                     last_iteration=int(last.iteration),field=field,limit=limit,
                                     max_final_vector=max(map(abs,residual_vector)),
                                     last_value=last[field],tail_rows=len(s),outside=int(outside.sum()),
                                     threshold_crossings=int(outside.ne(outside.shift()).sum()-1),
                                     sign_flips=int(signs.ne(signs.shift()).sum()-1) if len(signs) else 0,
                                     tail_min=s.min(),tail_max=s.max()))
pd.DataFrame(rows).to_csv(out/"Solver_Gates.csv",index=False,float_format="%.12g")
