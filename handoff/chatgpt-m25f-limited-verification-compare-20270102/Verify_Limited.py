"""Recompute targeted verification from the original annual and transaction CSVs."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

runs, fixed_raw, out = map(Path, sys.argv[1:])
years = pd.Index(range(2027,2056), name="year")
checks, accepted, reused, derived = [], [], [], []
targets = {"DF_M05_F", "DF_M05_SQ"}
observed = set()

def annual(root, name):
    table = pd.read_csv(root/f"{name}.csv").set_index("year")
    assert not table.index.has_duplicates, (root, name)
    return table

def main_steps(path):
    table = pd.read_csv(path)
    return table[table.phase.isna()] if "phase" in table else table

for path in sorted(fixed_raw.glob("*/Iterations.csv")):
    case = path.parent.name
    if case in targets:
        continue
    t=main_steps(path)
    assert t.year.unique().tolist()==list(years) and t.iteration.max()<100,case
    reused.append(dict(tag=case,main_iterations_max=int(t.iteration.max()),first_possible_trigger=100,
                       result="existing PASS reusable; trigger unreachable"))
assert len(reused)==10
pd.DataFrame(reused).to_csv(out/"Reuse_Proof.csv",index=False)

def enrich(k, v, root):
    data=pd.DataFrame(index=years)
    data["household_income"]=k.HH_disposable
    data["market_consumption_real"]=v.market_volume_constant_price
    data["price_level"]=k.defl
    data["tax_accrual"]=k.nominal_tax
    data["social_contributions"]=k.contributions
    data["capacity"]=k.capacity
    data["utilization_pct"]=100*k.real_volume/k.capacity if "real_volume" in k else 100*v.real_gdp_constant_price/k.capacity
    credit=annual(root,"Credit_Annual").loc[years]
    data["nfc_writeoff"]=credit.research_writeoff_nfc
    data["arrears_nfc_close"]=credit.arrears_nfc_close
    data["export_claim"]=annual(root,"External_Finance_Annual").loc[years,"closing_export_claim"]
    g=pd.read_csv(root/"Native_Government_Scopes.csv")
    selected=g[g.scope.isin(["CENTRAL","LOCAL","SOCIAL_SECURITY"])]
    assert len(selected)==len(years)*3
    data["general_government_balance"]=selected.groupby("year").balance.sum()
    return data

for raw in sorted(fixed_raw.glob("DF*")):
    if not (raw/"Native_Government_Scopes.csv").exists() or raw.name=="DF_M05_F":
        continue
    k=annual(raw,"Kernel_ON_Annual").loc[years]
    v=annual(raw,"Volume_Measure_Annual").loc[years]
    derived.append(enrich(k,v,raw).reset_index().assign(tag=raw.name))

for case in sorted(targets):
    candidates = list((runs/f"X_{case}").glob("Kernel_ON_Annual.csv"))
    if not candidates:
        continue
    assert len(candidates)==1,candidates
    root = candidates[0].parent
    observed.add(case)
    def check(name, values, tol):
        values=np.asarray(values,dtype=float)
        maximum=float(np.abs(values).max()) if values.size and np.isfinite(values).all() else float("inf")
        checks.append(dict(tag=case,check=name,max_absolute=maximum,tolerance=tol,
                           status="PASS" if maximum<=tol else "FAIL"))

    k=annual(root,"Kernel_ON_Annual")
    v=annual(root,"Volume_Measure_Annual")
    check("accepted years",int(k.loc[2027:].index.equals(years) and v.loc[2027:].index.equals(years))-1,0)
    if not k.loc[2027:].index.equals(years) or not v.loc[2027:].index.equals(years):
        continue
    k,v=k.loc[years],v.loc[years]
    t=main_steps(root/"Iterations.csv")
    terminal=t.groupby("year",sort=True).tail(1).set_index("year").reindex(years)
    residual=terminal.residual_vector.map(lambda value:max(map(abs,json.loads(value))))
    check("terminal residual",residual,1e-8)
    check("iteration ceiling",max(0,int(terminal.iteration.max())-1800),0)
    check("nominal GDP across ledgers",k.gdp_nominal-v.gdp_nominal,1e-8)
    check("real GDP × deflator plus wedge",v.real_gdp_constant_price*v.deflator+v.price_wedge_in_gdp-k.gdp_nominal,1e-8)
    check("current-volume GDP across ledgers",k.real_gdp-v.real_gdp_current,1e-8)
    invoices=pd.read_csv(root/"Trade_Invoices.csv")
    domestic=invoices[invoices.payee.eq("NFC")]
    cut=(domestic.identified_unfulfilled+domestic.supply_short).groupby(domestic.year).sum().reindex(years,fill_value=0)
    check("delivery GDP net of domestic invoice cuts",k.gdp_expenditure_side-cut-k.gdp_nominal,1e-8)
    check("domestic invoice cuts across ledgers",cut-k.cash_delivery_unpaid_domestic_orders,1e-8)
    ledger=pd.read_csv(root/"ledger.csv")
    paid=ledger[~ledger.item.str.startswith(("capex_purchase","consumption_incl_vat","patient_charge_within_consumption"))]
    hh_cash=(paid.paid*(paid.payee.eq("HH").astype(int)-paid.payer.eq("HH").astype(int))).groupby(paid.year).sum().reindex(years)
    coupons=annual(root,"ROW_Funding").loc[years,"hh_coupon"]
    check("homeowner cash bridge plus coupons",k.HH_native_cash_current-k.M25H_owner_cost-hh_cash-coupons,1e-6)
    transfer=ledger[ledger.year.isin(years)&ledger.item.str.startswith("owner_dwelling_")]
    check("homeowner cost settled",transfer.accrued-transfer.paid,1e-6)
    tx=pd.read_csv(root/"Transactions.csv")
    owner=tx[tx.year.isin(years)&tx.item.str.startswith("owner_dwelling_")]
    check("homeowner cost counterparty",int(len(owner)>0 and (owner.payer.eq("HH")&owner.payee.eq("NFC")).all())-1,0)
    check("homeowner cost posting",owner.groupby("year").amount_nominal_trn.sum().reindex(years)-k.M25H_owner_cost,1e-6)
    credit=annual(root,"Credit_Annual").loc[years]
    bank=annual(root,"Bank_Income_Annual").loc[years]
    check("bank dividend same cash payment",bank.fin_dividend_cash-credit.dividends_paid,1e-8)
    check("bank reserve settlement",credit.bank_reserve_close_residual,1e-8)
    for n in ("External_Finance_Journal","Claim_Roll"):
        check(n,pd.read_csv(root/f"{n}.csv").residual,1e-8)
    balance=pd.read_csv(root/"Balance_Sheets.csv")
    counter=balance[balance.year.isin(years)&balance.instrument.isin(["DEP","LOAN","JGB"])].groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
    check("counterpart balance assets minus liabilities",counter.close_asset-counter.close_liability,1e-6)
    out_data=enrich(k,v,root)
    out_data["real_gdp"]=v.real_gdp_constant_price
    out_data["nominal_gdp"]=k.gdp_nominal
    out_data["household_income_real"]=k.HH_disposable/k.defl
    out_data["consumption_real"]=k.HH_consumption/k.defl
    out_data["firm_investment_real"]=k.capital_firm_real
    out_data["government_debt"]=k.gg_debt
    out_data["executed_nfc"]=credit.executed_nfc
    out_data["terminal_residual"]=residual
    out_data["iterations"]=terminal.iteration
    hits=t["m25f_div_bracket"].eq(1).groupby(t.year).sum() if "m25f_div_bracket" in t else pd.Series(dtype=float)
    out_data["bracket_steps"]=hits.reindex(years,fill_value=0)
    accepted.append(out_data.reset_index().assign(tag=case))
if derived:
    pd.concat(derived,ignore_index=True).to_csv(out/"Candidate_Extra_Series.csv",index=False)
if checks:
    pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
    for row in checks:
        if row['status']=="FAIL":
            print(row)
if accepted:
    pd.concat(accepted,ignore_index=True).to_csv(out/"New_Annual.csv",index=False)
print(f"Observed {len(observed)}/2 new runs; annual rows from {len(accepted)} runs; retained 10 case checks")
