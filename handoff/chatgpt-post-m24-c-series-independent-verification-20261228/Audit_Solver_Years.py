"""Summarize ordinary and wedge evaluations without modifying the solver."""
import ast
from pathlib import Path
import sys
import pandas as pd
runs,out=map(Path,sys.argv[1:])
completion=pd.read_csv(out/"Case_Ledger.csv")
rows=[]
for entry in completion[completion.status.isin(["COMPLETE","STOP"])].itertuples():
    root=runs/("X_"+entry.case)
    file=root/"Iterations.csv"
    if not file.is_file():
        file=next(root.rglob("Iterations.csv"),None)
    if file is None:
        continue
    data=pd.read_csv(file,low_memory=False)
    if "phase" not in data:
        data["phase"]=None
    for year,frame in data.groupby("year"):
        trials=frame[frame.phase.isna()]
        wedge=frame[frame.phase.notna()]
        if trials.empty:
            continue
        last=trials.iloc[-1]
        vector=ast.literal_eval(last.residual_vector)
        residual=max(map(abs,vector))
        tail=trials.tail(120)
        cash=tail.cash_fiscal_delta
        outside=cash.abs().gt(1e-8)
        rows.append(dict(case=entry.case,year=year,status=entry.status,
                         ordinary_evaluations=int(trials.iteration.max()),wedge_evaluations=len(wedge),
                         wedge_phases=";".join(f"{k}:{v}" for k,v in wedge.phase.value_counts().items()),
                         C13Y=int(trials.iteration.max())+len(wedge),legacy=int(frame.iteration.max()),
                         terminal_branch=last.branch,branch_changes=int(trials.branch.ne(trials.branch.shift()).sum()-1),
                         terminal_cash_fiscal=last.cash_fiscal_delta,terminal_price=last.price_identity_residual,
                         terminal_expenditure=last.expenditure_residual,terminal_vector_max=residual,
                         terminal_vector_largest_position=max(range(len(vector)),key=lambda j:abs(vector[j])),
                         cash_threshold_crossings_last_120=int(outside.ne(outside.shift()).sum()-1)))
pd.DataFrame(rows).to_csv(out/"Solver_Annual_Diagnostics.csv",index=False,float_format="%.12g")
