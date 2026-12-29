"""Assemble fixed and new annual series and check stock/flow identities."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd
from Compare import annual, table, verification, validation

METRICS = {
    "real_gdp": "実質GDP", "nominal_gdp": "名目GDP", "household_income": "家計可処分所得",
    "real_market_hh_consumption": "実質市場消費", "real_firm_formation": "企業実質投資",
    "export_claim_close": "輸出未収", "government_unpaid": "政府未払",
    "nfc_loan_arrears": "企業融資延滞", "bank_equity": "銀行自己資本",
    "bank_reserves_proxy": "銀行準備代理", "bank_div_payable": "銀行未払配当",
    "nfc_credit_approval": "企業信用承認", "nfc_refinanced": "企業借換え",
    "nfc_nonperforming_total": "延滞・条件変更元本合計",
    "bank_div_declared": "銀行配当宣言",
    "foreign_assets_bought": "対外資産取得", "export_old_cash_recovery": "過年度輸出現金回収",
}

def enrich(directory):
    result = annual(directory)
    credit = table(directory, "Credit_Annual")
    row = table(directory, "ROW_Funding")
    result["nfc_refinanced"] = credit.get("refi_nfc")
    result["nfc_rescheduled_not_due"] = credit.get("rescheduled_not_due_nfc")
    result["nfc_nonperforming_total"] = credit.arrears_nfc_close + credit.get("rescheduled_not_due_nfc", 0.)
    result["new_arrears"] = credit.get("new_arrears")
    result["row_bond_face"] = row.get("row_bond_face")
    result["row_reinvested"] = row.get("reinvested")
    result["row_coupon_cash"] = row.get("coupon_paid")
    result["row_fin_order"] = row.get("fin_bid")
    result["row_hh_order"] = row.get("hh_bid")
    result["row_hh_demand"] = row.get("hh_demand_prior")
    result["row_fin_acquisition"] = row.get("fin_issue")
    result["row_nfc_acquisition"] = row.get("nfc_issue")
    result["row_hh_acquisition"] = row.get("hh_issue")
    result["row_nfc_cash"] = row.get("nfc_cash_credit")
    result["foreign_assets_bought"] = row.get("issue")
    result["foreign_asset_limit"] = row.get("fa_limit")
    result["nfc_credit_signed_operating"] = credit.get("signed_operating_cash")
    result["bank_div_decl_cap"] = table(directory, "Research_Div_Rule").get("declaration_cap")
    result["external_bid"] = row.get("bid")
    return result

def check(directory):
    result = validation(directory)
    accepted = table(directory, "Kernel_ON_Annual").index
    iterations = table(directory, "Iterations").reset_index()
    wedge = iterations.phase.notna() if "phase" in iterations else pd.Series(False, index=iterations.index)
    normal = iterations.loc[~wedge]
    terminal = normal[normal.year.isin(accepted)].groupby("year").tail(1)
    result.update(accepted_years=len(terminal), last_year=int(accepted.max()),
                  last_attempted_year=int(iterations.year.max()),
                  accepted_residual_max=terminal.residual_vector.map(
                      lambda v: max(map(abs,json.loads(v)))).max())
    if iterations.year.max() > accepted.max():
        result["rejected_terminal_vector_max"] = max(map(abs,json.loads(normal.iloc[-1].residual_vector)))
    credit = table(directory, "Credit_Annual")
    r = table(directory, "ROW_Funding")
    if {"hh_issue", "nfc_issue", "fin_issue", "issue"}.issubset(r):
        result["foreign_holder_issue_gap_max"] = (r.hh_issue + r.nfc_issue + r.fin_issue - r.issue).abs().max()
        columns = [(h + "_issue", h + "_free") for h in ("hh", "nfc", "fin")]
        if all(a in r and b in r for a,b in columns):
            result["issue_above_own_cash_max"] = max((r[a] - r[b]).clip(lower=0.).max() for a,b in columns)
    claims = table(directory, "External_Finance_Annual")
    claim_gap = (claims.closing_export_claim - claims.opening_export_claim - claims.export_new_unpaid
                 + claims.export_old_recovery + claims.export_assigned_face + r.issue)
    result["export_claim_roll_gap_max"] = claim_gap.abs().max()
    result["row_settlement_cash_gap_max"] = (r.row_cash_receipt - r.nfc_issue - r.nfc_cash_credit).abs().max()
    bonds = table(directory, "ROW_Bonds")
    annual_bonds = bonds.groupby(level=0)[["opening", "issue", "principal_paid", "closing"]].sum()
    gap = annual_bonds.closing - annual_bonds.opening - annual_bonds.issue + annual_bonds.principal_paid
    result["row_bond_roll_gap_max"] = (gap - r.reinvested).abs().max()
    after = r[["hh_issue", "nfc_issue", "fin_issue"]].sum(axis=1)
    result["row_volume_over_order_max"] = (after - r.fa_limit).clip(lower=0.).max()
    flow = credit.dividends_payable_close - (
        credit.dividends_payable_close.shift().fillna(0.) + credit.dividends_declared - credit.dividends_paid)
    result["dividend_roll_gap_max"] = flow.abs().max()
    cohorts = table(directory, "Credit_Cohorts")
    if "borrower" in cohorts:
        balances = cohorts.query("borrower == 'NFC'").groupby(level=0)[["normal", "overdue"]].sum().sum(axis=1)
        booked = (credit.normal_nfc_close + credit.arrears_nfc_close).dropna()
        result["nfc_cohort_balance_gap_max"] = (balances.reindex(booked.index, fill_value=0.) - booked).abs().max()
    result["minimum_equity"] = credit.equity_close.min()
    return result

def main():
    args = argparse.ArgumentParser(description=__doc__)
    for name in ("fixed", "ledger", "claude", "runtime", "output"):
        args.add_argument(name, type=Path)
    o = args.parse_args()
    verification(o.fixed, o.ledger).to_csv(o.output / "Fixed_Source_Verification.csv", index=False)
    data, checks, raw = {}, [], []
    for pol in ("SQ", "F", "N3"):
        path = o.fixed / ("FINAL50_GM_CP_P_" + pol)
        data["V1_" + pol] = enrich(path)
        checks.append(dict(case="V1_" + pol, **check(path)))
    for folder in sorted(o.runtime.glob("X_*")):
        for file in sorted(list(folder.glob("*.csv")) + list((folder / "job/staged").glob("*/Execution.log"))):
            b = file.read_bytes()
            raw.append((file.relative_to(o.runtime).as_posix(), len(b), hashlib.sha256(b).hexdigest()))
        if not (folder / "Kernel_ON_Annual.csv").is_file():
            continue
        name = folder.name.removeprefix("X_")
        data[name] = enrich(folder)
        checks.append(dict(case=name, **check(folder)))
    claude = pd.read_csv(o.claude)
    for name, frame in claude.groupby("case"):
        if name.startswith(("CA_", "L50_")):
            data["Claude_" + name] = frame.drop(columns="case").set_index("year")
    all_rows = pd.concat(data, names=["case", "year"]).reset_index()
    all_rows.to_csv(o.output / "Annual.csv", index=False)
    pd.DataFrame(checks).to_csv(o.output / "Checks.csv", index=False)
    pd.DataFrame(raw, columns=["path", "bytes", "sha256"]).to_csv(o.output / "Raw_Manifest.csv", index=False)
    summary = []
    for name, frame in data.items():
        credit = frame["nfc_credit_approval"]
        active = frame["nfc_credit_demand"] > 1e-8
        stop = list(frame.index[active & (credit <= 1e-8)])
        resumes = [int(y) for y in frame.index if y - 1 in stop and credit.loc[y] > 1e-8]
        for year in (2055, 2065, 2075):
            if year in frame.index:
                row = frame.loc[year].reindex(list(METRICS)).to_dict()
                summary.append(dict(case=name, year=year, first_stop=stop[0] if stop else None,
                                    restart_years="|".join(map(str,resumes)), **row))
    pd.DataFrame(summary).to_csv(o.output / "Summary.csv", index=False)
    paired = []
    for policy in ("SQ", "F", "N3"):
        for variant, reference in (("FIX", "V1"), ("ROW", "FIX"), ("BANK", "FIX"), ("JOIN", "FIX"), ("JOIN50", "JOIN")):
            one, two = variant + "_" + policy, reference + "_" + policy
            if one in data and two in data:
                diff = data[one].select_dtypes("number").subtract(data[two].select_dtypes("number")).loc[2026:2055]
                paired.extend(dict(variant=variant, control=reference, policy=policy, year=int(year), **record)
                              for year, record in diff.iterrows())
    pd.DataFrame(paired).to_csv(o.output / "Annual_Differences.csv", index=False)
    chart = all_rows.reindex(columns=["case","year",*METRICS]).round(5)
    template = Path(__file__).with_name("Chart.html").read_text()
    chart_json = chart.to_json(orient="records", force_ascii=False)
    (o.output / "Comparison.html").write_text(template.replace("__POINTS__",chart_json).replace("__METRICS__",json.dumps(METRICS,ensure_ascii=False)))

if __name__ == "__main__":
    main()
