"""Classify accepted fixed points without changing the selection of policy branches."""
from ast import literal_eval
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

from EquilibriumAudit import TOL_SEPARATION, TOL_MAP, regime
fixed,runs,prior,cases,out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)

def read(path):
    return pd.read_csv(path,float_precision="round_trip",low_memory=False)
def vector(text):
    return np.asarray(literal_eval(text),dtype=float)

legacy=read(fixed/"Annual.csv")
assert len(legacy)==2910 and legacy.series.nunique()==97
summaries=[]; traces=[]; probes=[]; vectors=[]; validations=[]; endpoints=[]; comparisons=[]; custody=[]
seed_out=[]
policy_fields=["real_gdp","gdp_nominal","I_firm","HH_disposable","cash_delivery_household_consumption",
               "nominal_tax","gg_pb","gg_debt","fiscal_uncovered_need","hh_disposable_real_2026",
               "hh_cash_consumption_real_2026","capital_close"]
cfg=read(cases)
assert not cfg.id.duplicated().any()

def test(case, label, values, tol=TOL_MAP):
    x=np.abs(np.asarray(values,dtype=float))
    validations.append(dict(case=case,check=label,count=x.size,maximum=x.max() if x.size else None,
                            tolerance=tol,passed=bool(x.size and np.isfinite(x).all() and x.max()<=tol)))

def reference(policy,tax):
    return prior/("DEBT_N3_BOTH" if tax=="BOTH" else "DEBT_"+policy)

def ref_active(folder):
    a=read(folder/"Kernel_ON_Annual.csv").set_index("year").loc[2041]
    c=read(folder/"Credit_Annual.csv").set_index("year").loc[2041]
    t=read(folder/"Debt_Solver_2041.csv").iloc[-1]
    return regime(t.principal_request,t.principal_payment_candidate,c.repayment_funds_nfc,
        t.credit_demand,t.credit_approval,t.cap_liquidity,t.firm_investment,t.real_gdp,a.capacity),vector(t.guess)

def validate_native(folder,case,a):
    c=read(folder/"Credit_Annual.csv").set_index("year").loc[2027:]
    r=read(folder/"Financial_Reproduction.csv")
    test(case,"deposits",r.deposit_roll_residual)
    test(case,"reserves",r.reserve_roll_residual)
    test(case,"equity",c.equity_open+c.retention_for_equity-c.provision-c.equity_close)
    test(case,"NFC arrears",c.opening_due_nfc+c.scheduled_nfc-c.principal_nfc-c.arrears_nfc_close)
    test(case,"NFC principal bounded by due and repayment funds",
         c.principal_nfc-np.minimum(c.opening_due_nfc+c.scheduled_nfc,c.repayment_funds_nfc))
    test(case,"NFC executed within approval",np.maximum(0.,c.executed_nfc-c.approved_nfc))
    test(case,"NFC approved within request",np.maximum(0.,c.approved_nfc-c.demand_nfc))
    test(case,"loan roll",c.loans_open_nfc+c.legacy_loan_net_nfc-c.principal_nfc+c.executed_nfc-c.loans_nfc_close)
    test(case,"period carry",c.loans_nfc_close.iloc[:-1].to_numpy()-c.loans_open_nfc.iloc[1:].to_numpy())
    book=read(folder/"Balance_Sheets.csv")
    for name in ("DEP","LOAN","BOND","FUND"):
        total=book[book.instrument.eq(name)].groupby("year")[["close_asset","close_liability"]].sum()
        test(case,"counterpart "+name,total.close_asset-total.close_liability)
    test(case,"BOJ",read(folder/"BOJ_Annual.csv")[["new_reserves","automatic_underwriting"]].values,0.)
    f=read(folder/"Native_Government_Scopes.csv").groupby("year")[["debt_open","debt_close","net_issuance","net_redemption","funding_uncovered"]].sum(min_count=3)
    test(case,"central+local+SS debt bridge",f.debt_close-f.debt_open-f.net_issuance+f.net_redemption)
    mv=read(folder/"Financial_Movements.csv").query("sector == 'NFC'").set_index("year").reindex(c.index)
    claims=read(folder/"Claim_Roll.csv").query("debtor == 'NFC' and holder == 'FIN'")
    expected=claims[claims.item.isin(["loan_principal","legacy_loan_principal"])].groupby("year").repaid.sum()
    test(case,"NFC actual principal once",mv.loan_repay-expected.reindex(c.index,fill_value=0.))
    it=read(folder/"Iterations.csv").groupby("year").tail(1)
    test(case,"all year map residuals",it.residual_vector.map(lambda v:np.abs(vector(v)).max()))
    test(case,"all year price residuals",it.price_identity_residual,1e-12)
    test(case,"all year expenditure residuals",it.expenditure_residual)
    return c,f

for spec in cfg.itertuples(index=False):
    case=spec.id
    folder=runs/case
    old=reference(spec.policy,spec.tax)
    a_path=folder/"Kernel_ON_Annual.csv"
    t_path=folder/"Debt_Solver_2041.csv"
    meta=dict(case=case,policy=spec.policy,tax=spec.tax,seed=spec.seed,damping=spec.damping,
              no_stepper=spec.no_stepper,projection=spec.projection,through=spec.through)
    if not t_path.exists():
        summaries.append(dict(meta,status="NO_TRIAL_OUTPUT"))
        continue
    t=read(t_path)
    t["case"]=case
    t["raw_outside"]=(t.raw_principal < -TOL_MAP)|(t.raw_principal > t.principal_request+TOL_MAP)
    t["evaluated_outside"]=(t.principal_guess < -TOL_MAP)|(t.principal_guess > t.principal_request+TOL_MAP)
    traces.append(t)
    last=t.iloc[-1]
    meta.update(n=len(t),raw_outside=int(t.raw_outside.sum()),evaluated_outside=int(t.evaluated_outside.sum()),
        stepper_updates=int(t.step_used.eq("STEPPER").sum()),raw_max=t.raw_principal.max(),raw_min=t.raw_principal.min())
    if (folder/"Equilibrium_Probe_2041.csv").exists():
        probes.append(read(folder/"Equilibrium_Probe_2041.csv").assign(case=case))
    if not last.committed or not a_path.exists():
        summaries.append(dict(meta,status="NONCONVERGED_OR_INCOMPLETE",max_residual=last.residual))
        continue
    assert t.committed.sum()==1
    annual=read(a_path).set_index("year")
    if len(annual)!=spec.through-2025:
        summaries.append(dict(meta,status="NONCONVERGED_OR_INCOMPLETE",max_residual=last.residual))
        continue
    base=read(old/"Kernel_ON_Annual.csv").set_index("year")
    pd.testing.assert_frame_equal(annual.loc[:2040],base.loc[:2040],check_exact=True,check_dtype=False)
    c,f=validate_native(folder,case,annual)
    x,tx=vector(last.guess),vector(last.target)
    test(case,"2041 nonprojected full map",tx-x)
    test(case,"2041 principal feasibility",[max(0.,-last.principal_guess,last.principal_guess-last.principal_request)])
    ref_label,ref_vector=ref_active(old)
    delta=float(np.abs(x-ref_vector).max())
    branch=("DISTINCT_BRANCH" if ref_label != last.active else
            "SAME_BRANCH_TOL_SEPARATED" if delta>TOL_SEPARATION else "SAME_BRANCH_APPROX")
    for i,(value,target,old_v) in enumerate(zip(x,tx,ref_vector)):
        vectors.append(dict(case=case,component=i,x=value,map_value=target,base=old_v,
                            residual=target-value,vs_base=value-old_v))
    summaries.append(dict(meta,status="CONVERGED",active=last.active,baseline_active=ref_label,
        classification=branch,max_vector_delta=delta,max_residual=float(np.abs(tx-x).max()),
        real_gdp=last.real_gdp,desired_real=last.desired_real,capacity=last.capacity,
        firm_investment=last.firm_investment,principal=last.principal_payment_candidate,
        due=last.principal_request,repayment_funds=last.repayment_funds,approval=last.credit_approval,
        liquidity=last.signed_liquidity,reserves_screen=last.reserves_screen,deposits_screen=last.deposits_screen,
        expenditure_residual=last.expenditure_residual,cash_residual=last.cash_residual,price_residual=last.price_residual))
    selection=["real_gdp","gdp_nominal","I_firm","HH_disposable","cash_delivery_household_consumption",
               "nominal_tax","gg_pb","gg_debt","capital_close","capacity","desired_real"]
    frame=annual[selection].copy()
    frame["fiscal_uncovered_need"]=f.funding_uncovered
    frame["hh_disposable_real_2026"]=annual.HH_disposable/annual.defl*(600/580)
    frame["hh_cash_consumption_real_2026"]=annual.cash_delivery_household_consumption/annual.defl*(600/580)
    frame["debt_inc_unpaid_close"]=c.arrears_nfc_close
    frame["debt_inc_principal_paid"]=c.principal_nfc
    frame["debt_credit_approval"]=c.approved_nfc
    frame["debt_credit_draw"]=c.executed_nfc
    frame["debt_bank_free_liquidity_signed"]=c.signed_liquidity_at_screen
    frame["case"]=case
    frame["classification"]=branch
    endpoints.append(frame.reset_index())
    if case=="BOTH_BASE" or case.endswith("_REPEAT"):
        ref=old if case=="BOTH_BASE" else runs/case.removesuffix("_REPEAT")
        extras={"Equilibrium_Probe_2041.csv","Debt_Solver_2041.csv"} if case=="BOTH_BASE" else set()
        files=({p.name for p in folder.glob("*.csv")}|{p.name for p in ref.glob("*.csv")})-extras
        for name in sorted(files):
            hs=[sha256((d/name).read_bytes()).hexdigest() if (d/name).is_file() else None for d in (folder,ref)]
            custody.append(dict(case=case,path=name,observed=hs[0],expected=hs[1],exact=hs[0] is not None and hs[0]==hs[1]))
    if case.endswith("_FULL"):
        core=annual[[k for k in legacy if k in annual]].copy()
        for col in frame:
            if col not in ("case","classification"):
                core[col]=frame[col]
        core["gdp_constraint"]=np.where(annual.desired_real.notna(),np.where(annual.desired_real>=annual.capacity,"CAPACITY","DEMAND"),None)
        core["demand_excess_real"]=(annual.desired_real-annual.capacity).clip(lower=0)
        core["capacity_slack_real"]=(annual.capacity-annual.desired_real).clip(lower=0)
        comp="CAP_ON1_"+("N3_BOTH" if spec.tax=="BOTH" else spec.policy)+"_ANCHOR"
        seed_out.append(core.reset_index().assign(series="EQ_"+case,comparator=comp,origin="EQUILIBRIUM_DIAGNOSTIC",
                         eq_condition=case,eq_active_2041=last.active,eq_residual_2041=last.residual))

summary=pd.DataFrame(summaries)
summary.to_csv(out/"Cases_2041.csv",index=False)
pd.concat(traces,ignore_index=True).to_csv(out/"Iterations_2041.csv",index=False)
pd.concat(probes,ignore_index=True).to_csv(out/"Local_Map_2041.csv",index=False)
pd.DataFrame(vectors).to_csv(out/"State_Vector_Comparison.csv",index=False)
pd.concat(endpoints,ignore_index=True).to_csv(out/"Native_Paths.csv",index=False)
checks=pd.DataFrame(validations)
checks.to_csv(out/"Checks.csv",index=False)
identities=pd.DataFrame(custody)
identities.to_csv(out/"Replay_Identity.csv",index=False)
assert checks.passed.all(),checks.loc[~checks.passed].to_string(index=False)
assert identities.exact.all(),identities.loc[~identities.exact].to_string(index=False)

annual=pd.concat([legacy,*seed_out],ignore_index=True)
for case,name in [
    ("BOTH_BASE","CAP_ON1_N3_BOTH_ANCHOR"),("BOTH_SEED08","DEBT_LOW_SEED_N3_BOTH"),
    ("BOTH_DAMP22","DEBT_LOW_DAMPING_N3_BOTH")]:
    row=summary[summary.case.eq(case)]
    if row.empty or not row.status.iloc[0]=="CONVERGED":
        continue
    idx=annual.series.eq(name)
    annual.loc[idx,"eq_condition"]=case
    annual.loc[idx,"eq_active_2041"]=row.active.iloc[0]
    annual.loc[idx,"eq_residual_2041"]=row.max_residual.iloc[0]

policy_labels=["CAP_ON1_SQ_ANCHOR","CAP_ON1_F_ANCHOR","CAP_ON1_N3_ANCHOR","CAP_ON1_N3_BOTH_ANCHOR",
               "DEBT_LOW_SEED_N3_BOTH","DEBT_LOW_DAMPING_N3_BOTH"]
lookup=annual.set_index(["series","year"])
baseline=lookup.loc["CAP_ON1_SQ_ANCHOR",policy_fields]
for name in policy_labels+[x.series.iloc[0] for x in seed_out]:
    a=lookup.loc[name,policy_fields]
    comparison=a.join((a-baseline).add_prefix("sq_delta_")).reset_index().assign(series=name,comparator="CAP_ON1_SQ_ANCHOR",
                           comparison_status="CONDITIONAL_ON_SOLVER_BRANCH")
    comparisons.append(comparison)
pd.concat(comparisons).to_csv(out/"Policy_Comparison.csv",index=False)

html=(fixed/"Comparison_Standalone.html").read_text()
match=re.search(r"const data=(.*?)\.map\(row=>Object\.fromEntries\((\[.*?\])\.map",html)
existing_values,old_fields=map(json.loads,match.groups())
for j,key in enumerate(old_fields):
    if key not in annual:
        annual[key]=[row[j] for row in existing_values]+[None]*(len(annual)-len(legacy))
new_fields={"eq_condition":"2041年の求解条件","eq_active_2041":"2041年の有効制約","eq_residual_2041":"2041年の最大写像残差"}
fields=list(dict.fromkeys(old_fields+list(new_fields)))
annual.to_csv(out/"Annual.csv",index=False)
back=read(out/"Annual.csv")
pd.testing.assert_frame_equal(back.iloc[:len(legacy)][legacy.columns],legacy,check_exact=True,check_dtype=False)
values=[[None if pd.isna(v) else v for v in row] for row in back[fields].itertuples(index=False,name=None)]
payload=json.dumps(values,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=fields),back[fields],check_exact=True,check_dtype=False)
html,n=re.subn(r"const data=.*?;\n",lambda _:f"const data={payload}.map(row=>Object.fromEntries({json.dumps(fields)}.map((key,i)=>[key,row[i]])));\n",html,count=1)
assert n==1
rows=[]
for row in summary.itertuples(index=False):
    values=[row.case,row.status,getattr(row,"active",""),getattr(row,"classification",""),
            f"{row.real_gdp:.6f}" if pd.notna(getattr(row,"real_gdp",None)) else "—",
            f"{row.max_residual:.3e}" if pd.notna(getattr(row,"max_residual",None)) else "—"]
    rows.append("<tr>"+"".join(f"<td>{escape(str(v))}</td>" for v in values)+"</tr>")
box="<section><details><summary>2041年の求解試験と残差</summary><div class='scroll'><table><tr><th>条件</th><th>状態</th><th>有効制約</th><th>分類</th><th>実質GDP</th><th>最大写像残差</th></tr>"+"".join(rows)+"</table></div></details></section>"
html=re.sub(r"<header>.*?</header>",lambda _:f"<header><h1>SPE 年次内生求解と枝条件付き政策比較</h1><p>{back.series.nunique()}系列・{len(back):,}年次。2041年の求解条件付き比較。射影は診断のみ。実質家計はGDP価格代理。金額は兆円。</p></header>"+box,html,count=1,flags=re.S)
html=html.replace("const names={","const names="+json.dumps(new_fields,ensure_ascii=False)[:-1]+",")
(out/"Comparison_Standalone.html").write_text(html)
print(f"{len(summary)} cases {back.series.nunique()} series {len(back)} years {len(checks)} checks {len(identities)} byte identities")
