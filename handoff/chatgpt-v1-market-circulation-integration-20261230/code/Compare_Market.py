"""Read fixed comparisons and research outputs, verify accounts, and build a standalone chart."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import pandas as pd

p = argparse.ArgumentParser(description=__doc__)
for name in ("work", "safe", "claude", "runtime", "destination"):
    p.add_argument(name, type=Path)
args = p.parse_args()
sys.path.insert(0, str(args.work / "Code"))
from Results import check, enrich, table

dest = args.destination
policies = ("SQ", "F", "N3")
variants = ("JOIN", "JOIN30", "LIQ", "FX")
names = dict(V1="正式V1", V1EXT="旧V1研究延長", SAFE="先行Work SAFE", CLAUDE="先行Claude",
             JOIN="今回統合50年", JOIN30="今回統合30年", LIQ="資金化制約のみ", FX="外貨資産条件のみ")
metrics = {
    "nominal_gdp": "名目GDP", "real_gdp": "実質GDP", "household_income": "家計発生可処分所得",
    "real_market_hh_consumption": "実質市場消費", "real_firm_formation": "実質企業投資",
    "real_capacity": "実質生産能力", "real_capital_close": "実質資本ストック",
    "capital_depreciation": "実質資本減耗", "real_desired": "実質需要",
    "capital_damage": "災害による資本毀損", "capital_repair": "災害資本復旧",
    "capacity_use_pct": "生産能力に対する実質供給（%）",
    "government_internal_transfer_unpaid": "政府・社会保障基金間の移転未払",
    "government_unpaid_ex_internal": "政府未払（識別済み内部移転控除）",
    "government_unpaid": "政府未払（非連結）", "government_debt": "一般政府債務",
    "government_market_issued": "市場発行実行", "government_bank_purchase": "金融部門の国債取得",
    "bank_gov_bonds_open": "銀行国債期首残高", "hh_bonds_close": "家計国債期末残高",
    "nfc_bonds_close": "企業国債期末残高", "fin_bonds_close": "金融部門国債期末残高",
    "gov_bond_liability": "国債台帳上の政府債務", "gov_effective_coupon_pct": "中央・地方の発生利息／期首債務（%）",
    "export_claim_close": "輸出未収", "export_new_unpaid": "当年発生輸出未収",
    "opening_export_claim": "輸出未収期首", "export_assigned_face": "輸出債権譲渡額",
    "fx_converted_exports": "輸出債権の外貨換金額",
    "export_old_cash_recovery": "過年度輸出の現金回収", "foreign_assets_bought": "円建て対外資産購入",
    "export_cash": "当年輸出の現金受取",
    "export_prior_claim_close": "過年度発生輸出未収", "export_unknown_origin": "発生年不明の輸出未収",
    "fx_face": "銀行外貨債権", "fx_converted": "外貨決済実行",
    "fx_coupon_paid": "外貨債権の利払い", "fx_principal_paid": "外貨債権の元本支払い",
    "fx_principal_overdue": "外貨債権の満期超過元本", "row_fx_cash_close": "海外外貨現金",
    "nfc_loan_arrears": "企業貸出延滞", "nfc_cash_operating": "企業営業資金収支",
    "nfc_principal_cash": "企業元本返済", "nfc_refinanced": "企業借換",
    "research_writeoff_nfc": "企業延滞償却", "research_bank_issue": "銀行増資",
    "bank_equity": "銀行自己資本（年末調整前）", "bank_equity_post_adjustment": "銀行自己資本（年末調整後）",
    "nfc_arrears_post_adjustment": "企業延滞（償却後）", "bank_reserves_proxy": "銀行準備預金代理",
    "bank_screen_liquidity_signed": "銀行流動性審査の余力",
    "bank_bonds_eligible_face": "銀行HQLA適格額面", "bank_bonds_liquid_at_screen": "審査上の資金化可能額",
    "nfc_credit_demand": "企業信用需要", "nfc_credit_approval": "企業信用承認",
    "nfc_credit_execution": "企業貸出実行",
}


def write(frame, name, **kwargs):
    frame.to_csv(dest / name, index=False, float_format="%.12g", **kwargs)


def annual_run(path):
    data = enrich(path).copy()
    for name, cols in [
        ("ROW_Funding", ("fx_face", "fx_converted", "row_fx_cash_close", "fx_converted_exports")),
        ("Credit_Annual", ("bank_bonds_eligible_face", "bank_bonds_liquid_at_screen",
                           "research_writeoff_nfc", "research_bank_issue")),
        ("External_Finance_Annual", ("export_new_unpaid", "opening_export_claim", "export_assigned_face")),
    ]:
        source = table(path, name)
        for key in cols:
            data[key] = source.get(key)
    data["bank_equity_post_adjustment"] = data.bank_equity + data.research_bank_issue - data.research_writeoff_nfc
    data["nfc_arrears_post_adjustment"] = data.nfc_loan_arrears - data.research_writeoff_nfc
    bonds = table(path, "ROW_Bonds")
    fx = bonds.query("currency == 'FX'")
    for key in ("coupon_paid", "principal_paid", "principal_overdue"):
        data["fx_" + key] = fx[key].groupby(level=0).sum().reindex(data.index, fill_value=0)
    debt = table(path, "Debt_Roll_Annual")
    for holder in ("HH", "NFC", "FIN"):
        data[f"{holder.lower()}_bonds_close"] = debt.loc[debt.holder.eq(holder), "close"]
    data["gov_bond_liability"] = debt.loc[debt.holder.eq("TOTAL"), "gov_liability_close"]
    fiscal = table(path, "Kernel_ON_Fiscal")
    if {"scope", "interest_paid", "debt_close"}.issubset(fiscal):
        sectors = fiscal[fiscal.scope.isin(("CENTRAL", "LOCAL"))]
        book = sectors[["interest_paid", "debt_close"]].groupby(level=0).sum()
        data["gov_effective_coupon_pct"] = 100 * book.interest_paid / book.debt_close.shift().replace(0, float("nan"))
    kernel = table(path, "Kernel_ON_Annual")
    risk = table(path, "Risk_Events")
    data["capital_damage"] = risk.applied_damage_real
    data["capital_repair"] = risk.applied_repair_real
    data["capital_depreciation"] = kernel.get("depreciation_real")
    data["real_desired"] = kernel.get("desired_real")
    if {"real_volume", "capacity"}.issubset(kernel):
        data["capacity_use_pct"] = 100 * kernel.real_volume / kernel.capacity.replace(0, float("nan"))
    claim = table(path, "Claim_Roll")
    if {"debtor", "item", "origin", "close"}.issubset(claim):
        exports = claim.loc[claim.debtor.eq("ROW") & claim.item.eq("exports")]
        origin = pd.to_numeric(exports.origin, errors="coerce")
        for key, selection in [
            ("export_prior_claim_close", origin.lt(exports.index)),
            ("export_unknown_origin", origin.isna()),
        ]:
            data[key] = exports.loc[selection, "close"].groupby(level=0).sum().reindex(data.index, fill_value=0)
        transfer = claim.loc[claim.debtor.eq("GOV") & claim.holder.str.startswith("SS_", na=False)
                             & claim.item.eq("gov_to_ss_transfer")]
        data["government_internal_transfer_unpaid"] = transfer.close.groupby(level=0).sum().reindex(data.index, fill_value=0)
        data["government_unpaid_ex_internal"] = data.government_unpaid - data.government_internal_transfer_unpaid
    return data


def audit(path, last):
    result = check(path)
    claims = table(path, "External_Finance_Annual")
    row = table(path, "ROW_Funding")
    gap = (claims.closing_export_claim - claims.opening_export_claim - claims.export_new_unpaid
           + claims.export_old_recovery + claims.export_assigned_face + row.issue
           + row.fx_converted_exports)
    result["export_claim_roll_gap_max"] = gap.abs().max()
    credit = table(path, "Credit_Annual")
    post_close = credit.equity_close + credit.get("research_bank_issue", 0) - credit.get("research_writeoff_nfc", 0)
    result["equity_next_open_gap_max"] = (post_close - credit.equity_open.shift(-1)).loc[2027:].abs().max()
    kernel = table(path, "Kernel_ON_Annual")
    risk = table(path, "Risk_Events")
    result["capital_roll_gap_max"] = (
        kernel.capital_close - kernel.capital_open + kernel.depreciation_real - kernel.formation_real
        + risk.applied_damage_real - risk.applied_repair_real
    ).abs().max()
    result["foreign_cash_gap_max"] = (
        row.row_fx_cash_open - row.row_fx_cash_paid + row.row_fx_import_received - row.row_fx_cash_close
    ).abs().max()
    result["foreign_cash_next_open_gap_max"] = (row.row_fx_cash_close - row.row_fx_cash_open.shift(-1)).abs().max()
    hqla_share = 1.0 if path.name.startswith("X_MC_FX_") else .5
    result["hqla_realization_gap_max"] = (
        credit.bank_bonds_liquid_at_screen - hqla_share * credit.bank_bonds_eligible_face
    ).abs().max()
    fx = table(path, "ROW_Bonds").query("currency == 'FX'")
    result["fx_principal_roll_gap_max"] = (fx.closing - fx.opening - fx.issue + fx.principal_paid).abs().max()
    result["fx_coupon_roll_gap_max"] = (
        fx.coupon_arrears_close - fx.coupon_arrears_open - fx.coupon_accrued + fx.coupon_paid
    ).abs().max()
    result["fx_cohort_to_stock_gap_max"] = (
        fx.closing.groupby(level=0).sum() - row.fx_face
    ).abs().max()
    iterations = table(path, "Iterations")
    result["evaluations_total"] = len(iterations)
    result["evaluations_max_year"] = iterations.groupby(level=0).size().max()
    result["coverage_pass"] = result["last_year"] == last and result["accepted_years"] == last - 2026
    result["accounting_pass"] = all(pd.notna(value) and abs(value) <= 1e-8
                                    for key, value in result.items() if key.endswith("_gap_max"))
    result["solver_pass"] = pd.notna(result["accepted_residual_max"]) and result["accepted_residual_max"] <= 1e-8
    return result


reference = pd.read_csv(args.claude / "data/Annual.csv")
reference_flows = pd.read_csv(args.claude / "data/External_Flows.csv").rename(columns={
    "issue": "foreign_assets_bought", "export_old_recovery": "export_old_cash_recovery",
    "current_export_cash": "export_cash",
})
work = pd.read_csv(args.work / "Annual.csv")
data, checks, raw, status, periods = {}, [], [], [], []
for policy in policies:
    fixed = work[work.case == f"V1_{policy}"].set_index("year")
    extension = work[work.case == f"Claude_L50_{policy}"].set_index("year")
    data[f"V1_{policy}"] = fixed
    data[f"V1EXT_{policy}"] = extension.loc[2055:]
    safe = pd.concat([pd.read_csv(args.safe / f"Annual_{policy}_{span}.csv")
                      for span in ("2026_2055", "2056_2075")]).set_index("year")
    safe = safe.loc[safe.case.eq(f"GFCR_SAFE75_{policy}")].sort_index()
    safe["hh_bonds_close"] = safe.gov_hh_bond_close
    safe["bank_equity_post_adjustment"] = safe.bank_equity_after_writeoff
    safe["nfc_arrears_post_adjustment"] = safe.nfc_arrears_after_writeoff
    data[f"SAFE_{policy}"] = safe
    closure = reference.loc[reference.version.eq("NEW") & reference.policy.eq(policy)].set_index("year")
    flows = reference_flows.loc[
        reference_flows.version.eq("NEW") & reference_flows.policy.eq(policy)].set_index("year")
    for key in ("foreign_assets_bought", "export_old_cash_recovery", "export_new_unpaid", "export_cash"):
        closure[key] = flows[key]
    data[f"CLAUDE_{policy}"] = closure
    for variant in variants:
        case = f"{variant}_{policy}"
        path = args.runtime / "runs" / f"X_MC_{case}"
        last = 2055 if variant == "JOIN30" else 2075
        log = args.runtime / "logs" / f"X_MC_{case}.log"
        complete = (path / "Kernel_ON_Annual.csv").is_file()
        status.append(dict(case=case, output=complete,
                           terminal_log=log.read_text(errors="replace").splitlines()[-1:] if log.exists() else []))
        for file in sorted(path.glob("*.csv")):
            content = file.read_bytes()
            raw.append(dict(path=file.relative_to(args.runtime).as_posix(),
                            bytes=len(content), sha256=hashlib.sha256(content).hexdigest()))
        if complete:
            data[case] = annual_run(path)
            checks.append(dict(case=case, **audit(path, last)))
    for name in ["Kernel_ON_Annual", "Credit_Annual", "ROW_Funding", "Government_Market", "ROW_Bonds"]:
        left = table(args.runtime / "runs" / f"X_MC_JOIN30_{policy}", name)
        right = table(args.runtime / "runs" / f"X_MC_JOIN_{policy}", name)
        if not right.empty:
            right = right.loc[:2055]
        exact_values = False
        left_only = list(left.columns.difference(right.columns))
        right_only = list(right.columns.difference(left.columns))
        if not left.empty and left.index.equals(right.index):
            shared = left.columns.intersection(right.columns)
            try:
                pd.testing.assert_frame_equal(left[shared], right[shared], check_dtype=False, check_exact=True)
                exact_values = left[left_only].isna().all().all() and right[right_only].isna().all().all()
            except AssertionError:
                exact_values = False
        periods.append(dict(policy=policy, table=name, rows=len(left),
                            exact_nonempty_match=not left.empty and left.equals(right),
                            exact_common_values=exact_values, short_only_columns=" ".join(left_only),
                            long_only_columns=" ".join(right_only)))

trace_cols = ["nfc_bank_screen_reason", "nfc_credit_choice_reason", "nfc_credit_demand",
              "nfc_credit_approval", "nfc_credit_execution", "nfc_borrower_room",
              "nfc_cash_operating", "nfc_principal_due_current", "nfc_principal_cash",
              "nfc_loan_arrears", "research_writeoff_nfc", "research_bank_issue",
              "real_firm_formation", "capital_depreciation", "capital_damage", "capital_repair",
              "real_capital_close", "real_capacity", "real_desired", "capacity_use_pct"]
traces = {case: frame.reindex(columns=trace_cols) for case, frame in data.items()
          if case.startswith(("JOIN_", "JOIN30_", "LIQ_", "FX_"))}
if traces:
    write(pd.concat(traces, names=["case", "year"]).reset_index(), "Causal_Annual.csv")
keys = list(metrics)
for case, frame in data.items():
    assert frame.index.is_unique, case
    data[case] = frame.reindex(columns=keys).apply(pd.to_numeric, errors="coerce")
annual = pd.concat(data, names=["case", "year"]).reset_index()
write(annual, "Annual.csv")
diffs = []
for policy in policies:
    case = f"JOIN_{policy}"
    if case not in data:
        continue
    for base in ("V1", "V1EXT", "SAFE", "CLAUDE", "LIQ", "FX"):
        ref = f"{base}_{policy}"
        if ref in data:
            new, old = data[case].align(data[ref], join="inner", axis=0)
            diffs.append(new.sub(old).reset_index().assign(policy=policy, comparison=f"JOIN_minus_{base}"))
    if all(f"{v}_{policy}" in data for v in ("LIQ", "FX", "CLAUDE")):
        interaction = data[case] - data[f"LIQ_{policy}"] - data[f"FX_{policy}"] + data[f"CLAUDE_{policy}"]
        diffs.append(interaction.reset_index().assign(policy=policy, comparison="interaction_JOIN_LIQ_FX"))
if diffs:
    write(pd.concat(diffs, ignore_index=True), "Annual_Differences.csv")

summary = []
for case, frame in data.items():
    active = frame.nfc_credit_demand.gt(1e-8)
    stop = frame.index[active & frame.nfc_credit_approval.le(1e-8)]
    restart = [year for year in frame.index if year - 1 in stop and active.loc[year]
               and frame.loc[year, "nfc_credit_approval"] > 1e-8]
    for year in frame.index.intersection([2055, 2075]):
        summary.append(dict(case=case, year=year,
                            stop_years_through_year=" ".join(map(str, stop[stop <= year])),
                            restart_years_through_year=" ".join(str(y) for y in restart if y <= year),
                            **frame.loc[year].to_dict()))
for records, filename in [(summary, "Summary.csv"), (checks, "Checks.csv"), (raw, "Raw_Index.csv"),
                          (status, "Run_Status.csv"), (periods, "Period_Check.csv")]:
    write(pd.DataFrame(records), filename)
template = (args.work / "Code/Chart.html").read_text()
template = re.sub(r"const names=.*?;", f"const names={json.dumps(names, ensure_ascii=False)};", template)
template = template.replace('s.key==="JOIN50"', 's.key==="JOIN"')
template = template.replace('s.key.startsWith("Claude")', '["CLAUDE","V1EXT"].includes(s.key)')
template = template.replace("SPE 金融循環の比較", "SPE 国債・国際決済・企業金融の比較")
template = template.replace('ctx.fillText("兆円",4,14)', 'ctx.fillText(m.endsWith("_pct")?"%":"兆円",4,14)')
template = template.replace("</h1>", "</h1><p>2026年度を基準年とする研究計算。旧V1研究延長は参考系列。</p>")
template = template.replace("points=__POINTS__;", """fields=["case","year",...Object.keys(metrics)];
const points=__POINTS__.map(row=>Object.fromEntries(fields.map((field,i)=>[field,row[i]])));""")
(dest / "Comparison.html").write_text(template.replace("__METRICS__", json.dumps(metrics, ensure_ascii=False))
                                     .replace("__POINTS__", annual.round(7).to_json(orient="values", force_ascii=False)))
