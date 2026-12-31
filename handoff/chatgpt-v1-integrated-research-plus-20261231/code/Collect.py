"""Collect accepted run tables and compare fixed prior research paths."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def read(run, table):
    return pd.read_csv(run / f"{table}.csv").set_index("year")


def collect(run):
    k = read(run, "Kernel_ON_Annual").loc[2027:]
    v = read(run, "Volume_Measure_Annual").reindex(k.index)
    c = read(run, "Credit_Annual").reindex(k.index)
    e = read(run, "External_Finance_Annual").reindex(k.index)
    unexecuted = k.get("STRUCT_gov_unexecuted", 0.0)
    desired_executable = k.desired_volume - (1 - k.capital_import_share) * unexecuted / k.defl
    annual = pd.DataFrame({
        "real_gdp": v.real_gdp_constant_price,
        "nominal_gdp": k.gdp_nominal,
        "consumption_real": k.HH_consumption / k.defl,
        "market_consumption_real": v.market_volume_constant_price,
        "household_income": k.HH_disposable,
        "capacity": k.capacity,
        "utilization_pct": 100 * k.real_volume / k.capacity,
        "desired_over_capacity": k.desired_real / k.capacity,
        "executable_demand_over_capacity": desired_executable / k.capacity,
        "firm_investment_real": k.capital_firm_real,
        "depreciation_real": k.depreciation_real,
        "operating_surplus": k.os_nfc + k.os_fin,
        "credit_execution": c.executed_nfc,
        "credit_approval": c.approved_nfc,
        "screening_reason": c.bank_nfc_screen_reason,
        "nfc_operating_cash": c.signed_operating_cash,
        "export_claim": e.closing_export_claim,
        "price_level": k.defl,
        "capital_price": k.capital_price,
        "capital_close": k.capital_close,
    })
    it = pd.read_csv(run / "Iterations.csv")
    if "phase" in it:
        it = it[it.phase.isna()]
    residual = it[it.year.isin(k.index)].groupby("year").tail(1)
    residual = residual.residual_vector.map(lambda s: max(map(abs, json.loads(s))))
    claims = pd.read_csv(run / "Claim_Roll.csv")
    opening = pd.read_csv(run / "Opening_Counterpart_Checks.csv")
    journal = pd.read_csv(run / "External_Finance_Journal.csv")
    balances = pd.read_csv(run / "Balance_Sheets.csv")
    deposits = balances[balances.instrument.eq("DEP") & balances.year.isin(k.index)]
    checks = {
        "nonnegative_deposits": ((-deposits.close_asset).clip(lower=0).max(), 1e-8),
        "bank_reserve_residual": (c.bank_reserve_close_residual.abs().max(), 1e-8),
        "quantity_identity": ((k.real_volume - desired_executable.clip(upper=k.capacity)).abs().max(), 1e-8),
        "external_journal_residual": (journal.residual.abs().max(), 1e-8),
        "solver_residual": (residual.max(), 1e-8),
        "expenditure_identity": (v.gdp_components_residual.abs().max(), 1e-8),
        "price_volume_identity": ((v.gdp_nominal - v.price_wedge_in_gdp
                                   - v.real_gdp_constant_price * v.deflator).abs().max(), 1e-8),
        "opening_counterparty": (opening.loc[opening.type.eq("INSTRUMENT"), "value"].abs().max(), 1e-8),
        "claim_roll": (claims.residual.abs().max(), 1e-8),
        "capital_roll": ((k.capital_close - k.capital_open + k.depreciation_real
                          - k.formation_real + k.b10_damage - k.b10_repair).abs().max(), 1e-8),
        "capital_carry": ((k.capital_open - k.capital_close.shift()).abs().max(), 1e-8),
        "credit_over_approval": ((c.executed_nfc - c.approved_nfc).clip(lower=0).max(), 1e-8),
        "credit_posting": ((c.executed_nfc - k.credit_draw_nfc).abs().max(), 1e-8),
        "nonnegative_realization": ((-k[["real_volume", "capacity", "capital_close", "formation_real",
                                        "capital_firm_real"]]).clip(lower=0).max().max(), 1e-8),
        "within_capacity": ((k.real_volume - k.capacity).clip(lower=0).max(), 1e-8),
    }
    return annual.reset_index(), checks


def supply_decomposition(k, case):
    pieces = pd.DataFrame({
        "labor": .65 * np.log(k.capacity_labor_index),
        "technology": np.log(k.capacity_technology),
        "capital_after_damage": .35 * np.log(k.capital_open - k.b10_damage),
        "disruption": np.log(k.capacity_disruption),
    })
    decomposition = pieces.diff()
    decomposition["log_capacity_change"] = np.log(k.capacity).diff()
    decomposition["unexplained"] = decomposition.log_capacity_change - decomposition[list(pieces)].sum(axis=1)
    return decomposition.reset_index().assign(case=case)


def overlap_matches(short, long):
    if not short.index.equals(long.index) or not short.columns.equals(long.columns):
        return False
    return bool((short.eq(long) | (short.isna() & long.isna())).all().all())


def main():
    parser = argparse.ArgumentParser()
    for name in ("runtime", "claude", "work", "official_annual", "delivery"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    data = args.delivery / "data"
    data.mkdir(exist_ok=True)
    claude = pd.read_csv(args.claude / "results/Annual.csv")
    historical = claude[claude.version.isin(["V1", "BOTH"])].copy()
    historical.loc[historical.version.eq("V1") & historical.year.gt(2055), "version"] = "V1EXT"
    historical = historical.rename(columns={"borrow_executed": "credit_execution"})
    v1 = pd.read_csv(args.official_annual)
    v1 = v1[v1.arm.eq("FINAL50") & v1.case.str.startswith("GM_CP_P_")].copy()
    v1["policy"] = v1.case.str.removeprefix("GM_CP_P_")
    assert set(v1.policy) == {"SQ", "F", "N3"} and len(v1) == 90
    v1["version"] = "OFFICIAL"
    v1["real_gdp"] = v1.gdp
    v1["utilization_pct"] = 100 * v1.gdp / v1.capacity
    v1["firm_investment_real"] = v1.firm_formation
    official = v1[["version", "policy", "year", "real_gdp", "capacity", "utilization_pct",
                   "firm_investment_real", "export_claim"]]
    tables = [official, historical]
    checks = []
    index = []
    for run in sorted((args.runtime / "runs").glob("X_*")):
        for p in sorted(run.glob("*.csv")):
            b = p.read_bytes()
            stored = args.delivery / "raw" / run.name / p.name
            if stored.exists() and stored.read_bytes() != b:
                raise ValueError(f"Raw delivery mismatch: {stored}")
            custody = "staged_for_GitHub" if stored.exists() else "runtime_only"
            index.append((run.name, p.name, len(b), hashlib.sha256(b).hexdigest(), custody))
    paths = {}
    supply = []
    for policy in ("SQ", "F", "N3"):
        work = pd.read_csv(args.work / f"data/Annual_{policy}.csv")
        work = work[work.case.eq(f"INTEGRATED_{policy}")].assign(version="WORK")
        tables.append(work.rename(columns={"market_consumption": "market_consumption_real",
                                          "firm_investment": "firm_investment_real"}))
        for end in (2056, 2075):
            case = f"X_INT{end}_{policy}"
            run = args.runtime / "runs" / case
            if not (run / "Kernel_ON_Annual.csv").exists():
                checks.append((case, "requested_end_year", None, end, "NO_ANNUAL_TABLE"))
                continue
            annual, metrics = collect(run)
            paths[policy, end] = run
            k = read(run, "Kernel_ON_Annual").loc[2027:]
            if policy == "N3" and end == 2075:
                credit = read(run, "Credit_Annual").reindex(k.index)
                external = read(run, "External_Finance_Annual").reindex(k.index)
                credit[["demand_nfc", "approved_nfc", "executed_nfc", "cap_capital", "cap_liquidity",
                        "signed_operating_cash", "signed_debt_room", "bank_nfc_screen_reason"]].join(
                    k[["capital_firm_real", "os_nfc", "defl", "capacity"]]).join(
                    external[["closing_export_claim", "export_new_unpaid", "export_old_recovery"]]
                ).to_csv(data / "N3_Credit_Trace.csv")
            supply.append(supply_decomposition(k, case))
            observed = annual.year.to_list()
            checks.append((case, "requested_end_year", observed[-1] if observed else None, end,
                           "PASS" if observed == list(range(2027, end + 1)) else "FAIL"))
            for metric, (value, tolerance) in metrics.items():
                checks.append((case, metric, value, tolerance,
                               "PASS" if value <= tolerance else "FAIL" if pd.notna(value) else "NO_DATA"))
            tables.append(annual.assign(version=f"INT{end}", policy=policy))
        if (policy, 2056) in paths and (policy, 2075) in paths:
            for table in ("Kernel_ON_Annual", "Volume_Measure_Annual", "Credit_Annual",
                          "External_Finance_Annual", "Investment_Price_Annual"):
                short = read(paths[policy, 2056], table).loc[2027:]
                long = read(paths[policy, 2075], table).reindex(short.index)
                same = overlap_matches(short, long)
                checks.append((policy, f"overlap_{table}", len(short), 30,
                               "PASS" if same and len(short) == 30 else "FAIL"))
    off = args.runtime / "runs/X_OFF_SQ"
    if (off / "Kernel_ON_Annual.csv").exists():
        off_annual, metrics = collect(off)
        fixed = pd.read_csv(args.work / "data/Annual_SQ.csv").query("case == 'INTEGRATED_SQ'")
        fixed = fixed.rename(columns={"market_consumption": "market_consumption_real",
                                      "firm_investment": "firm_investment_real"})
        current, reference = off_annual.set_index("year").align(fixed.set_index("year"), join="inner", axis=0)
        common = current.select_dtypes("number").columns.intersection(reference.select_dtypes("number").columns)
        maximum = (current[common] - reference[common]).abs().max().max()
        checks.append(("X_OFF_SQ", "work_published_annual_compatibility", maximum, 1e-8,
                       "PASS" if len(current) == 4 and maximum <= 1e-8 else "FAIL"))
        for metric, (value, tolerance) in metrics.items():
            checks.append(("X_OFF_SQ", metric, value, tolerance,
                           "PASS" if value <= tolerance else "FAIL" if pd.notna(value) else "NO_DATA"))
        off_annual.to_csv(data / "OFF_SQ_Annual.csv", index=False)
    for tag in ("PRICE_ONLY_SQ", "INIT_ONLY_SQ", "CLAUDE_COEF_N3", "F_LEDGER30", "F_LEDGER50",
                "WAGE_SMOKE", "TRADE_GOV_SMOKE"):
        run = args.runtime / "runs" / f"X_{tag}"
        if (run / "Kernel_ON_Annual.csv").exists():
            annual, metrics = collect(run)
            annual.to_csv(data / f"{tag}_Annual.csv", index=False)
            if tag in ("WAGE_SMOKE", "TRADE_GOV_SMOKE"):
                trace = read(run, "Kernel_ON_Annual").loc[2027:].filter(regex="^(PW_|EG_)")
                trace.to_csv(data / f"{tag}_Trace.csv")
                checks.append((tag, "activation_and_requested_years", len(trace), 2,
                               "PASS" if len(trace) == 2 and trace.notna().any().any() else "FAIL"))
            if tag in ("F_LEDGER30", "F_LEDGER50"):
                tables.append(annual.assign(version=tag, policy="F"))
                supply.append(supply_decomposition(read(run, "Kernel_ON_Annual").loc[2027:], tag))
                rebate = read(run, "F_Rebate_Annual")
                deferred = pd.read_csv(run / "F_Defer_Ledger.csv")
                selected = deferred.groupby("year").executed_repayment.sum().reindex(rebate.index, fill_value=0.)
                trace = rebate.reindex(columns=["repayment_scheduled", "repayment_opening_cash",
                                               "repayment_paid", "repayment_year_end_cash",
                                               "deferred_repayment_balance"]).copy()
                trace["defer_ledger_executed"] = selected
                trace["defer_minus_booked"] = selected - trace.repayment_paid
                trace.to_csv(data / f"{tag}_Redemption.csv")
                gap = trace.defer_minus_booked.abs().max()
                checks.append((tag, "defer_ledger_vs_payment", gap, 1e-8,
                               "PASS" if gap <= 1e-8 else "RULE_OPEN"))
                capped = trace.dropna(subset=["repayment_opening_cash"])
                if len(capped):
                    limits = capped.repayment_scheduled.clip(upper=capped.repayment_opening_cash)
                    max_gap = (limits - capped.repayment_paid).abs().max()
                    min_cash = (-capped.repayment_year_end_cash).clip(lower=0).max()
                    checks.append((tag, "repayment_cash_cap", max_gap, 1e-8,
                                   "PASS" if max_gap <= 1e-8 else "FAIL"))
                    checks.append((tag, "repayment_nonnegative_year_end_cash", min_cash, 1e-8,
                                   "PASS" if min_cash <= 1e-8 else "FAIL"))
                end = 2056 if tag == "F_LEDGER30" else 2075
                observed = annual.year.to_list()
                checks.append((tag, "requested_end_year", observed[-1] if observed else None, end,
                               "PASS" if observed == list(range(2027, end + 1)) else "FAIL"))
            for metric, (value, tolerance) in metrics.items():
                checks.append((tag, metric, value, tolerance,
                               "PASS" if value <= tolerance else "FAIL" if pd.notna(value) else "NO_DATA"))
    short_f = args.runtime / "runs/X_F_LEDGER30"
    long_f = args.runtime / "runs/X_F_LEDGER50"
    if all((run / "Kernel_ON_Annual.csv").exists() for run in (short_f, long_f)):
        for table in ("Kernel_ON_Annual", "Volume_Measure_Annual", "Credit_Annual",
                      "External_Finance_Annual", "Investment_Price_Annual"):
            short = read(short_f, table).loc[2027:]
            long = read(long_f, table).reindex(short.index)
            checks.append(("F_LEDGER", f"overlap_{table}", len(short), 30,
                           "PASS" if overlap_matches(short, long) and len(short) == 30 else "FAIL"))
    if supply:
        pd.concat(supply, ignore_index=True).to_csv(data / "Supply_Decomposition.csv", index=False)
    metadata = ["version", "policy", "year"]
    measures = ["real_gdp", "nominal_gdp", "consumption_real", "market_consumption_real",
                "household_income", "real_gdp_per_capita", "capacity", "utilization_pct",
                "desired_over_capacity", "executable_demand_over_capacity", "firm_investment_real", "depreciation_real",
                "operating_surplus", "credit_execution", "credit_approval", "screening_reason",
                "nfc_operating_cash", "export_claim", "price_level", "capital_price", "capital_close"]
    rows = pd.concat(tables, ignore_index=True).reindex(columns=metadata + measures)
    population = pd.read_csv(args.delivery / "config/Population.csv").set_index("year").population
    rows["real_gdp_per_capita"] = rows.real_gdp * 1e12 / rows.year.map(population)
    rows.sort_values(metadata).to_csv(data / "Annual.csv", index=False, float_format="%.12g")
    pd.DataFrame(checks, columns=["case", "check", "value", "limit_or_expected", "status"]).to_csv(
        data / "Checks.csv", index=False)
    pd.DataFrame(index, columns=["case", "filename", "bytes", "sha256", "delivery_scope"]).to_csv(data / "Raw_Index.csv", index=False)
    primary = (rows[rows.version.isin(["INT2056", "INT2075", "F_LEDGER30", "F_LEDGER50"])]
               .sort_values("version").drop_duplicates(["policy", "year"], keep="last")
               .set_index(["policy", "year"]))
    differences = []
    for version in ("OFFICIAL", "V1", "V1EXT", "BOTH", "WORK"):
        prior = rows[rows.version.eq(version)].set_index(["policy", "year"])
        columns = [c for c in measures if c != "screening_reason"]
        left, right = primary[columns].align(prior[columns], join="inner", axis=0)
        differences.append((left - right).assign(reference=version,
                                                 integrated_version=primary.version.reindex(left.index)).reset_index())
    pd.concat(differences, ignore_index=True).to_csv(data / "Annual_Differences.csv", index=False)


if __name__ == "__main__":
    main()
