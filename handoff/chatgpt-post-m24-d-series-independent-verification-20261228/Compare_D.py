"""Compare same-environment Work runs and retain separate fixed Claude series."""
from pathlib import Path
import hashlib
import pandas as pd

out=Path("d-stage-b")
prior=next(Path("d-fixed/handoff").glob("chatgpt-post-m24-c-series-*"))
files=pd.read_csv(prior/"Manifest.csv").set_index("path")
reuse=[]
for name in ("Matched_Annual.csv","OFF_Regression.csv"):
    payload=(prior/name).read_bytes()
    fixed=files.loc[f"handoff/{prior.name}/{name}"]
    digest=hashlib.sha256(payload).hexdigest()
    assert (len(payload),digest)==(fixed["bytes"],fixed["sha256"])
    reuse.append(("d67fc2ee35f78cb3551b3b415899b5f6b5f13043",fixed.name,len(payload),digest))
pd.DataFrame(reuse,columns=["commit","path","bytes","sha256"]).to_csv(out/"D_Reuse.csv",index=False)
old=pd.read_csv(prior/"Matched_Annual.csv")
old=old[old.arm.isin(["B0","C2"]) & old.condition.str.fullmatch(r"(GM|G0)_(PZ|CP|TW|NA)_P_(SQ|F|N3)")].copy()
def first(x):
    return x.index.min() if not x.empty else None
events=[]
for (arm,condition),y in old.groupby(["arm","condition"]):
    y=y.set_index("year").sort_index()
    change=y.real_gdp.pct_change(fill_method=None)*100
    later=change.loc[2040:].dropna()
    events.append(dict(arm=arm,condition=condition,change_2031=change.get(2031),worst_year=later.idxmin(),worst_pct=later.min(),
        first_gov_unpaid_gt10=first(y[y.government_unpaid.gt(10)]),first_liquidity_nonpositive=first(y[y.bank_signed_liquidity.le(0)]),
        first_credit_cut=first(y[y.firm_credit_request.sub(y.firm_credit_approval).gt(1e-8)]),
        first_zero_investment=first(y.loc[2027:][y.loc[2027:,"firm_investment_real"].abs().le(1e-8)]),
        gdp2055=y.real_gdp.get(2055),gov_unpaid2055=y.government_unpaid.get(2055),f_paid=y.f_rebate_cash_paid.sum(min_count=1)))
pd.DataFrame(events).to_csv(out/"B0_C2_Events.csv",index=False)
annual=pd.read_csv(out/"D_Annual_Audit.csv")
work=annual[annual.source.eq("Work_fixed_environment")].copy()
work["condition"]=work.case.str.split("_",n=1).str[1]
facts=work.merge(old[old.arm.eq("B0")],on=["year","condition"],suffixes=("","_b0"),validate="many_to_one")
facts["real_gdp_delta"]=facts.real_gdp_constant_price-facts.real_gdp
facts["nominal_gdp_delta"]=facts.gdp_nominal-facts.nominal_gdp
facts["real_market_consumption_delta"]=facts.market_volume_constant_price-facts.hh_market_consumption_real
facts["gov_unpaid_delta"]=facts.gov_unpaid-facts.government_unpaid
fields=["real_gdp_delta","nominal_gdp_delta","real_market_consumption_delta","gov_unpaid_delta"]
if len(facts):
    facts[["case","year","condition",*fields]].to_csv(out/"D_Work_vs_B0.csv",index=False)
    result=facts.groupby("case")[fields].sum(min_count=29).add_prefix("cumulative_").join(facts[facts.year.eq(2055)].set_index("case")[fields].add_suffix("_2055"))
    result.to_csv(out/"D_Work_Summary.csv")
off=Path("d-calc/runs/X_OFF_GM_CP_P_SQ")
if (off/"Kernel_ON_Annual.csv").exists():
    checks=[]
    for row in pd.read_csv(prior/"OFF_Regression.csv").itertuples():
        if row.case!="OFF_PUBLISHED_ENV":
            continue
        path=off/row.file
        payload=path.read_bytes() if path.is_file() else None
        sha=hashlib.sha256(payload).hexdigest() if payload is not None else None
        checks.append((row.file,sha,row.fixed_sha256,"MATCH" if sha==row.fixed_sha256 else "DIFFERENT"))
    pd.DataFrame(checks,columns=["file","actual_sha256","reference_sha256","result"]).to_csv(out/"D_OFF_Regression.csv",index=False)
