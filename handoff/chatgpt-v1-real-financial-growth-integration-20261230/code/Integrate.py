"""Combine accepted fixed and resumed runs and retain paired stock-flow evidence."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

import pandas as pd

from Analyze import METRICS, extract, audit

METRICS.update({
    "export_claim_close": "輸出未収",
    "row_fx_import_received": "輸入経由の外貨還流",
    "nfc_credit_approval": "企業信用承認",
    "nfc_loan_arrears": "企業延滞",
    "real_volume": "実質供給",
    "utilization": "稼働率",
    "public_formation": "実質政府資本形成",
    "market_real_income": "市場消費価格で換算した家計所得",
    "depreciation": "実質減耗",
    "capital_open": "期首実質資本",
})
EXTRAS = {
    "External_Finance_Annual": {"export_claim_close": "closing_export_claim"},
    "ROW_Funding": {"row_fx_import_received": "row_fx_import_received"},
    "Credit_Annual": {"nfc_credit_approval": "approved_nfc", "nfc_loan_arrears": "arrears_nfc_close"},
    "Kernel_ON_Annual": {"public_formation": "capital_government_real"},
}


def from_run(folder):
    data = extract(folder)
    for file, columns in EXTRAS.items():
        table = pd.read_csv(folder / (file + ".csv")).set_index("year")
        for output, source in columns.items():
            if source in table:
                data[output] = table[source]
    data["utilization"] = data.real_volume / data.real_capacity
    data["market_real_income"] = data.income_at_market_prices
    return data.dropna(subset=["real_gdp"])


def write(frame, filename):
    frame.to_csv(filename, index=False, float_format="%.12g")


def read_paths(config):
    with config.open() as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "prior", "plus", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    dest = args.output
    paths = read_paths(args.runs)
    accepted = {}
    fixed = pd.read_csv(args.prior)
    for case, table in fixed.groupby("case"):
        if case.startswith(("V1_", "V1EXT_", "JOIN_")):
            accepted[case] = table.set_index("year").drop(columns="case")
    prior_plus = pd.read_csv(args.plus / "Annual.csv")
    for case in ("CONTROL_SQ", "SHORT_STOCK_SQ"):
        accepted["PLUS_" + case] = prior_plus.loc[prior_plus.case.eq(case)].set_index("year").drop(columns="case")
    checks, index, funding, accounts, status = [], [], [], [], []
    for spec in paths:
        case = spec["case"]
        folder = Path(spec["run_path"])
        terminal = folder.parent.parent / "logs" / (folder.name + ".log")
        log = terminal.read_text(errors="replace") if terminal.is_file() else ""
        exited = re.search(r"exit=(\d+)", log)
        record = dict(case=case, expected_last_year=int(spec["end"]), reference=spec["reference"],
                      source=spec["source"], config=spec["config"],
                      exit_code=int(exited[1]) if exited else None, included=False)
        if not exited or exited[1] != "0" or not (folder / "Kernel_ON_Annual.csv").is_file():
            status.append(record)
            continue
        data = from_run(folder)
        result = audit(folder, data, float(spec["stock"]))
        result["case"] = case
        result["coverage_pass"] = list(data.index) == list(range(2026, int(spec["end"]) + 1)) and result["last_year"] == int(spec["end"])
        result["identity_pass"] = all(pd.notna(result[k]) and result[k] <= 1e-8 for k in
            ("accepted_residual_max", "capital_roll_max", "capital_carry_max", "nominal_identity_max"))
        for file in sorted(folder.glob("*.csv")):
            raw = file.read_bytes()
            index.append(dict(case=case, source=spec["source"], run=folder.name, path=file.name,
                              bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        record.update(included=result["coverage_pass"] and result["identity_pass"])
        status.append(record)
        checks.append(result)
        if not record["included"]:
            continue
        if case in accepted and case.startswith("JOIN_"):
            # Preserve fixed publication values and add only fields absent from it.
            data = data.combine_first(accepted[case])
        accepted[case] = data
        if case in ("JOIN_SQ", "RC30_SQ", "RC50_SQ") or "ORDER" in case or "INCOME" in case or "ROUTED" in case:
            fiscal = pd.read_csv(folder / "Kernel_ON_Fiscal.csv")
            central = fiscal.loc[fiscal.year.eq(2035) & fiscal.scope.eq("CENTRAL")].iloc[0]
            market = pd.read_csv(folder / "Government_Market.csv").set_index("year").loc[2035]
            funding.append(dict(case=case, **{name: central.get(name) for name in
                ("primary_expenditure", "primary_revenue", "asset_drawdown", "net_issuance", "debt_close", "arrears_financing", "uncovered_need")},
                **{f"market_{name}": market.get(name) for name in
                ("settled", "fin_actual", "hh_actual", "nfc_actual", "ins_actual", "unraised")}))
            ledger = pd.read_csv(folder / "ledger.csv")
            sample = ledger[ledger.year.isin((2035, 2036, 2040, 2045))]
            accounts.append(sample.groupby(["year", "payer", "payee", "item"], as_index=False)[["accrued", "paid"]].sum().assign(case=case))
    annual = pd.concat({case: data.reindex(columns=METRICS) for case, data in accepted.items()},
                       names=["case", "year"]).reset_index()
    write(annual, dest / "Annual.csv")
    write(pd.DataFrame(checks), dest / "Run_Checks.csv")
    write(pd.DataFrame(status), dest / "Run_Status.csv")
    write(pd.DataFrame(index), dest / "Raw_Index.csv")
    contrasts, bridges = [], []
    for spec in paths:
        case, ref = spec["case"], spec["reference"]
        if not any(row["case"] == case and row["included"] for row in status) or ref not in accepted:
            continue
        left, right = accepted[case].align(accepted[ref], axis=0, join="inner")
        delta = left.reindex(columns=METRICS) - right.reindex(columns=METRICS)
        contrasts.append(delta.reset_index().assign(case=case, reference=ref))
        columns = ["capital_open", "real_capital_close", "formation", "depreciation", "damage", "repair"]
        pair = left.reindex(columns=columns) - right.reindex(columns=columns)
        pair["capital_roll_gap"] = pair.real_capital_close - pair.capital_open - pair.formation + pair.depreciation + pair.damage - pair.repair
        pair["stock_probe"] = 0.
        pair.loc[2035, "stock_probe"] = float(spec["stock"])
        pair["capital_carry_gap"] = pair.capital_open - pair.real_capital_close.shift() - pair.stock_probe
        bridges.append(pair.reset_index().assign(case=case, reference=ref))
    period = []
    for policy in ("SQ", "F", "N3"):
        short, long = "RC30_" + policy, "RC50_" + policy
        if short not in accepted or long not in accepted:
            continue
        for key in METRICS:
            difference = accepted[short].loc[:2055, key] - accepted[long].loc[:2055, key]
            period.append(dict(policy=policy, metric=key, compared_years=difference.count(),
                               max_abs_difference=difference.abs().max()))
    if period:
        write(pd.DataFrame(period), dest / "Period_Check.csv")
    if contrasts:
        differences = pd.concat(contrasts, ignore_index=True)
        write(differences, dest / "Annual_Differences.csv")
        write(differences[differences.year.isin((2034, 2035, 2036, 2040, 2045, 2055, 2075))], dest / "Response.csv")
    if bridges:
        write(pd.concat(bridges, ignore_index=True), dest / "Capital_Bridge.csv")
    if funding:
        amounts = pd.DataFrame(funding).set_index("case")
        write(amounts.reset_index(), dest / "Funding_2035.csv")
        funding_deltas = []
        for spec in paths:
            case, ref = spec["case"], spec["reference"]
            if case in amounts.index and ref in amounts.index:
                funding_deltas.append(dict(case=case, reference=ref, **(amounts.loc[case] - amounts.loc[ref]).to_dict()))
        write(pd.DataFrame(funding_deltas), dest / "Funding_Delta_2035.csv")
    if accounts:
        ledger = pd.concat(accounts, ignore_index=True)
        write(ledger, dest / "Cash_Routes.csv")
        paired = []
        for spec in paths:
            case, ref = spec["case"], spec["reference"]
            if case not in set(ledger.case) or ref not in set(ledger.case):
                continue
            keys = ["year", "payer", "payee", "item"]
            lhs = ledger.loc[ledger.case.eq(case)].set_index(keys)[["accrued", "paid"]]
            rhs = ledger.loc[ledger.case.eq(ref)].set_index(keys)[["accrued", "paid"]]
            paired.append(lhs.subtract(rhs, fill_value=0).reset_index().assign(case=case, reference=ref))
        if paired:
            write(pd.concat(paired, ignore_index=True), dest / "Cash_Route_Differences.csv")
    template = (dest / "code" / "Comparison.template.html").read_text()
    compact = annual.round(8).to_json(orient="values", force_ascii=False)
    (dest / "Comparison.html").write_text(template.replace("__METRICS__", json.dumps(METRICS, ensure_ascii=False))
                                      .replace("__DATA__", compact))


if __name__ == "__main__":
    main()
