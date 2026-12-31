"""Collect accepted annual series, verify common-horizon paths, and render an offline comparison."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

import pandas as pd


def read(run, name):
    return pd.read_csv(run / (name + ".csv")).set_index("year")


def load(run):
    k = read(run, "Kernel_ON_Annual")
    v = read(run, "Volume_Measure_Annual")
    c = read(run, "Credit_Annual")
    e = read(run, "External_Finance_Annual")
    quote = k["capital_price"]
    data = pd.DataFrame({
        "nominal_gdp": k.gdp_nominal,
        "real_gdp": v.real_gdp_constant_price,
        "household_income": k.HH_disposable,
        "market_consumption": v.market_volume_constant_price,
        "firm_investment": k.capital_firm_real,
        "replacement_real": k.capital_firm_replacement_real,
        "expansion_real": k.capital_firm_expansion_real,
        "replacement_order_real": k.F_fin_repl / quote,
        "expansion_order_real": k.F_fin_exp / quote,
        "replacement_wanted_real": k.F_repl_wanted / quote,
        "expansion_wanted_real": k.F_exp_wanted / quote,
        "total_formation": k.formation_real,
        "capital_close": k.capital_close,
        "capacity": k.capacity,
        "utilization_pct": 100 * k.real_volume / k.capacity,
        "desired_real": k.desired_real,
        "realised_real": k.real_volume,
        "desired_over_capacity": k.desired_real / k.capacity,
        "price_level": k.defl,
        "operating_surplus": k.os_nfc + k.os_fin,
        "operating_surplus_share": (k.os_nfc + k.os_fin) / k.gdp_nominal,
        "nfc_surplus": k.os_nfc,
        "cfc": k.cfc_model_nominal,
        "cfc_share": k.cfc_model_nominal / k.gdp_nominal,
        "credit_execution": c.executed_nfc,
        "credit_approval": c.approved_nfc,
        "credit_demand": c.demand_nfc,
        "principal_paid": c.principal_nfc,
        "nfc_arrears_close": c.arrears_nfc_close,
        "nfc_bank_screen_amount": c.bank_nfc_screened,
        "nfc_bank_screen_reason": c.bank_nfc_screen_reason,
        "nfc_debt_headroom": c.signed_debt_room,
        "credit_liquidity_limit": c.cap_liquidity,
        "credit_borrower_limit": c.cap_borrower_nfc,
        "nfc_operating_cash": k.CFP_operating_cash,
        "nfc_investment_self_funds": k.CFP_investment_self_funds,
        "nfc_investment_budget": k.F_fund,
        "ordinary_investment_envelope_real": k.b10_ordinary_authorized,
        "private_fill": k.RAT_scale,
        "government_unpaid": k.AP_GOV,
        "export_claim": e.closing_export_claim,
        "exports_real": k.X / k.defl,
        "government_orders": (k.G_cash + k.G_noncash_cfc + k.I_gg) / k.defl,
        "gov_unexecuted": k.get("STRUCT_gov_unexecuted", 0.) / k.defl,
        "household_saving": k.HH_saving,
    })
    for name in k:
        if name.startswith("research_") and name in {
            "research_demand_pressure", "research_spare_output", "research_expected_sales",
            "research_lagged_return", "research_return_factor", "research_target_capital",
            "research_incremental_target_capital",
        }:
            data[name] = k[name]
    return data.loc[2027:], k.loc[2027:], v.loc[2027:], c.loc[2027:]


def check(run, k, v, c):
    iterations = pd.read_csv(run / "Iterations.csv")
    if "phase" in iterations:
        iterations = iterations[iterations.phase.isna()]
    last = iterations.groupby("year").tail(1)
    residuals = last.residual_vector.map(lambda s: max(map(abs, json.loads(s))))
    accepted = residuals[last.year.le(k.index.max())]
    failed = residuals[last.year.gt(k.index.max())]
    capital_roll = k.capital_close - (
        k.capital_open - k.depreciation_real + k.formation_real - k.b10_damage + k.b10_repair
    )
    opening = pd.read_csv(run / "Opening_Counterpart_Checks.csv")
    claims = pd.read_csv(run / "Claim_Roll.csv")
    return {
        "accepted_residual": accepted.max(),
        "unaccepted_last_trial_residual": failed.max(),
        "opening_counterpart": opening.loc[opening.type.eq("INSTRUMENT"), "value"].abs().max(),
        "claim_roll": claims.residual.abs().max(),
        "gdp_price_reconciliation": (v.gdp_nominal - v.price_wedge_in_gdp
                                     - v.real_gdp_constant_price * v.deflator).abs().max(),
        "firm_split": (k.capital_firm_real - k.capital_firm_replacement_real
                       - k.capital_firm_expansion_real).abs().max(),
        "capital_roll": capital_roll.abs().max(),
        "capital_carry": (k.capital_open - k.capital_close.shift()).abs().max(),
        "expenditure": v.gdp_components_residual.abs().max(),
        "sector_net_lending": k.filter(regex="^NL_").sum(axis=1).abs().max(),
        "credit_overapproval": (c.executed_nfc - c.approved_nfc).clip(lower=0).max(),
        "credit_execution_posting": (c.executed_nfc - k.credit_draw_nfc).abs().max(),
        "max_realized_above_desired": (k.real_volume - k.desired_real).clip(lower=0).max(),
        "years_at_capacity": int(((k.real_volume - k.capacity).abs() < 1e-6).sum()),
    }


def maximum_difference(left, right):
    left, right = left.align(right, join="inner")
    compare = left.select_dtypes(include="number").columns.intersection(right.select_dtypes(include="number").columns)
    delta = (left[compare] - right[compare]).abs()
    return len(left), int(delta.notna().sum().sum()), delta.max().max()


def page(annual, output):
    versions = {"V1": "旧V1", "WORK": "先行Work", "STRUCT": "Claude構造改善",
                "INT_REPRO": "Claude再現", "CFC_REPRO": "減耗時価評価単独",
                "NEW50": "今回研究版", "RETRY50": "今回研究版（数値手順再試行）",
                "INV_ONLY": "投資反応のみ追加", "PRICE_EXPORT_LOW": "価格・輸出反応ゼロ"}
    if not annual.version.eq("CFC_REPRO").any():
        versions["D_CFC"] = versions.pop("CFC_REPRO")
    metrics = {"real_gdp": "実質GDP", "nominal_gdp": "名目GDP", "household_income": "家計発生可処分所得",
               "market_consumption": "実質市場消費", "firm_investment": "実質企業資本形成",
               "replacement_real": "企業の実質更新投資（配賦推計）", "expansion_real": "企業の実質拡張投資（配賦推計）",
               "replacement_order_real": "資金手当済み更新発注（実質）", "expansion_order_real": "資金手当済み拡張発注（実質）",
               "capital_close": "期末実質資本", "capacity": "生産能力", "utilization_pct": "モデル稼働率（%）",
               "desired_real": "希望需要", "realised_real": "実現量", "price_level": "GDPデフレーター",
               "operating_surplus": "営業余剰（名目）", "cfc": "固定資本減耗（名目）",
               "credit_execution": "企業信用実行", "government_unpaid": "政府未払", "gov_unexecuted": "政府未執行（実質）",
               "export_claim": "輸出未収"}
    series = {}
    for policy, rows in annual.groupby("policy"):
        rows = rows[rows.version.isin(versions)]
        series[policy] = {}
        for column in metrics:
            table = rows.pivot(index="year", columns="version", values=column)
            table = table.reindex(columns=list(versions)).dropna(axis=1, how="all")
            series[policy][column] = {
                "years": [int(year) for year in table.index],
                "values": {
                    name: [None if pd.isna(value) else round(float(value), 6) for value in values]
                    for name, values in table.items()
                },
            }
    payload = json.dumps({"versions": versions, "metrics": metrics, "series": series},
                         ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    template = Path(__file__).with_name("Comparison.template.html").read_text(encoding="utf-8")
    output.write_text(template.replace("__COMPARISON_DATA__", payload), encoding="utf-8")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("claude", type=Path)
    parser.add_argument("roots", nargs="+", type=Path)
    args = parser.parse_args()
    out = args.output / "data"
    out.mkdir(exist_ok=True)
    old = pd.read_csv(args.claude / "data/Annual.csv")
    rows = [old.loc[old.version.isin(["V1", "WORK", "STRUCT", "D_CFC", "D_PRICE", "D_EXP",
                                     "S_NOPRICE", "S_PRICE25", "S_EXP10"])]]
    tables, checks, raw, statuses = {}, [], [], []
    for root in args.roots:
        for log in sorted((root / "logs").glob("driver_*.log")):
            tag = log.stem.removeprefix("driver_")
            if not re.search(r"_(SQ|F|N3)$", tag):
                continue
            version, policy = tag.rsplit("_", 1)
            run = root / "runs" / ("X_" + tag)
            paths = list(run.rglob("Kernel_ON_Annual.csv"))
            paths = [p for p in paths if "tree" not in p.parts and "fiscal-input" not in p.parts]
            complete = [p for p in paths if (p.parent / "External_Finance_Annual.csv").is_file()]
            statuses.append({"runtime": root.name, "run": tag, "result_tables": len(complete)})
            if len(complete) != 1:
                continue
            directory = complete[0].parent
            data, k, v, c = load(directory)
            tables[version, policy] = data
            checks.append({"runtime": root.name, "run": tag, "last_year": data.index.max(), **check(directory, k, v, c)})
            rows.append(data.reset_index().assign(version=version, policy=policy))
            for path in sorted(directory.glob("*.csv")):
                with path.open("rb") as file:
                    sha = hashlib.file_digest(file, "sha256").hexdigest()
                raw.append((root.name, tag, str(path.relative_to(root)), path.stat().st_size, sha))
    annual = pd.concat(rows, ignore_index=True)
    annual.to_csv(out / "Annual.csv", index=False)
    annual.loc[annual.year.isin([2035, 2055, 2056, 2075])].to_csv(out / "Summary.csv", index=False)
    pd.DataFrame(checks).to_csv(out / "Checks.csv", index=False)
    pd.DataFrame(statuses).to_csv(out / "Run_Status.csv", index=False)
    with (out / "Raw_Index.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["runtime", "run", "path_under_runtime_root", "bytes", "sha256"])
        writer.writerows(raw)
    comparisons = []
    for policy in ("SQ", "F", "N3"):
        for left, right in (("NEW30", "NEW50"), ("CTL20", "NEW50"), ("RETRY50", "NEW50"), ("INT_REPRO", "STRUCT"), ("INT_SHORT", "STRUCT"),
                            ("INV_OFF", "INT_SHORT"),
                            ("CFC_REPRO", "D_CFC"), ("OFF_REPRO", "WORK"), ("OFF_SHORT", "NEUTRAL")):
            a = tables.get((left, policy))
            b = tables.get((right, policy))
            if b is None:
                b = old.loc[(old.version == right) & (old.policy == policy)].set_index("year").select_dtypes("number")
            if a is not None and len(b):
                years, cells, error = maximum_difference(a, b)
                comparisons.append({"policy": policy, "left": left, "right": right, "years": years,
                                    "cells": cells, "max_absolute_difference": error})
    responses = [pd.read_csv(args.claude / "data/Response_Annual.csv")]
    for policy in ("SQ", "F", "N3"):
        response_control = "CTL20" if ("CTL20", policy) in tables else "NEW50"
        for label, control in (("NEW", response_control), ("SLACK", "SLACK_CTL")):
            for shock, name in (("GOV_INVEST_+1", "ORD"), ("HH_BENEFIT_+1", "INC")):
                a, b = tables.get((label + "_" + name, policy)), tables.get((control, policy))
                if a is not None and b is not None:
                    years, cells, error = maximum_difference(a.loc[:2034], b.loc[:2034])
                    comparisons.append({"policy": policy, "left": label + "_" + name, "right": control,
                                        "years": years, "cells": cells, "max_absolute_difference": error,
                                        "scope": "2027–2034 pre-shock"})
                    numeric = a.select_dtypes("number").columns.intersection(b.select_dtypes("number").columns)
                    d = (a[numeric] - b[numeric]).loc[[2035, 2036, 2040, 2045]]
                    responses.append(d.reset_index().assign(policy=policy, shock=shock, set=label))
    pd.DataFrame(comparisons).to_csv(out / "Comparison_Checks.csv", index=False)
    pd.concat(responses).to_csv(out / "Response_Annual.csv", index=False)
    page(annual, args.output / "Comparison.html")


if __name__ == "__main__":
    main()
