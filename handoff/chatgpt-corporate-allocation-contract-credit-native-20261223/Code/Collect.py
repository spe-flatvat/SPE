import hashlib
from pathlib import Path
import sys
import pandas as pd
runs, prior, out = map(Path,sys.argv[1:])
comparison=dict(zip(
 "ASQ AF AN3 ABOTH ARSQ ARF ARN3 ARBOTH AR08 AR09 AKIND AREPEAT AOFF".split(),
 "WC_SQ WC_F WC_N3 WC_BOTH WC_ROW_SQ WC_ROW_F WC_ROW_N3 WC_ROW_BOTH WC_ROW_08 WC_ROW_09 WC_KIND WC_ROW_BOTH WC_OFF".split()))
baseline=pd.read_csv(prior,float_precision="round_trip")
paths=[]; execution=[]; focus=[]; checks=[]
def read(p,k):
 return pd.read_csv(p/(k+".csv"),float_precision="round_trip",low_memory=False).set_index("year")
for case,ref in comparison.items():
 p=runs/case
 if not (p/"Kernel_ON_Annual.csv").exists():
    execution.append(dict(case=case,years=0,last=None,reference=ref)); continue
 a=read(p,"Kernel_ON_Annual")
 c=read(p,"Credit_Annual")
 t=read(p,"Corporate_Funding_Plan")
 s=read(p,"Cash_Annual")
 b=read(p,"Balance_Sheets")
 j=read(p,"accounting_journal").query("sector == 'NFC'")
 time=read(p,"Intraperiod_Accepted")
 metrics="real_gdp gdp_nominal I_firm capital_close HH_disposable cash_delivery_household_consumption gg_pb gg_debt F_fin_repl F_fin_exp DEP_NFC".split()
 z=a[[k for k in metrics if k in a]].join(a[[k for k in a if k.startswith("A_")]])
 z=z.join(c[["demand_nfc","approved_nfc","executed_nfc","scheduled_nfc","principal_nfc","arrears_nfc_close","cap_liquidity"]])
 z=z.join(t[["opening","operating_floor","operating_cash","contract_commitments","investment_budget","unfunded_prior_uses","row_receipt_end"]])
 z=z.join(time[["contract_total_due_nfc","row_current_export_cash","row_old_export_cash_received_by_nfc"]]).join(s[["bop_ca_financed"]])
 scope=pd.read_csv(p/"Native_Government_Scopes.csv")
 z["fiscal_uncovered_need"]=scope.groupby("year").funding_uncovered.sum()
 ext=p/"External_Books.csv"
 if ext.exists():
    q=read(p,"External_Books")
    for k in ["bank_cap_iterate","bank_acquired","bank_recovered","bank_close"]:
       if k in q and q.index.is_unique: z[k]=q[k]
 z["case"]=case; z["reference"]=ref
 execution.append(dict(case=case,years=len(a),last=max(a.index),reference=ref))
 paths.append(z.reset_index())
 b=b[b.instrument.isin(["DEP","LOAN","BOND","FUND"])].groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
 tests={"bank_execution":(c.executed_nfc-c.approved_nfc).clip(lower=0),
        "bank_approval":(c.approved_nfc-c.demand_nfc).clip(lower=0),
        "deposit_roll":time.closing_nfc_deposit-time.opening_nfc_deposit-j.cash_net-j.repayment_net-j.financing_net,
        "principal_due":(time.principal_paid_nfc-time.contract_total_due_nfc).clip(lower=0),
        "balance_sheet":b.close_asset-b.close_liability,"BOP":s.bop_ca_financed}
 if "A_principal" in z:
   tests["contract_priority"]=z.A_principal-c.principal_nfc
   tests["own_cash_allocation"]=z.A_pre_investment_own_cash-z.A_principal-z.A_investment-z.A_leftover
 for name,x in tests.items():
    x=x.dropna()
    err=x.abs().max()
    checks.append(dict(case=case,check=name,max_abs=err,points=len(x),passed=bool(len(x) and err<=(0 if name=="BOP" else 1e-8))))
 trial=pd.read_csv(p/"Debt_Solver_2041.csv")
 if len(trial):
    focus.append(trial.loc[trial.committed.eq(True)].assign(case=case))
annual=pd.concat(paths,ignore_index=True)
annual.to_csv(out/"Annual.csv",index=False)
outcomes=pd.DataFrame(execution)
outcomes.to_csv(out/"Execution.csv",index=False)
pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
if focus: pd.concat(focus,ignore_index=True).to_csv(out/"Accepted_2041.csv",index=False)
prior_metrics=["real_gdp","gdp_nominal","I_firm","capital_close","principal_nfc","approved_nfc","executed_nfc"]
b=baseline[["case","year",*prior_metrics]].rename(columns={"case":"reference",**{k:k+"_fixed" for k in prior_metrics}})
delta=annual.merge(b,on=["reference","year"])
for k in prior_metrics: delta[k+"_delta"]=delta[k]-delta[k+"_fixed"]
delta[["case","reference","year",*[k+"_delta" for k in prior_metrics]]].to_csv(out/"Differences.csv",index=False)
print(outcomes.to_string(index=False)); print(pd.DataFrame(checks).groupby("case").passed.agg(["sum","count"]))
