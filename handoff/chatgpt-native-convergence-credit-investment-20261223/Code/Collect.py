"""Export accepted/rejected native evaluations without changing the solver."""
import csv
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

runs, fixed, out = map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
focus, opening, candidates, jac, jentries, finance_summary, intervals, execution, probes = (
    [] for _ in range(9))
for p in sorted(runs.glob("*/Convergence_*.jsonl")):
    case,year=p.parent.name,int(p.stem[-4:])
    records=[json.loads(line) for line in p.read_text().splitlines()]
    first=records[0]
    labels=first["labels"]
    rows=[r for r in records if r["kind"]=="iteration"]
    final=next((r for r in records if r["kind"]=="classification"),{})
    book=p.parent/"Balance_Sheets.csv"
    if book.exists():
        sectors=pd.read_csv(book,usecols=["sector"]).sector.drop_duplicates().tolist()
    else:
        sectors=["HH","NFC","GOV","SS","FIN","ROW","UNID","NPISH","CLR"]
    fkeys=[f"{sector}.{k}" for sector in ("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")
           for k in ("pb","tax","debt_close","primary_expenditure")]
    fkeys += [f"{k}_{sector}" for k in ("DEP","AP") for sector in sectors]
    fkeys += ["F_room","HH_room","LOAN_L_NFC","LOAN_L_HH"]
    fkeys += [f"AR_{sector}" for sector in sectors]
    fkeys += ["DEP_SS_PEN","DEP_SS_MED","DEP_SS_LTC","DEP_SS_OTH",
              "new_unpaid","repaid","payables_close","bop_ca_financed","ext_claims_close","memo_closure_residual"]
    assert all(len(q["residual"])==len(labels) and len(q["finance"])==len(fkeys) for q in rows)
    context={k:first[k] for k in ("nominal_prior","capital","nfc_deposit","nfc_loan")}
    context["opening_application"]=json.dumps(first["prior_application"])
    opening.append(dict(case=case,year=year,**context))
    (out/f"{case}_{year}_Opening.json").write_text(json.dumps(first,indent=2)+"\n")
    last=rows[-1]
    rv=np.asarray(last["residual"])
    focus.append(dict(case=case,year=year,accepted=final.get("accepted"),
        label=final.get("label"),iteration=last["iteration"],residual=max(abs(rv)),
        max_name=labels[int(np.argmax(abs(rv)))],
        financial_delta=None if last["previous_finance"] is None else max(
            abs(a-b) for a,b in zip(last["finance"],last["previous_finance"])),**last["active"]))
    for k in range(0,len(rows),400):
        group=rows[k:k+400]
        if case != "SQ_DIAG" and len(rows)>400:
            group=[q for q in group if q["iteration"] <= 5 or q["iteration"]%100==0
                   or q["iteration"]>rows[-1]["iteration"]-40]
        if not group: continue
        result=[]
        for q in group:
            u=dict(iteration=q["iteration"],step=q["step"], **q["active"],
                   nominal_tax=q["fiscal"]["tax"],pb=q["fiscal"]["pb"])
            u.update({f"x.{name}":x for name,x in zip(labels,q["point"])})
            u.update({f"r.{name}":x for name,x in zip(labels,q["residual"])})
            u.update({f"finance.{name}":x for name,x in zip(fkeys,q["finance"])})
            u["previous_finance_present"] = q["previous_finance"] is not None
            if q["previous_finance"] is not None:
                u.update({f"delta.{name}":a-b for name,a,b in zip(fkeys,q["finance"],q["previous_finance"])})
                if q is group[0]:
                    u["exact_previous_at_partition_start"] = json.dumps(q["previous_finance"],separators=(",",":"))
            result.append(u)
        pd.DataFrame(result).to_csv(out/f"{case}_{year}_Iterations_{k//400+1:02}.csv",index=False)
    prev=last["previous_finance"]
    if prev is not None:
        for name,a,b in zip(fkeys,last["finance"],prev):
            finance_summary.append(dict(case=case,year=year,component=name,last=a,previous=b,delta=a-b))
    for q in records:
        if q["kind"] in ("candidate","same_open","jacobian_unavailable"):
            candidates.append(dict(case=case,year=year,**q))
        if q["kind"]=="pair_shadow":
            intervals.append(dict(case=case,year=year,**q))
        if q["kind"]=="jacobian":
            left,right=np.array(q["left"]),np.array(q["right"])
            average=(left+right)/2
            u,s,vt=np.linalg.svd(average)
            rank=q["rank"]
            incompat=float(np.linalg.norm(u[:,rank:].T@np.asarray(q["center"])))
            meta=dict(case=case,year=year,phase=q["phase"],h=q["h"],rank=rank,
                      side_ranks=[q["one_sided"][k]["rank"] for k in ("left","right")],
                      smallest=s[-1],largest=s[0],left_null_residual_norm=incompat,
                      max_one_sided_gap=q["kink"])
            ki,kj=np.unravel_index(np.argmax(np.abs(left-right)),left.shape)
            jac.append(dict(**meta, null=dict(zip(labels,q["null"])), singular=q["singular"],
                            left_null=dict(zip(labels,u[:,-1])), max_kink_equation=labels[ki],
                            max_kink_variable=labels[kj], backward_at_kink=left[ki,kj],
                            forward_at_kink=right[ki,kj]))
            if case in ("SQ_DIAG","SQ_SAME_OPEN") and year == 2042:
                for j,n in enumerate(labels):
                    for i,m in enumerate(labels):
                        jentries.append(dict(case=case,year=year,phase=q["phase"],h=q["h"],
                                             component=m,variable=n,backward=left[i,j],
                                             forward=right[i,j],central=average[i,j]))
            for side in q["sides"]:
                for direction in ("left","right"):
                    probes.append(dict(case=case,year=year,phase=q["phase"],h=q["h"],
                                       variable=labels[side["column"]],direction=direction,**side[direction]))
for name,table in (("Accepted_And_Stalled",focus),("Opening_Comparison",opening),
                   ("Candidates",candidates),("Jacobian_Summary",jac),("Jacobian",jentries),
                   ("Terminal_Finance_Delta",finance_summary),("Allocation_Shadow",intervals),("Probe_Active",probes)):
    if table: pd.DataFrame(table).to_csv(out/(name+".csv"),index=False)
for p in sorted(runs.iterdir()):
    a=p/"Kernel_ON_Annual.csv"
    if a.is_file():
        d=pd.read_csv(a,float_precision="round_trip",low_memory=False)
        end=int(d.year.max())
        status="COMPLETE_30" if end==2055 else ("UNRESOLVED" if p.name in ("SQ_DIAG","SQ_FACE","SQ_EXPECT") else "DIAGNOSTIC_PREFIX")
        execution.append(dict(case=p.name,years=len(d),first=int(d.year.min()),last=end,status=status))
        cols=[k for k in ("year","real_gdp","gdp_nominal","I_firm","capital_close","F_IF","D_nfc_operating_cash_raw",
                          "D_nfc_investment_budget","CFP_opening_application","gg_pb","gg_debt","HH_disposable") if k in d]
        d[cols].to_csv(out/f"{p.name}_Annual.csv",index=False)
pd.DataFrame(execution).to_csv(out/"Execution.csv",index=False)
base=pd.read_csv(fixed/"Annual.csv",float_precision="round_trip",low_memory=False)
keep=base.case.isin(["WC_F","WC_N3","WC_BOTH","WC_ROW_SQ","WC_ROW_F","WC_ROW_N3","WC_ROW_BOTH"])
base[keep].assign(provenance="FIXED_WORK_REUSED").to_csv(out/"Four_Policy_Fixed_Paths.csv",index=False)
print("native traces",len(focus),"Jacobian points",len(jac),"execution cases",len(execution))
