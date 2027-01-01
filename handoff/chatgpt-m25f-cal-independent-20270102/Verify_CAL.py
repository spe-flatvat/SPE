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


def inspect(path, tag, checks, config):
    def check(name, values, limit=TOL):
        arr = np.asarray(values, dtype=float)
        value = float(np.max(np.abs(arr))) if arr.size and np.isfinite(arr).all() else float("inf")
        checks.append(dict(tag=tag, check=name, maximum=value, limit=limit,
                           status="PASS" if value <= limit else "FAIL"))

    full = annual(path, "Kernel_ON_Annual")
    k = full.loc[2027:]
    years = k.index
    expected = YEARS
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
    result["depreciation_real"] = k.depreciation_real
    result["capacity"] = k.capacity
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
    if tag.startswith(("CAL_", "CALC_", "CH047_", "CH066_")):
        fields = ("open", "dep", "damage", "invest", "repair", "close")
        by_asset = {asset: {f: k[f"m25e_{asset}_{f}"] for f in fields} for asset in "BNHG"}
        weights = list(map(float,config["SPE_M25E_SPLIT"].split(",")))
        rates = list(map(float,config["SPE_M25E_DELTA"].split(",")))
        b,h,g = weights
        allocation = dict(zip("BNHG",(0.975*b,0.025*b,h,g)))
        rate = dict(zip("BNHG",(rates[0],rates[0],rates[1],rates[2])))
        for asset, d in by_asset.items():
            check(f"opening_split_{asset}", d["open"].iloc[0]-k.capital_open.iloc[0]*allocation[asset]/sum(weights))
            check(f"fixed_depreciation_rate_{asset}",d["dep"]-rate[asset]*d["open"])
            for field, values in d.items():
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
    return result.reset_index().assign(tag=tag)


def one_raw(directory):
    candidates = [p.parent for p in directory.rglob("Kernel_ON_Annual.csv")]
    if len(candidates) != 1:
        raise ValueError(f"{directory}: accepted output directory count {len(candidates)}")
    return candidates[0]



def main():
    parser = argparse.ArgumentParser()
    for name in ("run_root", "prior_annual", "fixed", "out"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    checks, frames = [], []
    logs = a.out.joinpath("Execution.log").read_text().splitlines()
    exits = {s.split()[0]: int(s.split()[1].split("=")[1]) for s in logs if " exit=" in s}
    settings = {}
    for line in a.out.joinpath("settings/Executed.txt").read_text().splitlines():
        name,policy,*items = line.split()
        settings[name] = dict(x.split("=",1) for x in items)
    for d in sorted(a.run_root.glob("X_*")):
        tag = d.name[2:]
        if tag in exits and exits[tag] == 0:
            frames.append(inspect(one_raw(d), tag, checks, settings[tag]))
    if not frames:
        raise SystemExit("No complete runs yet")
    annuals = pd.concat(frames, ignore_index=True)
    annuals.to_csv(a.out / "Annual.csv", index=False)
    pd.DataFrame(checks).to_csv(a.out / "Checks.csv", index=False)
    prior = pd.read_csv(a.prior_annual)
    prior_root = a.prior_annual.parent.parent
    for tag in prior.tag.unique():
        variant = tag.split("_", 1)[0]
        if variant not in {"O", "OC", "V6", "V6C"}:
            continue
        folder = ("runtime-adapter" if variant in {"O","OC"} else "stage-audit")
        source = prior_root / folder / "runs" / ("X_" + tag) / "Kernel_ON_Annual.csv"
        if source.is_file():
            dep = pd.read_csv(source, usecols=["year","depreciation_real"]).set_index("year").depreciation_real
            mask = prior.tag.eq(tag)
            prior.loc[mask,"depreciation_real"] = prior.loc[mask,"year"].map(dep)
    old = pd.concat([prior[prior.tag.str.startswith(("O_", "OC_", "V6_", "V6C_"))], annuals[annuals.tag.str.startswith(("CAL_", "CALC_", "CH047_", "CH066_"))]], ignore_index=True)
    flow = list(FLOWS) + ["depreciation_real"]
    summed = old.groupby("tag")[flow].sum(min_count=1)
    last = old.sort_values("year").groupby("tag").tail(1).set_index("tag")
    summed = summed.join(last[list(STOCKS) + ["year"]])
    data = []
    for tag in sorted(summed.index):
        variant, _, case = tag.partition("_")
        if variant not in {"CAL", "CALC"}:
            continue
        base = ("V6C_" if variant == "CALC" else "V6_") + case
        control = ("OC_" if variant == "CALC" else "O_") + case
        for metric in flow + list(STOCKS):
            data.append(dict(tag=tag, metric=metric, CAL=summed.loc[tag, metric],
                             CAND=summed.loc[base, metric], v7=summed.loc[control, metric],
                             CAL_minus_CAND=summed.loc[tag, metric]-summed.loc[base, metric],
                             CAL_minus_v7=summed.loc[tag, metric]-summed.loc[control, metric]))
    pd.DataFrame(data).to_csv(a.out / "Comparison.csv", index=False)
    fixed=pd.read_csv(a.fixed/"results/Summary.csv")
    fixed["tag"]=fixed.variant+"_"+fixed.case
    fixed=fixed[fixed.tag.str.startswith(("CAL_", "CALC_"))].set_index("tag")
    gd=summed.loc[summed.index.intersection(fixed.index),["real_gdp"]].join(fixed[["real_gdp_cum"]])
    gd["official_env_minus_source"]=gd.real_gdp-gd.real_gdp_cum
    gd.to_csv(a.out/"CAL_Source_Comparison.csv")
    sensitivity=[]
    for tag in summed.index:
        if tag.startswith(("CH047_","CH066_")):
            cal="CAL_"+tag.split("_",1)[1]
            if cal in summed.index:
                sensitivity.append(dict(tag=tag,CAL=summed.loc[cal,"real_gdp"],
                                        real_gdp=summed.loc[tag,"real_gdp"],
                                        difference=summed.loc[tag,"real_gdp"]-summed.loc[cal,"real_gdp"]))
    pd.DataFrame(sensitivity).to_csv(a.out/"Housing_Sensitivity.csv",index=False)
    checks_frame=pd.DataFrame(checks)
    print("runs",len(frames),"exit_failures",[(k,v) for k,v in exits.items() if v],
          "checks",checks_frame.status.value_counts().to_dict())
    ranking=[]
    for label,stem,base,control in (("複合","CAL","V6","O"),("平穏","CALC","V6C","OC")):
        for growth in ("ZERO","M05"):
            for version,prefix in (("CAL",stem),("CAND",base),("v7",control)):
                ids={p:f"{prefix}_{growth}_{p}" for p in ("SQ","F","N3")}
                if all(t in summed.index for t in ids.values()):
                    levels={p:summed.loc[t,"real_gdp"] for p,t in ids.items()}
                    ranking.append(dict(risk=label,growth=growth,model=version,**levels,
                                        N3_minus_SQ=levels["N3"]-levels["SQ"],F_minus_SQ=levels["F"]-levels["SQ"],
                                        rank=" > ".join(sorted(levels,key=levels.get,reverse=True))))
    pd.DataFrame(ranking).to_csv(a.out/"Policy_Rank.csv",index=False)
    if not gd.empty:
        print("max GDP difference against Claude CAL",gd.official_env_minus_source.abs().max())


if __name__ == "__main__":
    main()
