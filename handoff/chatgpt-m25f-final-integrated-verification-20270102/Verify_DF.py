"""Recompute accepted values and identities directly from each run's CSVs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


TOL = 1e-6
SOLVER_TOL = 1e-8
YEARS = pd.Index(range(2027, 2056), name="year")
FLOWS = (
    "real_gdp", "nominal_gdp", "household_income_real", "consumption_real",
    "market_consumption_in_price", "owner_service_real", "saving_real",
    "firm_investment_real", "housing_investment_real", "total_formation_real",
    "demand_hh", "approved_hh", "executed_hh", "demand_nfc", "approved_nfc",
    "executed_nfc", "new_cohort_principal_hh", "legacy_repayment_hh",
)
STOCKS = ("government_debt", "capital_close", "arrears_hh_close", "arrears_nfc_close")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def annual(path, name):
    result = pd.read_csv(path / (name + ".csv")).set_index("year")
    if result.index.has_duplicates:
        raise ValueError(f"{path.name}/{name}: duplicate years")
    return result


def inspect(path, tag, checks, expected=YEARS):
    def check(name, values, limit=TOL):
        arr = np.asarray(values, dtype=float)
        value = float(np.max(np.abs(arr))) if arr.size and np.isfinite(arr).all() else float("inf")
        checks.append(dict(tag=tag, check=name, maximum=value, limit=limit,
                           status="PASS" if value <= limit else "FAIL"))

    full = annual(path, "Kernel_ON_Annual")
    k = full.loc[2027:]
    years = k.index
    check("accepted_year_sequence", int(not years.equals(expected)), 0)
    volume = annual(path, "Volume_Measure_Annual").reindex(years)
    credit = annual(path, "Credit_Annual").reindex(years)
    bank = annual(path, "Bank_Income_Annual").reindex(years)
    fiscal = pd.read_csv(path / "Kernel_ON_Fiscal.csv")
    gg = fiscal.loc[fiscal.scope.eq("GENERAL_GOVERNMENT")].set_index("year").reindex(years)
    result = pd.DataFrame(index=years)
    result["real_gdp"] = volume.real_gdp_constant_price
    result["nominal_gdp"] = k.gdp_nominal
    check("nominal_gdp_volume_ledger", volume.gdp_nominal - k.gdp_nominal)
    check("gdp_expenditure_components", volume.gdp_components_residual, SOLVER_TOL)
    check("gdp_price_volume_wedge", volume.gdp_nominal - volume.price_wedge_in_gdp
          - volume.real_gdp_constant_price * volume.deflator, SOLVER_TOL)
    trace = pd.read_csv(path / "Iterations.csv")
    if "phase" in trace:
        trace = trace[trace.phase.isna()]
    trace = trace[trace.year.isin(years)]
    terminal = trace.groupby("year").tail(1).set_index("year").reindex(years)
    residual = terminal.residual_vector.map(lambda v: max(abs(x) for x in json.loads(v)))
    check("accepted_solver_residual", residual, SOLVER_TOL)
    result["iterations_recorded"] = trace.groupby("year").size()
    result["terminal_solver_residual"] = residual
    check("bank_reserve_settlement", credit.bank_reserve_close_residual, SOLVER_TOL)
    for file in ("External_Finance_Journal", "Claim_Roll"):
        check(file.lower(), pd.read_csv(path / f"{file}.csv").residual, SOLVER_TOL)
    check("consolidated_capital_roll", k.capital_open - k.depreciation_real
          - k.b10_damage + k.formation_real + k.b10_repair - k.capital_close, SOLVER_TOL)
    check("consolidated_capital_carry", k.capital_open.iloc[1:].to_numpy()
          - k.capital_close.iloc[:-1].to_numpy(), SOLVER_TOL)
    for name, source in {
        "household_income_real": "HH_disposable", "consumption_real": "HH_consumption",
        "market_consumption_in_price": "HH_market_consumption", "owner_service_real": "owner_service",
        "saving_real": "HH_saving",
    }.items():
        result[name] = k[source] / k.defl
    check("household_saving", k.HH_disposable - k.HH_consumption - k.HH_saving)
    check("consumption_market_plus_imputed_rent", k.HH_consumption - k.HH_market_consumption - k.owner_service)
    result["government_debt"] = gg.debt_close
    debt = pd.read_csv(path / "Debt_Roll_Annual.csv")
    debt = debt[debt.year.isin(years)]
    holders = debt.loc[debt.holder.ne("TOTAL") & debt.open.notna()]
    check("government_debt_holder_roll",
          holders.open - holders.maturity_redemption + holders.refunding_issue
          + holders.new_financing_issue + holders.secondary_trade - holders.extra_redemption - holders.close,
          SOLVER_TOL)
    liabilities = debt.loc[debt.gov_liability_close.notna()].set_index("year").reindex(years)
    result["government_net_bond_issue"] = liabilities.net_issue
    holder_close = holders.groupby("year").close.sum().reindex(years)
    check("registered_debt_counterparty", holder_close - liabilities.close, SOLVER_TOL)
    check("government_liability_net_issue",
          liabilities.gov_liability_close - liabilities.gov_liability_open - liabilities.net_issue,
          SOLVER_TOL)
    result["registered_minus_fiscal_debt"] = holder_close - liabilities.gov_liability_close
    check("general_government_debt", gg.debt_close - k.gg_debt)
    for name, source in {
        "capital_close": "capital_close", "firm_investment_real": "capital_firm_real",
        "housing_investment_real": "capital_housing_real", "total_formation_real": "formation_real",
        "legacy_repayment_hh": "HH_repay",
    }.items():
        result[name] = k[source]
    result["new_cohort_principal_hh"] = credit.principal_hh
    for borrower in ("hh", "nfc"):
        app, approved, executed = [credit[f"{x}_{borrower}"] for x in ("demand", "approved", "executed")]
        for name, value in zip(("demand", "approved", "executed"), (app, approved, executed)):
            result[f"{name}_{borrower}"] = value
            check(f"{name}_{borrower}_nonnegative", value.clip(upper=0))
        check(f"{borrower}_approval_le_application", (approved - app).clip(lower=0))
        check(f"{borrower}_execution_le_approval", (executed - approved).clip(lower=0))
        arrears = f"arrears_{borrower}_close"
        result[arrears] = credit[arrears]
        check(f"{borrower}_arrears_nonnegative", credit[arrears].clip(upper=0))
    investment = annual(path, "Investment_Price_Annual").reindex(years)
    result["firm_expansion_wanted_real"] = investment.firm_real_wanted_expansion
    result["firm_expansion_order_nominal"] = investment.firm_nominal_expansion_order
    result["all_sector_formation_above_replacement_real"] = investment.expansion
    check("bank_dividend_income_credit_match", bank.fin_dividend_cash - credit.dividends_paid, SOLVER_TOL)
    check("bank_dividend_current_plus_prior",
          credit.dividend_current_paid + credit.dividend_prior_paid - credit.dividends_paid, SOLVER_TOL)
    result["bank_dividend_paid"] = credit.dividends_paid
    result["bank_dividend_limit"] = credit.dividend_limit
    check("bank_dividend_paid_within_limit", (credit.dividends_paid - credit.dividend_limit).clip(lower=0))
    if "fin_dividend_cash_limit" in credit:
        result["bank_dividend_cash_limit"] = credit.fin_dividend_cash_limit
        check("bank_dividend_paid_within_cash_limit",
              (credit.dividends_paid - credit.fin_dividend_cash_limit).clip(lower=0), SOLVER_TOL)
    for item in ("fin_cash_before_dividend", "fin_dividend_boundary_short", "fin_dividend_reserved_excluded"):
        if item in credit:
            result[item] = credit[item]
    check("household_loan_roll",
          k.LOAN_L_HH - full.LOAN_L_HH.shift().loc[years] - credit.executed_hh
          + credit.principal_hh + k.HH_repay)
    for name, value in {
        "bank_capital_ratio": bank.capital_ratio_close,
        "bank_liquidity_ratio": credit.liquidity_ratio,
    }.items():
        result[name] = value
        check(name + "_nonnegative", value.clip(upper=0))
    balance = pd.read_csv(path / "Balance_Sheets.csv")
    balance = balance[balance.year.isin(years)]
    for inst in ("LOAN", "DEP", "JGB"):
        subset = balance.loc[balance.instrument.eq(inst)]
        if len(subset):
            combined = subset.groupby("year")[["close_asset", "close_liability"]].sum().reindex(years)
            check(inst.lower() + "_counterparty", combined.close_asset - combined.close_liability)
    sectors = [name[3:] for name in k if name.startswith("NL_") and "dNW_" + name[3:] in k]
    check("sector_net_lending_vs_wealth", np.column_stack([k["NL_" + s] - k["dNW_" + s] for s in sectors]))
    check("aggregate_net_lending", k[["NL_" + s for s in sectors]].sum(axis=1))
    if tag.startswith(("DF_", "DFC_")):
        fields = ("open", "dep", "damage", "invest", "repair", "close")
        by_asset = {asset: {f: k[f"m25e_{asset}_{f}"] for f in fields} for asset in "BNHG"}
        weights = dict(zip("BNHG",(1237.2*0.975,1237.2*0.025,430.0,730.1)))
        rates = dict(zip("BNHG",(0.10298,0.10298,0.06117,0.03074)))
        for asset, d in by_asset.items():
            check(f"owner_scope_anchor_{asset}",d["open"].iloc[0]-k.capital_open.iloc[0]*weights[asset]/sum(weights.values()))
            check(f"fixed_depreciation_{asset}",d["dep"]-d["open"]*rates[asset])
            for field,values in d.items():
                result[f"asset_{asset}_{field}"] = values
            check(f"capital_roll_{asset}", d["open"] - d["dep"] - d["damage"] + d["invest"] + d["repair"] - d["close"])
            check(f"capital_carry_{asset}", d["open"].iloc[1:].to_numpy() - d["close"].iloc[:-1].to_numpy())
            check(f"capital_nonnegative_{asset}", np.minimum(np.column_stack(list(d.values())), 0))
        for field, model in {"open": "capital_open", "close": "capital_close", "dep": "depreciation_real",
                             "damage": "b10_damage", "repair": "b10_repair", "invest": "formation_real"}.items():
            aggregate = sum(d[field] for d in by_asset.values())
            check(f"consolidated_{field}", aggregate - k[model])
        damage = sum(d["damage"] for d in by_asset.values())
        repair = sum(d["repair"] for d in by_asset.values())
        check("repair_within_damage_backlog", (repair.cumsum() - damage.cumsum()).clip(lower=0))
        check("capacity_market_plus_housing", k.capacity - k.b10_m25e_capacity_market - k.b10_m25e_capacity_housing)
        housing = by_asset["H"]["open"]
        lag_gdp = full.real_gdp.shift().loc[years]
        scale = (k.m25e_rent_share.iloc[0] * lag_gdp.iloc[0]) / housing.iloc[0]
        check("housing_stock_imputed_rent_share", k.m25e_rent_share - scale * housing / lag_gdp, 1e-9)
    if (path/"Risk_Events.csv").is_file():
        risk = annual(path,"Risk_Events").reindex(years)
        hh = risk.hh_recon_delivered_real
        private = risk.private_recon_delivered_real
        check("private_housing_recovery_not_above_private_total", (hh-private).clip(lower=0))
        check("housing_ordinary_formation_excludes_recovery",
              k.capital_housing_real-hh-k.m25e_H_invest)
        check("business_ordinary_formation_excludes_recovery",
              k.capital_firm_real-(private-hh)-k.m25e_B_invest)
        result["household_recovery_real"] = hh
    base_propensity = k.HH_native_target.iloc[0] / k.HH_native_permanent.iloc[0]
    check("cash_rule_coefficient_time_invariant", k.HH_native_target - base_propensity*k.HH_native_permanent.clip(lower=0))
    check("cash_rule_coefficient_rounds_to_original_0882", round(base_propensity,3)-0.882, 0)
    check("cash_commitments_include_owner_payment", (k.M25H_owner_cost-k.HH_native_prior_commitments).clip(lower=0))
    result["owner_cost"] = k.M25H_owner_cost
    result["cash_rule_coefficient"] = base_propensity
    result["cash_rule_current"] = k.HH_native_cash_current
    result["cash_rule_commitments"] = k.HH_native_prior_commitments
    result["cash_rule_target"] = k.HH_native_target
    result["firm_expansion_order"] = annual(path,"Investment_Price_Annual").reindex(years).firm_nominal_expansion_order
    check("owner_cost_fisim_rate", k.M25H_owner_cost_fisim - (5.2220-1.3649)/58.4627*k.owner_service)
    check("owner_cost_other_rate", k.M25H_owner_cost_other - (58.4627-51.0551-5.2220+1.3649)/58.4627*k.owner_service)
    check("owner_cost_sum", k.M25H_owner_cost-k.M25H_owner_cost_fisim-k.M25H_owner_cost_other)
    check("imputed_surplus_receipt", k.M25F_HH_disposable_total-k.HH_disposable-k.M25F_imputed_os_increment)
    check("imputed_surplus_NFC_counterpart", k.os_nfc-k.M25F_os_nfc_after-k.M25F_imputed_os_increment)
    check("imputed_surplus_saving", k.M25F_HH_saving_total-k.HH_saving-k.M25F_imputed_os_increment)
    ledger = pd.read_csv(path/"ledger.csv")
    operating = ledger[~ledger.item.str.startswith(("capex_purchase","consumption_incl_vat","patient_charge_within_consumption"))].copy()
    operating["cash_net"] = operating.paid*(operating.payee.eq("HH").astype(int)-operating.payer.eq("HH").astype(int))
    post_cost = operating.groupby("year").cash_net.sum().reindex(years)
    coupon = annual(path,"ROW_Funding").reindex(years).hh_coupon
    check("flowonly_income_cash_bridge", k.HH_native_cash_current-k.M25H_owner_cost-post_cost-coupon)
    cost = ledger[ledger.item.str.startswith("owner_dwelling_")]
    check("owner_cost_settled_in_full", (cost.accrued-cost.paid).loc[cost.year.isin(years)])
    result["household_cash_after_owner_cost"] = post_cost + coupon
    tx = pd.read_csv(path/"Transactions.csv")
    owner = tx[tx.item.str.startswith("owner_dwelling_")]
    check("housing_cost_HH_NFC_counterparty", int(not (owner.payer.eq("HH") & owner.payee.eq("NFC")).all()), 0)
    paid = owner.groupby("year").amount_nominal_trn.sum().reindex(years).fillna(0)
    check("housing_cost_posting", paid-k.M25H_owner_cost)
    inv = pd.read_csv(path/"Trade_Invoices.csv")
    inv = inv[inv.year.isin(years)].copy()
    inv["cut"] = inv.identified_unfulfilled + inv.supply_short
    domestic = inv[inv.payee.eq("NFC")].groupby("year").cut.sum().reindex(years).fillna(0)
    check("domestic_cuts_from_invoices", domestic-k.cash_delivery_unpaid_domestic_orders)
    check("GDP_net_of_invoice_cuts", k.gdp_expenditure_side-domestic-k.gdp_nominal)
    result["gdp_order_basis_minus_nominal"] = k.gdp_expenditure_side-k.gdp_nominal
    result["household_deposit_close"] = annual(path,"HH_Asset_Annual").reindex(years).deposit_close
    result["household_loan_close"] = k.LOAN_L_HH
    result["reported_household_income_real"] = k.M25F_HH_disposable_total/k.defl
    result["reported_household_saving_real"] = k.M25F_HH_saving_total/k.defl
    return result.reset_index().assign(tag=tag)


def one_raw(directory):
    candidates = [p.parent for p in directory.rglob("Kernel_ON_Annual.csv")]
    if len(candidates) != 1:
        raise ValueError(f"{directory}: accepted output directory count {len(candidates)}")
    return candidates[0]



def main():
    out=Path("delivery")
    status={s.split()[0]:int(s.split()[1].split("=")[1]) for s in (out/"Execution.log").read_text().splitlines() if " exit=" in s}
    checks, tables=[],[]
    partial_tables=[]
    for tag,exit_code in sorted(status.items()):
        if exit_code==0 and tag.startswith(("DF_","DFC_")):
            tables.append(inspect(one_raw(Path("run/runs")/("X_"+tag)),tag,checks))
    if not tables:
        raise SystemExit("No finished DF runs")
    for tag,exit_code in sorted(status.items()):
        if exit_code!=0 and tag=="DF_M05_F":
            partial=one_raw(Path("run/runs")/("X_"+tag))
            prefix=inspect(partial,tag,checks,pd.Index(range(2027,2038),name="year"))
            prefix.to_csv(out/"DF_Partial_Annual.csv",index=False)
            partial_tables.append(prefix)
            trace=pd.read_csv(partial/"Iterations.csv")
            failed=trace[(trace.year==2038)&trace.phase.isna()].iloc[-1]
            maximum=max(abs(x) for x in json.loads(failed.residual_vector))
            checks.append(dict(tag=tag,check="2038_solver_acceptance",maximum=maximum,limit=SOLVER_TOL,
                               status="FAIL" if maximum>SOLVER_TOL else "PASS"))
    df=pd.concat(tables,ignore_index=True)
    df.to_csv(out/"DF_Annual.csv",index=False)
    pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
    cal=pd.read_csv("../m25cal/delivery/Annual.csv")
    v7=pd.read_csv("../m25f/delivery/Independent_Annual.csv")
    annual_compare=[]
    summary=[]
    metrics=[*FLOWS,"government_debt","household_deposit_close","household_loan_close",
             "reported_household_income_real"]
    for tag,d in pd.concat([df,*partial_tables],ignore_index=True).groupby("tag"):
        case=tag.split("_",1)[1]
        calm=tag.startswith("DFC_")
        for model,t in (("DF",d),("CAL",cal[cal.tag.eq(("CALC_" if calm else "CAL_")+case)]),
                        ("v7",v7[v7.tag.eq(("OC_" if calm else "O_")+case)])):
            t=t.sort_values("year").copy()
            if model in {"CAL","v7"}:
                control=("CALC_" if calm else "CAL_")+case if model=="CAL" else ("OC_" if calm else "O_")+case
                root=Path("../m25cal/run/runs" if model=="CAL" else "../m25f/runtime-adapter/runs")/("X_"+control)
                k0=annual(root,"Kernel_ON_Annual")
                t["household_deposit_close"]=t.year.map(annual(root,"HH_Asset_Annual").deposit_close)
                t["household_loan_close"]=t.year.map(k0.LOAN_L_HH)
                t["reported_household_income_real"]=t.household_income_real
            complete=t.year.tolist()==YEARS.tolist()
            assert complete or (tag=="DF_M05_F" and model=="DF" and t.year.tolist()==list(range(2027,2038))),(tag,model)
            annual_compare.append(t.reindex(columns=["year",*metrics]).assign(tag=tag,model=model,status="complete" if complete else "accepted_prefix"))
            if not complete:
                continue
            for key in metrics:
                if key in t:
                    summary.append(dict(tag=tag,model=model,metric=key,last=t[key].iloc[-1],
                                        cumulative=t[key].sum() if key in FLOWS or key=="reported_household_income_real" else None))
    pd.concat(annual_compare).to_csv(out/"Annual_Comparison.csv",index=False)
    sm=pd.DataFrame(summary)
    sm.to_csv(out/"Summary.csv",index=False)
    ref=pd.read_csv("fixed/results/Annual.csv")
    ref["tag"]=ref.variant+"_"+ref.case
    b=df.merge(ref[["tag","year","real_gdp"]],on=["tag","year"],suffixes=("_work","_source"),validate="1:1")
    b["yearly_diff"]=b.real_gdp_work-b.real_gdp_source
    out_diff=b.groupby("tag").agg(years=("year","size"),cumulative_difference=("yearly_diff","sum"),
                         maximum_annual_difference=("yearly_diff",lambda ss:ss.abs().max()))
    out_diff.to_csv(out/"DF_Source_Comparison.csv")
    r=sm[(sm.metric=="real_gdp")].copy()
    r["condition"]=r.tag.str.rsplit("_",n=1).str[0]
    r["policy"]=r.tag.str.rsplit("_",n=1).str[-1]
    grid=r.pivot(index=["condition","model"],columns="policy",values="cumulative")
    if "N3" in grid and "SQ" in grid:
        grid["N3_minus_SQ"]=grid.N3-grid.SQ
    grid.to_csv(out/"Policy_Comparison.csv")
    print("Finished",len(tables),pd.Series([x["status"] for x in checks]).value_counts().to_dict())


if __name__=="__main__":
    main()
