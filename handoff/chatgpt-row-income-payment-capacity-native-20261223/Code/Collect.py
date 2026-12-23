"""Collect committed native paths, counterpart evidence and comparisons."""
import hashlib
from pathlib import Path
import sys

import pandas as pd

run, fixed, out = map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
reference = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip")
cases = "RSQ RF RN3 RBOTH RRSQ RRF RRN3 RRBOTH RR08 RR09 RKIND RREPEAT RAUDIT ROFF".split()
targets = "ASQ AF AN3 ABOTH ARSQ ARF ARN3 ARBOTH AR08 AR09 AKIND ARBOTH ARBOTH ARBOTH".split()
audit_pairs={k:"AUD_"+k for k in cases[:7]}
audit_pairs["RRBOTH"]="RAUDIT"
central = ["real_gdp","gdp_nominal","I_firm","capital_close","HH_disposable","gg_pb","gg_debt","DEP_NFC",
           "CFP_operating_cash","CFP_investment_budget","CFP_unfunded_prior_uses","A_principal"]
trace, yearly, checks, execution, journal, last_steps, export_books, bond_books, unaccepted = ([] for _ in range(9))


def read(root, name):
    return pd.read_csv(root/(name+".csv"),float_precision="round_trip",low_memory=False)


def check(series, name, cmp=1e-8):
    s=series.dropna().abs()
    checks.append(dict(case=case,check=name,count=len(s),maximum=s.max(),passed=len(s)>0 and s.max()<=cmp))


for case,target in zip(cases,targets):
    p=run/case
    if not (p/"Kernel_ON_Annual.csv").is_file():
        execution.append(dict(case=case,comparator=target,count=0,first=None,last=None,status="NO_COMMITTED_OUTPUT"))
        continue
    g=read(p,"Kernel_ON_Annual")
    years=g.year.tolist()
    assert years==list(range(2026,2026+len(years)))
    execution.append(dict(case=case,comparator=target,count=len(g),first=min(years),last=max(years),
                          status="COMPLETE" if max(years)==2055 else "COMMITTED_PREFIX"))
    z=g[["year",*[k for k in central if k in g]]].set_index("year")
    ext=read(p,"External_Finance_Annual").set_index("year")
    z=z.join(ext[["current_export_cash","export_old_recovery","closing_export_claim","opening_export_claim"]])
    t=read(p,"Intraperiod_Accepted").set_index("year")
    z=z.join(t[["row_opening_model_deposit","row_closing_model_deposit","row_current_export_cash",
                "row_old_export_cash_received_by_nfc","row_current_export_invoice"]])
    c=read(p,"Credit_Annual").set_index("year")
    z=z.join(c[["demand_nfc","approved_nfc","executed_nfc","arrears_nfc_close","principal_nfc"]])
    check((c.executed_nfc-c.approved_nfc).clip(lower=0),"credit_execution")
    check((c.approved_nfc-c.demand_nfc).clip(lower=0),"credit_approval")
    cash=read(p,"Cash_Annual").set_index("year")
    check(cash.bop_ca_financed,"bop_auto_funding",0)
    check(ext.opening_export_claim.clip(upper=0),"negative_export_claim")
    claims=read(p,"External_Finance_Journal")
    check(claims.residual,"export_claim_roll")
    export_books.append(claims.assign(case=case))
    i=read(p,"Iterations")
    unaccepted.append(i.loc[~i.year.isin(years)].groupby("year",as_index=False).tail(1).assign(case=case))
    last_steps.append(i.loc[i.year.isin(years)].groupby("year",as_index=False).tail(1).assign(case=case))
    if (p/"ROW_Funding.csv").exists():
        fund=read(p,"ROW_Funding").set_index("year")
        z=z.join(fund[["issue","nfc_cash_credit","coupon_paid","principal_paid","principal_overdue","coupon_overdue","row_bond_face"]].add_prefix("bond_"))
        check(fund.issue-fund.nfc_cash_credit-fund.in_kind,"issue_cash_and_inkind")
        check((fund.issue-fund.agreement).clip(lower=0),"independent_match")
        if case=="RKIND":
            check(fund.nfc_cash_credit,"in_kind_cash_zero",0)
        bonds=read(p,"ROW_Bonds")
        if len(bonds):
            bond_books.append(bonds.assign(case=case))
            check(bonds.opening+bonds.issue-bonds.principal_paid-bonds.closing,"bond_face_roll")
            check(bonds.coupon_arrears_open+bonds.coupon_accrued-bonds.coupon_paid-bonds.coupon_arrears_close,
                  "coupon_roll")
    if (p/"ROW_Capacity.csv").exists():
        a=read(p,"ROW_Capacity")
        tx=read(p,"ROW_Capacity_Transactions")
        assert set(tx.year)<=set(years) and tx.id.is_unique
        check(a.cash_reconciliation_residual,"counterpart_cash_reconciliation")
        check(a.close_actual.clip(upper=0),"negative_row_deposit")
        if a["mode"].eq("ON").all():
            check((a.clearing_payment-a.eligible_cash-a.eligible_opening).clip(lower=0),"row_identified_capacity")
            check((a.restriction_close-a.close_actual).clip(lower=0),"restricted_deposit")
            follow=a.set_index("year").restriction_open-a.set_index("year").restriction_close.shift()
            if len(a)>1: check(follow,"restriction_carry")
        trace.append(tx.assign(case=case))
        z=z.join(a.set_index("year"))
        j=read(p,"accounting_journal").query('sector=="ROW"').copy()
        journal.append(j.assign(case=case))
    yearly.append(z.reset_index().assign(case=case,comparator=target))

d=pd.concat(yearly,ignore_index=True)
d.to_csv(out/"Annual.csv",index=False)
pd.DataFrame(execution).to_csv(out/"Execution.csv",index=False)
pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
pd.concat(last_steps).to_csv(out/"Final_Iterations.csv",index=False)
pd.concat(unaccepted).to_csv(out/"Unaccepted_Iterations.csv",index=False)
pd.concat(export_books).to_csv(out/"Export_Claim_Roll.csv",index=False)
if bond_books:
    pd.concat(bond_books).to_csv(out/"ROW_Bond_Roll.csv",index=False)
fixed_metrics={k for k in reference.columns.intersection(d.columns) if k not in {"year","case","comparator"}}
fixed_metrics=sorted(k for k in fixed_metrics if pd.api.types.is_numeric_dtype(reference[k]))
cmp=reference[["year","case",*fixed_metrics]].rename(columns={"case":"comparator",**{k:k+"_fixed" for k in fixed_metrics}})
x=d.merge(cmp,on=["year","comparator"])
for k in fixed_metrics:
    x[k+"_delta"]=x[k]-x[k+"_fixed"]
x[["case","comparator","year",*[k+"_delta" for k in fixed_metrics]]].to_csv(out/"Differences.csv",index=False)

if trace:
    ledger=pd.concat(trace,ignore_index=True)
    transactions=out/"Transactions"
    transactions.mkdir(exist_ok=True)
    for key, group in ledger.groupby("case"):
        group.to_csv(transactions/(key+".csv"),index=False)
    pd.concat(journal,ignore_index=True).to_csv(out/"ROW_Accounting_Journal.csv",index=False)
    receipts=ledger[(ledger.payee=="ROW") & (ledger.year.between(2039,2043)) & (ledger.stage=="CURRENT_CLEARING")]
    receipts.groupby(["case","year","payer","item","source"],as_index=False)[["accrued","cash"]].sum().to_csv(out/"Receipt_Sources_2039_43.csv",index=False)

def digests(p):
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.glob("*.csv")}
old=read(fixed,"Byte_Identity").query('comparison=="ON_REPEAT"').set_index("path").reference_sha256.to_dict()
pairs=[("OFF_FIXED",old,digests(run/"ROFF")),
       ("AUDIT_OFF",digests(run/"ROFF"),{k:v for k,v in digests(run/"RAUDIT").items() if not k.startswith("ROW_Capacity")}),
       ("ON_REPEAT",digests(run/"RRBOTH"),digests(run/"RREPEAT"))]
rows=[]
for label,a,b in pairs:
    if not b: continue
    for name in sorted(a.keys()|b.keys()):
        rows.append(dict(comparison=label,file=name,expected=a.get(name),observed=b.get(name),equal=a.get(name)==b.get(name)))
pd.DataFrame(rows).to_csv(out/"Byte_Identity.csv",index=False)
print(pd.DataFrame(execution).to_string(index=False))
print(pd.DataFrame(checks).groupby("check")["passed"].agg(["sum","count"]).to_string())

source_delta=[]
paired=[]
for current,prior in audit_pairs.items():
    pa,pb=run/current,run/prior
    if not (pa/"ROW_Capacity_Transactions.csv").exists() or not (pb/"ROW_Capacity_Transactions.csv").exists():
        continue
    a=read(pa,"ROW_Capacity_Transactions")
    b=read(pb,"ROW_Capacity_Transactions")
    years=sorted(set(a.year)&set(b.year))
    for side, m in (("on",a),("fixed",b)):
        m=m.loc[m.payee.eq("ROW") & m.year.isin(years)]
        m=m.groupby(["year","stage","payer","item","source"]).cash.sum()
        if side=="on":
            on=m.rename("on")
        else:
            earlier=m.rename("fixed")
    c=pd.concat([on,earlier],axis=1).fillna(0.).reset_index()
    c["delta"]=c["on"]-c["fixed"]
    source_delta.append(c.assign(case=current,audit_case=prior))
    original=reference.loc[reference.case.eq(targets[cases.index(current)])]
    bmodel=read(pb,"Kernel_ON_Annual")
    fields=("real_gdp","gdp_nominal","capital_close","I_firm","gg_pb","gg_debt")
    cols=["year",*fields]
    sameness=original[cols].merge(bmodel[cols],on="year",suffixes=("_fixed","_audit"),validate="one_to_one")
    differences=[abs(sameness[k+"_fixed"]-sameness[k+"_audit"]).max() for k in fields]
    paired.append(dict(case=current,audit_case=prior,paired_years=len(years),audit_fixed_years=len(sameness),
                       max_fixed_native_difference=max(differences)))
    b.to_csv(out/"Transactions"/(prior+".csv"),index=False)
if source_delta:
    pd.concat(source_delta,ignore_index=True).to_csv(out/"Receipt_Source_Differences.csv",index=False)
    pd.DataFrame(paired).to_csv(out/"Audit_Coverage.csv",index=False)
