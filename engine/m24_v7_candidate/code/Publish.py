"""Build comparison data from accepted runs of the same candidate."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

from Checks import collect, read


def annual_tables(run, growth):
    annual, checks = collect(run)
    kernel = read(run, "Kernel_ON_Annual")
    fiscal = pd.read_csv(run / "Kernel_ON_Fiscal.csv")
    government = fiscal[fiscal.scope.eq("GENERAL_GOVERNMENT")].set_index("year")
    credit = read(run, "Credit_Annual")
    anchor = kernel.loc[2026]
    series = annual.set_index("year").reindex(range(2026, 2056))
    series.loc[2026, ["nominal_gdp", "real_gdp", "household_income",
                      "consumption_real", "capacity", "utilization_pct",
                      "price_level", "capital_close", "depreciation_real"]] = [
        anchor.gdp_nominal, anchor.real_gdp, anchor.HH_disposable,
        anchor.HH_consumption / anchor.defl, anchor.capacity,
        100 * anchor.real_gdp / anchor.capacity, anchor.defl,
        anchor.capital_close, anchor.depreciation_real,
    ]
    series["government_debt"] = kernel.gg_debt.combine_first(government.debt_close)
    series["tax_accrual"] = kernel.nominal_tax
    series["social_contributions"] = kernel.contributions
    series["nfc_credit_arrears_close"] = credit.arrears_nfc_close
    series["nfc_writeoff"] = credit.research_writeoff_nfc
    if not kernel.index.equals(pd.Index(range(2026, 2056), name="year")):
        raise ValueError(f"Unexpected years: {run}")
    if anchor.get("BASE_account") != "SNA_FY2024":
        raise ValueError(f"Corrected anchor was not activated: {run}")
    checks["anchor_expenditure_identity"] = (
        abs(anchor.gdp_expenditure_side - anchor.gdp_nominal), 1e-8)
    expected = [(1 + growth) ** period for period in range(1, 30)]
    checks["nonlabor_growth"] = ((kernel.loc[2027:2055, "b10_technology"] - expected).abs().max(), 1e-12)
    risk = read(run, "Risk_Events")
    checks["compound_risk"] = (int((risk.case != "COMPOUND").sum()), 0)
    social = read(run, "SS_Burden_Annual")
    checks["r100_treasury_share"] = (social.revision_treasury_share.abs().max(), 1e-12)
    debt = read(run, "Debt_Roll_Annual")
    checks["government_debt_roll"] = (debt.identity_residual.abs().max(), 1e-8)
    return series.rename_axis("year"), checks


def legacy_payload(data, payload):
    """Emit the RP-024 D/S payload using the existing run keys."""
    metrics = [
        ("nominal_gdp", "nominal_gdp", "名目GDP", "兆円（名目）"),
        ("real_gdp", "real_gdp", "実質GDP", "兆円（固定価格）"),
        ("household_accrual_income", "household_income", "家計可処分所得（発生主義）", "兆円（名目）"),
        ("consumption_volume", "market_consumption_real", "家計市場消費（実質）", "兆円（固定価格）"),
        ("tax_total", "tax_accrual", "税収計", "兆円（名目）"),
        ("social_contributions", "social_contributions", "社会保険料", "兆円（名目）"),
        ("government_debt", "government_debt", "政府債務", "兆円（名目）"),
        ("firm_formation", "firm_investment_real", "企業資本形成（実質）", "兆円（固定価格）"),
        ("capacity", "capacity", "供給能力", "兆円（固定価格）"),
        ("export_claim", "export_claim", "輸出未収債権", "兆円（名目）"),
        ("real_gdp_per_person_yen", "real_gdp_per_person_yen", "一人当たり実質GDP", "円"),
        ("utilization_pct", "utilization_pct", "稼働率", "%"),
        ("credit_execution", "credit_execution", "企業融資実行額", "兆円（名目）"),
        ("nfc_credit_arrears_close", "nfc_credit_arrears_close", "企業融資期末延滞", "兆円（名目）"),
        ("nfc_writeoff", "nfc_writeoff", "企業融資貸倒処理", "兆円（名目）"),
    ]
    years = list(range(2026, 2056))
    values = dict(years=years, runs={}, metrics=[
        dict(metric=key, label=label, unit=unit, kind=(
            "stock" if key in {"government_debt", "capacity", "export_claim",
                                "nfc_credit_arrears_close"} else "flow"),
            definition="候補年次表 " + column)
        for key, column, label, unit in metrics
    ])
    status = dict(runs={})
    for case in payload["cases"]:
        rate = "G0" if case["growth"] == 0 else "GM"
        key = f"{rate}_CP_FINAL50_{case['policy']}"
        status["runs"][key] = dict(state="OK" if case["available"] else "FAILED",
                                   note="Engine v7 統合候補" if case["available"] else (
                                       f"{case['stop_year']}年度の追加償還照合で停止"
                                       if case.get("reason") == "F_REPAY" else "代表計算の比較対象外"),
                                   fails=[], history=[])
        if case["available"]:
            rows = [r for r in payload["annual"]
                    if r["growth"] == case["growth"] and r["policy"] == case["policy"]]
            assert [r["year"] for r in rows] == years
            values["runs"][key] = {"values": {
                key: [row[column] for row in rows] for key, column, _, _ in metrics
            }}
    lines = [f"const {symbol}=" + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";"
             for symbol, obj in (("D", values), ("S", status))]
    (data / "comparison-data.js").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--batch", type=Path)
    args = parser.parse_args()
    package = Path(__file__).resolve().parents[1]
    data = package / "data"
    batch = args.batch or args.runtime / "Batch.log"
    exit_codes = dict(re.findall(r"^(\S+) exit=(\d+) sec=\d+$", batch.read_text(), re.M))
    population = pd.read_csv(package / "config/Population.csv").set_index("year").population
    frames, statuses, raw_index, checks_rows = [], [], [], []
    for tag, growth in (("ZERO", 0.0), ("M05", -0.005)):
        for policy in ("SQ", "F", "N3"):
            case = f"{tag}_{policy}"
            run = args.runtime / "runs" / f"X_{case}"
            status = dict(case=case, growth=growth, policy=policy, exit_code=int(exit_codes[case]),
                          last_year=None, available=False)
            for raw in sorted([*run.glob("*.csv"), *run.glob("stage/Manifest.csv")]):
                contents = raw.read_bytes()
                raw_index.append(dict(case=case, path=f"raw/{run.name}/{raw.relative_to(run)}",
                                      bytes=len(contents), sha256=hashlib.sha256(contents).hexdigest()))
            table = run / "Kernel_ON_Annual.csv"
            if table.is_file():
                status["last_year"] = int(read(run, table.stem).index.max())
            if status["exit_code"] == 0 and status["last_year"] == 2055:
                series, checks = annual_tables(run, growth)
                status["available"] = all(value <= limit for value, limit in checks.values())
                checks_rows.extend(dict(case=case, check=key, maximum=value, tolerance=limit,
                                        passed=bool(value <= limit))
                                   for key, (value, limit) in checks.items())
                if status["available"]:
                    series["population"] = population
                    series["real_gdp_per_person_yen"] = series.real_gdp * 1e12 / series.population
                    frames.append(series.reset_index().assign(growth=growth, policy=policy))
            if status["exit_code"]:
                logs = list(run.glob("job/staged/*/Execution.log"))
                if logs:
                    failure = re.search(r"AssertionError: \('F_REPAY', (\d+),", logs[0].read_text())
                    if failure:
                        status["stop_year"] = int(failure[1])
                        status["reason"] = "F_REPAY"
            statuses.append(status)
    if not frames:
        raise ValueError("No publishable case passed the checks")
    annual = pd.concat(frames, ignore_index=True)
    assert not annual.duplicated(["growth", "policy", "year"]).any()
    for series in ("nominal_gdp", "real_gdp"):
        annual[f"{series}_rank"] = annual.groupby(["growth", "year"])[series].rank(
            ascending=False, method="min").astype(int)
    annual.to_csv(data / "Annual.csv", index=False)
    pd.DataFrame(statuses).to_csv(data / "Run_Status.csv", index=False)
    pd.DataFrame(raw_index).to_csv(data / "Raw_Index.csv", index=False)
    pd.DataFrame(checks_rows).to_csv(data / "Checks.csv", index=False)
    payload = dict(schema_version=1, engine="v7-final-candidate", scenario="CP",
                   domestic_payment_share=0.5, premium_revision="R100",
                   years=[2026, 2055], initial_growth=0, cases=statuses,
                   annual=json.loads(annual.to_json(orient="records", double_precision=15)))
    serialized = json.dumps(payload, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    (data / "Comparison.json").write_text(serialized + "\n")
    legacy_payload(data, payload)
    template = (package / "code/Comparison.template.html").read_text()
    (package / "Comparison.html").write_text(template.replace("__PAYLOAD__", serialized))


if __name__ == "__main__":
    main()
