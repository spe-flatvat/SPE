"""Trace old demand constraints and decompose the R1 matching/rate change."""
from hashlib import sha256
from pathlib import Path
import sys

import pandas as pd

out, runs, prior, old = map(Path, sys.argv[1:])
read = lambda path: pd.read_csv(path, float_precision="round_trip", low_memory=False)
data = read(out/"Annual.csv").set_index(["series","year"])
old_fiscal = read(old/"Fiscal_Bridge.csv")
if "series" not in old_fiscal:
    raise ValueError("Old fiscal series key missing")
old_fiscal = old_fiscal.set_index(["series","year"])
old_fields = ["funding_uncovered","surplus_unallocated","social_outlays","capital_outlays_gross","current_other_outlays"]
fields = ["desired_real","capacity","real_gdp","defl","nominal_tax","personal_tax_accrued","personal_tax_cash",
          "HH_disposable","HH_cash_resource","DEP_HH","cash_delivery_household_consumption",
          "government_consumption_nominal","public_investment_nominal","I_firm","formation_real","capital_open",
          "D_nfc_investment_budget","gg_pb","cash_delivery_unpaid_domestic_orders","rate_standard"]
base = "N3_PERSONAL"
old_rows = []
for label in ("N3_BOTH","CF2_25","CF2_50","CF2_75","N3_COEXIST"):
    observed = data.loc[label, fields].join(old_fiscal.loc[label, old_fields])
    control = data.loc[base, fields].join(old_fiscal.loc[base, old_fields])
    delta = (observed-control).add_prefix("delta_")
    old_rows.append(observed.join(delta).assign(series=label,comparator=base,
                    branch=data.loc[label,"gdp_constraint"], is_first_demand_year=lambda f:
                    f.branch.eq("DEMAND") & f.branch.eq("DEMAND").cumsum().eq(1)))
pd.concat(old_rows).reset_index().to_csv(out/"Legacy_Transmission.csv",index=False)

checks = []
for label, a, b in (
    ("OFF",runs/"BI_OFF", prior/"FR_SQ_BS"),
    ("R2",runs/"BI_REPEAT",prior/"BI_R2_N3_BOTH_ANCHOR"),
):
    for name in sorted({p.name for folder in (a,b) for p in folder.glob("*.csv")}):
        hashes = [sha256((f/name).read_bytes()).hexdigest() if (f/name).is_file() else None for f in (a,b)]
        checks.append(dict(case=label,file=name,new_sha256=hashes[0],reference_sha256=hashes[1],
                           passed=hashes[0] is not None and hashes[0]==hashes[1]))
identity=pd.DataFrame(checks)
identity.to_csv(out/"Replay_Identity.csv",index=False)
assert identity.passed.all() and identity.case.nunique()==2

rows=[]
for tag in ("SQ","F","N3","N3_BOTH"):
    folder=runs/f"BI_R0G_{tag}_ANCHOR"
    g=read(folder/"Kernel_ON_Annual.csv").set_index("year")
    assert g.index.tolist()==list(range(2026,2056))
    r0=data.loc[f"BI_R0_{tag}_ANCHOR"]
    r1=data.loc[f"BI_R1_{tag}_ANCHOR"]
    fields=["real_gdp","gdp_nominal","HH_disposable","cash_delivery_household_consumption","gg_pb","gg_debt","nominal_tax","I_firm"]
    inv=read(folder/"Bank_Interest_Invoices.csv")
    loan=inv[inv.kind.eq("loan")]
    dep=inv[inv.kind.eq("deposit")]
    assert len(inv)==116 and loan.rate.eq(.0061).all() and dep.rate.eq(.0056).all()
    assert loan.accrued.sub(loan.potential).abs().max()<1e-8
    for a,b,name in ((g,r0,"R0G-R0"),(r1,g,"R1-R0G")):
        rows.append((a[fields]-b[fields]).reset_index().assign(policy=tag,contrast=name))
pd.concat(rows).to_csv(out/"Rate_Matching_Bridge.csv",index=False)
print("OFF/R2 replay",identity.groupby("case").passed.agg(["size","sum"]).to_dict("index"))

fiscal_rows=[]
production_rows=[]
for name in sorted(set(data.index.get_level_values("series"))):
    folder = (runs if name.startswith("BI_R0_") else prior)/name
    if not (folder/"Native_Government_Scopes.csv").is_file():
        continue
    public=read(folder/"Native_Government_Scopes.csv")
    fields=["debt_open","debt_close","net_issuance","net_redemption","pb","interest_paid","interest_received",
            "funding_uncovered","surplus_unallocated","asset_drawdown","asset_acquisition"]
    year=public.groupby("year")
    assert year.scope.nunique().eq(3).all()
    budget=year[fields].sum(min_count=3)
    a=data.loc[name]
    diff = budget.debt_close - budget.debt_open
    budget["book_stock_residual"]=diff-budget.net_issuance+budget.net_redemption
    budget["reported_consolidated_debt"]=a.gg_debt
    budget["scope_vs_reported_debt_residual"]=budget.debt_close-a.gg_debt
    # Candidate bridge. Cash execution and accrual may use different bases.
    budget["cash_funding_candidate_residual"]=(diff + budget.pb - budget.interest_paid + budget.interest_received
        + budget.asset_drawdown - budget.asset_acquisition + budget.funding_uncovered - budget.surplus_unallocated)
    fiscal_rows.append(budget.reset_index().assign(series=name))
    import numpy as np
    tech=np.log(a.b10_technology)
    disruption=np.log(a.b10_disruption)
    capital=.35*np.log((a.capital_open-a.b10_damage)/(2.8387741187228124*580))
    labor=.65*np.log(a.b10_labor_index)
    capacity_log=np.log(a.capacity/580)
    production_rows.append(pd.DataFrame(dict(year=a.index,series=name,tech=tech,disruption=disruption,
        capital_net_of_damage=capital,labor_with_skill=labor,log_capacity=capacity_log,
        residual=capacity_log-tech-disruption-capital-labor)).reset_index(drop=True))
fiscal_output=pd.concat(fiscal_rows)
fiscal_output.to_csv(out/"Debt_Bridge_Native.csv",index=False)
production=pd.concat(production_rows)
production.to_csv(out/"Capacity_Contributions.csv",index=False)
print("Capacity maximum log residual",production.residual.abs().max())
print("Fiscal residual maxima",fiscal_output.filter(like="residual").abs().max().to_dict())
