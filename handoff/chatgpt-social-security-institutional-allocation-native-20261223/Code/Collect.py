"""Export committed institution balances and verify against native counterpart ledgers."""
import hashlib
from pathlib import Path
import sys

import pandas as pd

from ssalloc import ImportRegistry

runs, prior_runs, fixed, out = map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
cases = "SSQ SF SN3 SBOTH SRSQ SRF SRN3 SRBOTH SR08 SR09 SKIND SREPEAT SOFF SOFFSQ PSQ PKIND".split()
ref = {case:"R"+case[1:] for case in cases}
ref.update(SOFF="RRBOTH",SOFFSQ="RSQ",PSQ="RRSQ",PKIND="RKIND",SREPEAT="RRBOTH")
base = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip")
checks, annual, execution, schemes, bilateral, transactions, memos, probes, diagnostics, deltas = ([] for _ in range(10))
metrics = ["real_gdp","gdp_nominal","I_firm","capital_close","HH_disposable","gg_pb","gg_debt","gdp_expenditure_side","cash_delivery_gdp_expenditure","G_unid_outlay","G_cash","G_np","G_total_expenditure","DEP_SS","DEP_NFC","CFP_operating_cash","A_principal"]
known = {"SS_PEN","SS_MED","SS_LTC","SS_OTH"}


def read(p,n):
    return pd.read_csv(p/(n+".csv"),float_precision="round_trip",low_memory=False)


def check(case,name,values,limit=1e-8):
    x=values.dropna().abs()
    maximum=x.max()
    checks.append(dict(case=case,check=name,records=len(x),maximum=maximum,
                       passed=bool(len(x) and maximum<=limit)))


for case in cases:
    p=runs/case
    if not (p/"Kernel_ON_Annual.csv").exists():
        execution.append(dict(case=case,comparator=ref[case],count=0,last=None,status="NO_COMMITTED_OUTPUT"))
        continue
    a=read(p,"Kernel_ON_Annual")
    assert list(a.year)==list(range(2026,2026+len(a)))
    status="COMPLETE" if a.year.max()==2055 else "COMMITTED_PREFIX"
    execution.append(dict(case=case,comparator=ref[case],count=len(a),last=a.year.max(),status=status))
    m=a[["year",*[k for k in metrics if k in a]]].copy()
    c=read(p,"Credit_Annual")
    m=m.merge(c[["year","principal_nfc","approved_nfc","executed_nfc","demand_nfc"]],on="year",how="left")
    ss=read(p,"Public_SS_Annual")
    legs=read(p,"Public_SS_Bilateral")
    ss=ss[ss.scheme.isin({"PEN","MED","LTC","OTH"})].copy().fillna(0.)
    assert not ss.duplicated(["year","scheme"]).any()
    schemes.append(ss.assign(case=case))
    bilateral.append(legs.assign(case=case))
    check(case,"scheme_cash_bridge",ss.cash_residual)
    check(case,"negative_scheme_deposit",ss.deposit_close.clip(upper=0))
    check(case,"finite_funds",(ss.cash_paid-ss.finite_payment_upper).clip(lower=0))
    check(case,"scheme_unpaid_roll",legs.residual)
    check(case,"scheme_unpaid_annual",ss.unpaid_open+ss.new_unpaid-ss.old_repaid-ss.unpaid_close)
    check(case,"unfunded_reserve_draw",ss.reserve_draw,0)
    check(case,"scheme_deposit_carry",ss.sort_values("year").groupby("scheme").deposit_close.shift()-ss.sort_values("year").deposit_open)
    check(case,"accepted_gdp_expenditure",a.gdp_nominal-a.cash_delivery_gdp_expenditure)
    fiscal=read(p,"Native_Government_Scopes")
    check(case,"fiscal_primary_balance",fiscal.primary_revenue-fiscal.primary_expenditure-fiscal.pb)
    check(case,"identified_cash_G",a.G_cash-a.G_np-a.ss_inkind_market)
    check(case,"bop_auto_funding",read(p,"Cash_Annual").bop_ca_financed,0)
    b=read(p,"Balance_Sheets")
    scheme_deposit=ss.groupby("year").deposit_close.sum()
    ss_dep=b.loc[b.sector.eq("SS")&b.instrument.eq("DEP")].set_index("year").close_asset
    check(case,"scheme_to_aggregate_deposit",scheme_deposit-ss_dep)
    b=b[b.instrument.isin(["DEP","LOAN","BOND","FUND"])].groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
    check(case,"balance_sheet_assets_liabilities",b.close_asset-b.close_liability)
    trade=read(p,"ledger")
    trade=trade[trade.payer.isin(known)|trade.payee.isin(known)].copy()
    assert not (trade.payer.isin(known)&trade.payee.isin(known)).any()
    trade["id"]=[f"{case}-{year}-{i}" for i,year in enumerate(trade.year)]
    imported=trade[trade.payee.eq("ROW") & trade.payer.isin(known) & trade.item.str.contains("import_content")]
    registry=ImportRegistry()
    for r in imported.itertuples():
        registry.add(r.id,r.paid)
    check(case,"import_registry",pd.Series([registry.total()-imported.paid.sum()]))
    check(case,"government_transfer_counterparty",
          trade[trade.item.eq("gov_to_ss_transfer") & trade.payee.isin(known)].groupby("year").paid.sum()
          - ss.groupby("year").government_transfers_paid.sum())
    check(case,"inkind_not_household_cash",
          pd.Series([trade.loc[trade.payer.isin(known)&trade.payee.eq("HH")&trade.item.str.startswith("ss_inkind"),"paid"].sum()]),0)
    check(case,"imports_above_accrual",(imported.paid-imported.accrued).clip(lower=0))
    transactions.append(trade.assign(case=case))
    check(case,"cash_journal_scheme_current",
          (trade.groupby(["year","payee"]).paid.sum().rename("received").reset_index().rename(columns={"payee":"sector"})
           .merge(trade.groupby(["year","payer"]).paid.sum().rename("paid").reset_index().rename(columns={"payer":"sector"}),
                  on=["year","sector"],how="outer").fillna(0)
           .merge(read(p,"accounting_journal").loc[lambda df: df.sector.isin(known)],on=["year","sector"]).eval("received-paid-cash_net")))
    check(case,"nonmarket_imports_covered",pd.Series([0. if imported.item.str.startswith("ss_inkind_").all() else 1.]),0)
    m=m.merge(ss.groupby("year",as_index=False)[["deposit_close","unpaid_close","cash_received","cash_paid"]].sum(),on="year",how="left")
    if (p/"SS_Unallocated.csv").exists():
        g=read(p,"SS_Unallocated")
        check(case,"aggregate_ss_accrual_preserved",
              g.set_index("year").original_outlay-a.set_index("year").ss_inkind_nonmarket)
        check(case,"unallocated_accrual",g.original_outlay-g.identified-g.unallocated)
        check(case,"memo_cash_debt_demand",g.cash+g.institution_debt+g.added_gdp_demand,0)
        m=m.merge(g[["year","unallocated","identified","original_outlay"]],on="year",how="left")
        memos.append(g.assign(case=case))
        probes.append(read(p,"SS_Trial_2040_2054").assign(case=case))
    if (p/"Iterations.csv").exists():
        q=read(p,"Iterations")
        diagnostics.append(q[~q.year.isin(a.year)].groupby("year",as_index=False).tail(1).assign(case=case))
    annual.append(m.assign(case=case,comparator=ref[case]))
    comparison=m.merge(base.loc[base.case.eq(ref[case])],on="year",suffixes=("_new","_fixed"),validate="one_to_one")
    keys=[k for k in m.columns if k+"_fixed" in comparison and k+"_new" in comparison]
    if keys:
        diffs=pd.DataFrame({k:comparison[k+"_new"]-comparison[k+"_fixed"] for k in keys})
        deltas.append(diffs.assign(year=comparison.year,case=case,fixed=ref[case]))

for n,v in (("Annual",annual),("Institution_Annual",schemes),("Institution_Payables",bilateral),
            ("Unallocated_Memo",memos),
            ("Unaccepted",diagnostics),("Differences",deltas)):
    if v:
        pd.concat(v,ignore_index=True).to_csv(out/(n+".csv"),index=False)
if probes:
    directory=out/"Trials"
    directory.mkdir(exist_ok=True)
    for frame in probes:
        frame.to_csv(directory/(frame.case.iloc[0]+".csv"),index=False)
if transactions:
    tx=out/"Transactions"
    tx.mkdir(exist_ok=True)
    for frame in transactions:
        frame.to_csv(tx/(frame.case.iloc[0]+".csv"),index=False)
pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
pd.DataFrame(execution).to_csv(out/"Execution.csv",index=False)

def hashes(p):
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.glob("*.csv")}
pairs=[("OFF_PREFIX","SOFF",prior_runs/"RRBOTH"),("OFF_FIXED","SOFFSQ",prior_runs/"RSQ"),("ON_REPEAT","SREPEAT",runs/"SRBOTH")]
pairs.extend(("ZERO_EXCESS",n,prior_runs/ref[n]) for n in cases[:8])
identity=[]
for name,left,right in pairs:
    p=runs/left
    if not (p/"Kernel_ON_Annual.csv").exists() or not (right/"Kernel_ON_Annual.csv").exists():
        continue
    a,b=hashes(p),hashes(right)
    if name=="ZERO_EXCESS":
        if read(p,"SS_Unallocated").unallocated.ne(0).any(): continue
        a={k:v for k,v in a.items() if not k.startswith("SS_Unallocated") and not k.startswith("SS_Trial_")}
        b={k:v for k,v in b.items() if not k.startswith("SS_Unallocated") and not k.startswith("SS_Trial_")}
        if read(p,"Kernel_ON_Annual").year.tolist()!=read(right,"Kernel_ON_Annual").year.tolist():continue
    for file in sorted(a.keys()|b.keys()):
        identity.append(dict(check=name,case=left,file=file,actual=a.get(file),fixed=b.get(file),match=a.get(file)==b.get(file)))
pd.DataFrame(identity).to_csv(out/"Byte_Identity.csv",index=False)
prefix=[]
pairs_prefix=[("PSQ","RRSQ",prior_runs),("PKIND","RKIND",prior_runs),
              ("SOFF","RRBOTH",prior_runs),("PSQ","SRSQ",runs),("PKIND","SKIND",runs)]
for left,right,reference_root in pairs_prefix:
    p,q=runs/left,reference_root/right
    for f in ("Kernel_ON_Annual","Public_SS_Annual","Public_SS_Bilateral","ledger","Cash_Annual","Transactions"):
        if not (p/(f+".csv")).exists() or not (q/(f+".csv")).exists():
            continue
        a,b=read(p,f),read(q,f)
        end=min(a.year.max(),b.year.max())
        a=a[a.year.le(end)].reset_index(drop=True)
        b=b[b.year.le(end)].reset_index(drop=True)
        extras=[col for col in a.columns.difference(b.columns) if a[col].isna().all()]
        missing=[col for col in b.columns.difference(a.columns) if b[col].isna().all()]
        a,b=a.drop(columns=extras),b.drop(columns=missing)
        try:
            pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=True)
        except AssertionError:
            equal=False
        else:
            equal=True
        prefix.append(dict(case=left,fixed=right,file=f,through=end,rows=len(a),
                           extra_empty_columns=";".join(extras+missing),equal=equal))
if prefix:
    pd.DataFrame(prefix).to_csv(out/"Prefix_Identity.csv",index=False)
print(pd.DataFrame(execution).to_string(index=False))
print(pd.DataFrame(checks).groupby("check").passed.agg(["sum","count"]).to_string())
