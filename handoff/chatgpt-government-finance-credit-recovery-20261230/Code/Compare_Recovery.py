"""Annual comparisons and custody ledger from accepted native output."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd

from Compare import table
from Results import METRICS, check, enrich

runs, work, claude, output = map(Path, sys.argv[1:])
series, checks = [], []
metrics = dict(METRICS, **{
    "hh_cash_current": "家計当期営業現金", "hh_cash_old": "家計旧債務現金",
    "gov_hh_bond_close": "家計国債保有", "gov_nfc_bond_close": "企業国債保有",
    "gov_fin_bond_close": "金融国債保有", "row_yen_cash": "ROW円預金",
    "government_market_issued": "国債約定", "government_offer": "国債提示",
    "government_hh_order": "家計国債注文", "government_nfc_order": "企業国債注文",
    "government_unraised": "政府未調達", "government_paid_to_nfc": "政府から企業への当期現金",
    "government_open_to_nfc": "政府の対企業期首未払", "government_close_to_nfc": "政府の対企業期末未払",
    "government_old_paid_to_nfc": "政府の対企業旧債務履行", "government_tax": "政府税収",
    "row_fx_cash_close": "ROW外貨支払枠期末", "fx_face": "銀行外貨資産",
    "fx_converted": "外貨換金", "nfc_writeoff": "企業融資償却",
    "bank_equity_after_writeoff": "償却後銀行自己資本", "nfc_arrears_after_writeoff": "償却後企業融資延滞",
    "nfc_cash_operating": "企業営業現金", "nfc_credit_demand": "企業信用需要",
})
baseline = pd.read_csv(work / "Annual.csv")
baseline = baseline[baseline.case.str.startswith(("V1_", "JOIN50_", "Claude_L50_"))].copy()
baseline["case"] = (baseline.case.str.replace("JOIN50_", "WORK_", regex=False)
                    .str.replace("Claude_L50_", "OLD_EXT_", regex=False))
series.append(baseline)
case_root = claude / "raw/crx2/runs"
candidates = [(f"CLAUDE_{p}", case_root / f"X_ALL75_{p}") for p in ("SQ", "F", "N3")]
candidates.extend((path.name.removeprefix("X_"), path) for path in sorted(runs.glob("X_GFCR_*")))
summary = []
solver_years = []
with (output / "Raw_Manifest.csv").open("w", newline="") as stream:
    out = csv.writer(stream)
    out.writerow(("path", "bytes", "sha256"))
    for path in sorted(runs.glob("X_GFCR_*/*.csv")):
        with path.open("rb") as original:
            digest = hashlib.file_digest(original, "sha256").hexdigest()
        out.writerow((path.relative_to(runs).as_posix(), path.stat().st_size, digest))
for name, path in candidates:
    if not (path / "Kernel_ON_Annual.csv").is_file():
        continue
    annual = enrich(path).copy()
    row = table(path, "ROW_Funding")
    gov = table(path, "Government_Market")
    kernel = table(path, "Kernel_ON_Annual")
    annual["hh_cash_current"] = kernel.get("HH_native_cash_current")
    annual["hh_cash_old"] = kernel.get("HH_native_cash_old")
    annual["row_yen_cash"] = table(path, "Cash_Annual").get("dep_ROW")
    debt = table(path, "Debt_Roll_Annual")
    if not debt.empty:
        for holder in ("HH", "NFC", "FIN"):
            annual["gov_" + holder.lower() + "_bond_close"] = debt.loc[debt.holder.eq(holder), "close"]

    claims = table(path, "Claim_Roll")
    gov_nfc = claims.loc[(claims.debtor == "GOV") & (claims.holder == "NFC")]
    sums = gov_nfc[["open", "repaid", "close"]].groupby(level=0).sum()
    cash = table(path, "ledger")
    fiscal = table(path, "Kernel_ON_Fiscal")
    annual["government_tax"] = fiscal.loc[fiscal.scope.eq("GENERAL_GOVERNMENT"), "tax"]
    for target, column in (("offer","offer"),("hh_order","hh_order"),("nfc_order","nfc_order"),("unraised","unraised")):
        annual["government_" + target] = gov.get(column)
    annual["government_open_to_nfc"] = sums.open
    annual["government_old_paid_to_nfc"] = sums.repaid
    annual["government_close_to_nfc"] = sums.close
    if {"payer", "payee", "paid"}.issubset(cash.columns):
        paid = cash.loc[cash["payer"].eq("GOV") & cash["payee"].eq("NFC")]
        annual["government_paid_to_nfc"] = paid.groupby(level=0)["paid"].sum()
    for column in ("fx_face","fx_converted","row_fx_cash_open","row_fx_cash_close"):
        annual[column] = row.get(column)
    credit = table(path, "Credit_Annual")
    annual["nfc_writeoff"] = credit.get("research_writeoff_nfc")
    writeoff = credit.get("research_writeoff_nfc", pd.Series(0., index=credit.index)).fillna(0.)
    annual["bank_equity_after_writeoff"] = credit.equity_close - writeoff
    annual["nfc_arrears_after_writeoff"] = credit.arrears_nfc_close - writeoff
    result = check(path)
    iteration = table(path, "Iterations")
    if not iteration.empty:
        wedge = iteration.phase.notna() if "phase" in iteration else pd.Series(False, index=iteration.index)
        ordinary = iteration.loc[~wedge].groupby(level=0).iteration.max()
        extra = iteration.loc[wedge].groupby(level=0).size()
        for year, evaluations in ordinary.add(extra, fill_value=0).items():
            solver_years.append(dict(case=name, year=year, evaluation_count=int(evaluations),
                                     ordinary_count=int(ordinary.get(year, 0)),
                                     accepted=year in annual.index))
    adjusted_equity = credit.equity_close - writeoff
    result["bank_equity_next_open_gap"] = (credit.equity_open.shift(-1) - adjusted_equity).abs().max()
    written = writeoff.gt(1e-9)
    result["writeoff_max"] = writeoff.max()
    result["writeoff_equity_after_min"] = adjusted_equity.loc[written].min()
    bank = table(path, "Bank_Income_Annual")
    k_min = (credit.equity_close - bank.capital_headroom_close) / credit.assets_close
    required_after = (credit.assets_close - writeoff) * k_min * (1 + 2.5 / 4.5)
    result["writeoff_capital_buffer_deficit"] = (required_after - adjusted_equity).loc[written].clip(lower=0.).max()
    if "fx_converted_exports" in row:
        ext = table(path, "External_Finance_Annual")
        gap = (ext.closing_export_claim-ext.opening_export_claim-ext.export_new_unpaid
               +ext.export_old_recovery+ext.export_assigned_face+row.issue+row.fx_converted_exports)
        result["export_claim_roll_gap_max"] = gap.abs().max()
    result["government_placement_gap"] = (gov.offer - gov.settled - gov.unabsorbed).abs().max()
    result["government_to_nfc_claim_gap"] = gov_nfc.residual.abs().max()
    result["row_foreign_cash_gap"] = row.get("row_fx_cash_gap", pd.Series(dtype=float)).abs().max()
    result["row_foreign_cash_carry_gap"] = (
        row.row_fx_cash_open.iloc[1:] - row.row_fx_cash_close.shift().iloc[1:]
    ).abs().max() if "row_fx_cash_close" in row else None
    checks.append(dict(case=name, **result))
    series.append(annual.assign(case=name).reset_index())
all_rows = pd.concat(series, ignore_index=True)
all_rows.to_csv(output / "Annual.csv", index=False)
pd.DataFrame(solver_years).to_csv(output / "Solver_Annual.csv", index=False)
pd.DataFrame(checks).to_csv(output / "Checks.csv", index=False)
differences=[]
for name, case in all_rows.groupby("case"):
    case = case.set_index("year").sort_index()
    pol = name.rsplit("_", 1)[1]
    control = all_rows.loc[all_rows.case.eq("WORK_" + pol)].set_index("year")
    if name.startswith("GFCR_"):
        numeric = case.select_dtypes("number").columns.intersection(control.select_dtypes("number").columns)
        years = case.index.intersection(control.index)
        differences.append((case.loc[years, numeric]-control.loc[years, numeric]).assign(case=name).reset_index())
    demand = case.nfc_credit_demand
    approved = case.nfc_credit_approval
    stop = (demand > 1e-8) & (approved <= 1e-8)
    partial = (approved > 1e-8) & (approved < demand - 1e-8)
    resumes = case.index[stop.shift(fill_value=False) & (approved > 1e-8)]
    reason = case.get("nfc_bank_screen_reason", pd.Series(dtype=str))
    numeric_metrics = [key for key in metrics if key in case.columns]
    for year in sorted({2055, 2065, case.index.max()}.intersection(case.index)):
        summary.append(dict(case=name, year=year, first_stop=int(stop.idxmax()) if stop.any() else None,
                            first_stop_reason=reason.get(stop.idxmax()) if stop.any() else None,
                            stop_years=int(stop.sum()), first_partial=int(partial.idxmax()) if partial.any() else None,
                            resumes="|".join(map(str, resumes)), **case.loc[year, numeric_metrics].to_dict()))
pd.DataFrame(summary).to_csv(output / "Summary.csv", index=False)
if differences:
    pd.concat(differences, ignore_index=True).to_csv(output / "Annual_Differences.csv", index=False)
arms = ("V1", "OLD_EXT", "WORK", "CLAUDE", "GFCR_BASE75", "GFCR_JOIN55",
        "GFCR_JOIN75", "GFCR_SAFE75", "GFCR_GOV75", "GFCR_FX75", "GFCR_REC75")
plotted = all_rows.case.str.rsplit("_", n=1).str[0].isin(arms)
plotted &= ~((all_rows.year <= 2055) & all_rows.case.str.startswith("OLD_EXT_"))
chart = all_rows.loc[plotted].reindex(columns=["case", "year", *metrics]).round(3)
template = Path(__file__).with_name("Chart.html").read_text()
(output / "Comparison.html").write_text(
    template.replace("__COLUMNS__", json.dumps(list(chart.columns)))
            .replace("__POINTS__", chart.to_json(orient="values", force_ascii=False))
            .replace("__METRICS__", json.dumps(metrics, ensure_ascii=False)))
