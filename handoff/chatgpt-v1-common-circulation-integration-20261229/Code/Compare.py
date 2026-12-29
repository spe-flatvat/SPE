"""Build year-aligned comparisons directly from fixed and research CSV bytes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

POLICIES = ("SQ", "F", "N3")
YEARS = list(range(2026, 2056))
FOCUS = "FINAL50_GM_CP_P_"
MONETARY = {
    "nominal_gdp": ("gdp_nominal", "kernel"),
    "real_gdp": ("real_gdp_constant_price", "volume"),
    "household_income": ("HH_disposable", "kernel"),
    "nominal_hh_consumption": ("HH_consumption", "kernel"),
    "real_market_hh_consumption": ("market_volume_constant_price", "volume"),
    "real_firm_formation": ("capital_firm_real", "kernel"),
    "real_capital_close": ("capital_close", "kernel"),
    "real_capacity": ("capacity", "kernel"),
    "nfc_deposit": ("DEP_NFC", "kernel"),
    "nfc_payable": ("AP_NFC", "kernel"),
    "government_debt": ("gg_debt", "kernel"),
    "government_unpaid": ("AP_GOV", "kernel"),
    "government_market_issued": ("settled", "government"),
    "government_bank_purchase": ("fin_actual", "government"),
    "nfc_cash_operating": ("operating_cash", "funding"),
    "nfc_self_funds": ("investment_self_funds", "funding"),
    "nfc_investment_budget": ("investment_budget", "funding"),
    "nfc_maintenance_orders": ("maintenance_demand", "funding"),
    "nfc_expansion_orders": ("expansion_demand", "funding"),
    "nfc_credit_demand": ("demand_nfc", "credit"),
    "nfc_credit_approval": ("approved_nfc", "credit"),
    "nfc_credit_execution": ("executed_nfc", "credit"),
    "nfc_borrower_room": ("cap_borrower_nfc", "credit"),
    "nfc_bank_screened": ("bank_nfc_screened", "credit"),
    "nfc_bank_screen_reason": ("bank_nfc_screen_reason", "credit"),
    "nfc_prior_earnings_base": ("screening_base_nfc", "credit"),
    "nfc_current_earnings_base": ("screening_base_nfc_current_year", "credit"),
    "nfc_screening_reference": ("screening_reference", "credit"),
    "nfc_loan_balance": ("loans_nfc_close", "credit"),
    "nfc_principal_due_current": ("scheduled_nfc", "credit"),
    "nfc_principal_cash": ("principal_nfc", "credit"),
    "nfc_principal_funds": ("repayment_funds_nfc", "credit"),
    "nfc_loan_arrears": ("arrears_nfc_close", "credit"),
    "bank_capital_room": ("cap_capital", "credit"),
    "bank_liquidity_room": ("cap_liquidity", "credit"),
    "bank_screen_capital_signed": ("signed_capital_at_screen", "credit"),
    "bank_screen_liquidity_signed": ("signed_liquidity_at_screen", "credit"),
    "bank_assets": ("assets_close", "credit"),
    "bank_equity_open": ("equity_open", "credit"),
    "bank_retention_net": ("retention_for_equity", "credit"),
    "bank_provision": ("provision", "credit"),
    "bank_private_provision_close": ("loss_private_provision", "credit"),
    "bank_other_provision_close": ("loss_other_provision", "credit"),
    "bank_equity": ("equity_close", "credit"),
    "bank_capital_ratio": ("capital_ratio", "credit"),
    "bank_gov_bonds_open": ("cb_bank_bonds_open", "credit"),
    "bank_deposits": ("deposits_close", "credit"),
    "bank_reserves_proxy": ("reserves_close", "credit"),
    "bank_div_declared": ("dividends_declared", "credit"),
    "bank_div_paid": ("dividends_paid", "credit"),
    "bank_div_payable": ("dividends_payable_close", "credit"),
    "cb_interest": ("cb_interest", "credit"),
    "cb_draw": ("cb_draw", "credit"),
    "cb_need": ("cb_need", "credit"),
    "cb_reason": ("cb_reason", "credit"),
    "export_claim_close": ("closing_export_claim", "external"),
    "export_cash": ("current_export_cash", "external"),
    "export_old_cash_recovery": ("export_old_recovery", "external"),
    "row_net_worth": ("NW_ROW", "kernel"),
    "row_assets_from_fin": ("bank_close", "foreign_assets"),
}
TABLES = {
    "kernel": "Kernel_ON_Annual",
    "volume": "Volume_Measure_Annual",
    "credit": "Credit_Annual",
    "funding": "Corporate_Funding_Plan",
    "government": "Government_Market",
    "external": "External_Finance_Annual",
    "foreign_assets": "External_Annual",
}


def table(directory, name):
    file = directory / (name + ".csv")
    if not file.exists():
        return pd.DataFrame(index=pd.Index([], name="year"))
    data = pd.read_csv(file, low_memory=False)
    return data.set_index("year").sort_index()


def series(data, column):
    return data[column] if column in data else pd.Series(index=data.index, dtype=float)


def annual(directory):
    inputs = {key: table(directory, name) for key, name in TABLES.items()}
    years = inputs["kernel"].index
    assert list(years) == list(range(2026, int(max(years)) + 1)), (directory, list(years))
    data = pd.DataFrame(index=years)
    for metric, (column, source) in MONETARY.items():
        data[metric] = series(inputs[source], column)
    data.loc[2026, "real_gdp"] = inputs["kernel"].loc[2026, "real_gdp"]
    data.loc[2026, "real_market_hh_consumption"] = np.nan
    data["nfc_credit_choice_reason"] = series(
        table(directory, "Credit_Choice").query("id == 'NFC'") if (directory / "Credit_Choice.csv").exists()
        else pd.DataFrame(), "reason")
    profit_file = directory / "enterprise_profit.csv"
    if profit_file.exists():
        nfc = pd.read_csv(profit_file).query("sector == 'NFC'").set_index("year")
        for metric in ("entrepreneurial_profit", "dividend_declared", "explicit_dividend_paid", "retention_accrual"):
            data["nfc_" + metric] = nfc[metric]
    return data


def yoy(table, name):
    # Exclude the transition from the 2026 common anchor.
    values = table[name].where(table[name] > 1e-8)
    return (100 * (table[name] / values.shift() - 1)).loc[2028:]


def list_years(index):
    return "|".join(map(str, index))


def case_metrics(data):
    gdp = yoy(data, "real_gdp")
    nominal = yoy(data, "nominal_gdp")
    investment = yoy(data, "real_firm_formation")
    credit_active = data.nfc_credit_demand.gt(1e-8)
    return dict(
        years=len(data),
        real_gdp_drop_ge5_years=list_years(gdp[gdp <= -5].index),
        real_gdp_drop_ge5_late_years=list_years(gdp[gdp <= -5].loc[2040:].index),
        max_real_drop_year=int(gdp.idxmin()),
        max_real_drop_pct=gdp.min(),
        max_late_real_drop_year=int(gdp.loc[2040:].idxmin()),
        max_late_real_drop_pct=gdp.loc[2040:].min(),
        nominal_gdp_drop_ge5_years=list_years(nominal[nominal <= -5].index),
        max_nominal_drop_year=int(nominal.idxmin()),
        max_nominal_drop_pct=nominal.min(),
        firm_drop_ge20_years=list_years(investment[investment <= -20].index),
        firm_drop_ge20_late_years=list_years(investment[investment <= -20].loc[2040:].index),
        firm_zero_years=list_years(data.index[data.real_firm_formation.abs() <= 1e-8]),
        real_gdp_2055=data.loc[2055, "real_gdp"],
        nominal_gdp_2055=data.loc[2055, "nominal_gdp"],
        household_income_2055=data.loc[2055, "household_income"],
        real_gdp_sum_2027_2055=data.real_gdp.loc[2027:].sum(),
        real_market_hh_consumption_sum_2027_2055=data.real_market_hh_consumption.loc[2027:].sum(),
        firm_formation_2055=data.loc[2055, "real_firm_formation"],
        firm_formation_sum_2027_2055=data.real_firm_formation.loc[2027:].sum(),
        nfc_credit_2055=data.loc[2055, "nfc_credit_approval"],
        nfc_credit_execution_2055=data.loc[2055, "nfc_credit_execution"],
        nfc_credit_execution_sum_2027_2055=data.nfc_credit_execution.loc[2027:].sum(),
        nfc_credit_zero_given_demand_years=list_years(data.index[credit_active & data.nfc_credit_approval.le(1e-8)]),
        nfc_borrower_lt_demand_years=list_years(data.index[credit_active & data.nfc_borrower_room.lt(data.nfc_credit_demand - 1e-8)]),
        bank_capital_lt_demand_years=list_years(data.index[credit_active & data.bank_capital_room.lt(data.nfc_credit_demand - 1e-8)]),
        bank_equity_2055=data.loc[2055, "bank_equity"],
        bank_capital_ratio_min=data.bank_capital_ratio.min(),
        bank_div_paid_sum_2027_2055=data.bank_div_paid.loc[2027:].sum(),
        nfc_loan_arrears_2055=data.loc[2055, "nfc_loan_arrears"],
        bank_gov_bond_purchase_sum_2027_2055=data.government_bank_purchase.loc[2027:].sum(min_count=1),
        government_debt_2055=data.loc[2055, "government_debt"],
        government_unpaid_2055=data.loc[2055, "government_unpaid"],
        export_claim_2055=data.loc[2055, "export_claim_close"],
        cb_draw_max=data.cb_draw.max(),
    )


def verification(source, ledger):
    catalog = pd.read_csv(ledger).set_index("path")
    output = []
    for file in sorted(source.glob("*/*.csv")):
        path = "Raw/" + file.relative_to(source).as_posix()
        original = catalog.loc[path]
        payload = file.read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        assert (len(payload), digest) == (int(original["bytes"]), original["sha256"]), path
        output.append(dict(path=path, size_bytes=len(payload), sha256=digest,
                           fixed_commit=original.fixed_commit,
                           retrieval="GitHub HTTPS Git archive from fixed commit", byte_match=True))
    return pd.DataFrame(output)


def validation(directory):
    iterations = table(directory, "Iterations").reset_index()
    wedge = iterations.phase.notna() if "phase" in iterations else pd.Series(False, index=iterations.index)
    normal = iterations.loc[~wedge]
    accepted = normal.groupby("year").tail(1)
    evaluations = normal.groupby("year").iteration.max().add(iterations[wedge].groupby("year").size(), fill_value=0)
    res = accepted.residual_vector.map(lambda value: max(map(abs, json.loads(value))))
    volume = table(directory, "Volume_Measure_Annual")
    credit = table(directory, "Credit_Annual")
    k = table(directory, "Kernel_ON_Annual")
    equity = credit.equity_close - (credit.equity_open + credit.retention_for_equity - credit.provision)
    cash = credit.bank_reserve_close_residual
    schedule = series(credit, "cb_loan_close") - (series(credit, "cb_loan_open") + series(credit, "cb_draw") - series(credit, "cb_repaid"))
    credit_identity = credit.executed_nfc - k.credit_draw_nfc
    pledge = credit.get("cb_collateral_unpledged_face", pd.Series(dtype=float))
    return dict(accepted_years=len(accepted), last_year=int(accepted.year.max()),
                accepted_residual_max=res.max(), c13y_max=evaluations.max(),
                nominal_gdp_components_gap_max=volume.gdp_components_residual.abs().max(),
                bank_equity_roll_gap_max=equity.abs().max(),
                bank_reserve_roll_gap_max=cash.abs().max(),
                cb_loan_roll_gap_max=schedule.abs().max(),
                drawn_credit_book_gap_max=credit_identity.abs().max(),
                min_unpledged_bonds=pledge.min())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixed_raw", type=Path)
    parser.add_argument("custody_ledger", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--runs", type=Path)
    options = parser.parse_args()
    fixed = options.fixed_raw
    dest = options.destination
    verification(fixed, options.custody_ledger).to_csv(dest / "Fixed_Source_Verification.csv", index=False)
    baseline = {path.name: annual(path) for path in sorted(fixed.iterdir()) if path.is_dir()}
    assert len(baseline) == 30
    pd.DataFrame(dict(case=name, **case_metrics(data)) for name, data in baseline.items()).to_csv(
        dest / "All_30_Cases.csv", index=False)
    focus = {policy: baseline[FOCUS + policy] for policy in POLICIES}
    pd.concat(focus, names=["policy", "year"]).to_csv(dest / "Focus_Annual.csv")
    if options.runs is None:
        return
    comparisons = {"V1_" + policy: data for policy, data in focus.items()}
    checks = [dict(case="V1_" + policy, **validation(fixed / (FOCUS + policy))) for policy in POLICIES]
    for path in sorted(options.runs.iterdir()):
        if (path / "Kernel_ON_Annual.csv").is_file():
            name = path.name.removeprefix("X_")
            comparisons[name] = annual(path)
            checks.append(dict(case=name, **validation(path)))
    summary = pd.DataFrame(dict(case=name, **case_metrics(data)) for name, data in comparisons.items())
    summary.to_csv(dest / "Research_Summary.csv", index=False)
    pd.DataFrame(checks).to_csv(dest / "Research_Residuals.csv", index=False)
    delta = {}
    for case, frame in comparisons.items():
        if case.startswith("V1_"):
            continue
        numeric = frame.select_dtypes(include="number")
        delta[case] = numeric - focus[case.rsplit("_", 1)[1]][numeric.columns]
    pd.concat(comparisons, names=["case", "year"]).to_csv(dest / "Research_Annual.csv")
    if delta:
        pd.concat(delta, names=["case", "year"]).to_csv(dest / "Research_Annual_Delta.csv")


if __name__ == "__main__":
    main()
