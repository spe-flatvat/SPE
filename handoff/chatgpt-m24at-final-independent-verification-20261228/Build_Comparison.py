"""Build same-environment M24at comparison and expenditure/price bridges."""
import csv
import importlib.util
import json
import math
import sys
from pathlib import Path

import pandas as pd

fixed, old, new, output = map(Path, sys.argv[1:])
jobs = {p[0]: p[1:] for p in (line.split() for line in (fixed / "Config/Jobs.txt").read_text().splitlines())}
run_exit = {}
for log in output.glob("*Execution.log"):
    for line in log.read_text().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[1].startswith("exit="):
            run_exit[fields[0]] = int(fields[1].split("=")[1])
exam = pd.read_csv(output / "Reuse_Eligibility.csv").set_index("case")
spec = importlib.util.spec_from_file_location("fixed_aggregator", fixed / "Code/analyze_ar.py")
saved = sys.argv
sys.argv = [saved[0], "import"]
aggregate = importlib.util.module_from_spec(spec)
source = (fixed / "Code/analyze_ar.py").read_text()
entry = '\nif MODE == "extract":'
assert source.count(entry) == 1
exec(compile(source.split(entry)[0], spec.origin, "exec"), aggregate.__dict__)
sys.argv = saved
fixed_compare = pd.read_csv(fixed / "Data/Annual_Comparison.csv").set_index(["run", "year"])
components = {
    "household_consumption": ["HH_market_consumption", "owner_service"],
    "npish_consumption": ["C_npish"], "firm_investment": ["I_firm"],
    "other_investment": ["HH_housing_inv", "I_gg", "I_npish"],
    "government_consumption": ["G_cash", "G_noncash_cfc"],
}

metrics = {
    "real_gdp": ("実質GDP", "兆円（固定価格）", "flow"),
    "nominal_gdp": ("名目GDP", "兆円（名目）", "flow"),
    "consumption_volume": ("家計市場消費", "兆円（固定価格）", "flow"),
    "consumption_nominal": ("家計市場消費", "兆円（名目）", "flow"),
    "household_consumption_cash_income": ("消費式参照の現金所得", "兆円（名目）", "flow"),
    "household_accrual_income": ("家計発生可処分所得", "兆円（名目）", "flow"),
    "household_uncollected_claim": ("家計当年未収（債権あり）", "兆円（名目）", "flow"),
    "household_receivable_stock": ("家計未収債権", "兆円（名目）", "stock"),
    "tax_total": ("税収計", "兆円（名目）", "flow"),
    "social_contributions": ("社会保険料", "兆円（名目）", "flow"),
    "social_benefits_due": ("社会保険給付予定額", "兆円（名目）", "flow"),
    "government_debt": ("政府債務", "兆円（名目）", "stock"),
    "government_unpaid": ("政府未払", "兆円（名目）", "stock"),
    "social_funds_unpaid": ("社会保険未払", "兆円（名目）", "stock"),
    "firm_investment_nominal": ("企業投資", "兆円（名目）", "flow"),
    "credit_new_nfc": ("企業向け新規貸出", "兆円（名目）", "flow"),
    "nfc_principal_arrears": ("企業元本延滞", "兆円（名目）", "stock"),
    "government_interest": ("政府利払", "兆円（名目）", "flow"),
}
run_rows, rows, env_rows = [], [], []
series, bridge, diagnostics = {}, {}, {}


def table(root, tag, name):
    return pd.read_csv(root / ("X_" + tag) / (name + ".csv"), low_memory=False)


def indexed(root, tag, name):
    return table(root, tag, name).set_index("year").loc[2027:2055]


for tag in sorted(jobs):
    root = new if run_exit.get(tag) == 0 else old if tag in exam.index and exam.at[tag, "reuse"] == "YES" else None
    g, shock, cond, policy = tag.split("_")
    basis = "M24at independent" if root == new else "M24ar independent reused" if root == old else ""
    kind = "READY" if root else "STOP" if run_exit.get(tag) not in (None, 0) else "UNEXECUTED"
    run_rows.append(dict(case=tag, growth=g, scenario=shock, condition=cond, policy=policy, status=kind, basis=basis))
    if not root:
        continue
    aggregate.RUNS = root
    actual = aggregate.load(tag)
    a = actual["a"]
    a["social_benefits_due"] = actual["schemes"].groupby("year").benefits_due.sum()
    series[tag] = a
    k = indexed(root, tag, "Kernel_ON_Annual")
    v = indexed(root, tag, "Volume_Measure_Annual")
    c = indexed(root, tag, "Credit_Annual")
    b = pd.DataFrame({name: k[fields].sum(axis=1) for name, fields in components.items()})
    b["net_exports"] = k.X - k.M
    b["domestic_delivery_gap"] = -v.unpaid_domestic_orders
    b["price_wedge"] = v.price_wedge_in_gdp
    b["deflator"] = v.deflator
    b["nominal_gdp"] = v.gdp_nominal
    b["real_gdp"] = v.real_gdp_constant_price
    b["capacity"] = k.capacity
    b["labor"] = k.labor
    b["credit_debt_room"] = c.signed_debt_room
    b["credit_reason"] = c.bank_nfc_screen_reason
    b["new_credit_demand"] = c.demand_nfc
    b["borrower_limit"] = c.debt_nfc_limit
    b["bank_equity"] = c.equity_close
    b["capital_replacement_shortfall"] = k.capital_replacement_shortfall
    cols = list(components) + ["net_exports", "domestic_delivery_gap"]
    b["nominal_identity_residual"] = b.nominal_gdp - b[cols].sum(axis=1)
    b["real_identity_residual"] = b.real_gdp - (b.nominal_gdp - b.price_wedge) / b.deflator
    bridge[tag] = b
    it = table(root, tag, "Iterations")
    final = it[it.phase.isna()].groupby("year").tail(1) if "phase" in it else it.groupby("year").tail(1)
    a["capacity_branch"] = final.set_index("year").branch
    diagnostics[tag] = (float(b.nominal_identity_residual.abs().max()), float(b.real_identity_residual.abs().max()))
    raw2026 = table(root, tag, "Kernel_ON_Annual").set_index("year").gdp_nominal
    rows.append(dict(case=tag, year=2026, nominal_gdp=raw2026.get(2026), basis=basis))
    for year, vals in a.iterrows():
        rows.append(dict(case=tag, year=int(year), basis=basis, **{key: vals[key] for key in metrics}))
    if tag in fixed_compare.index.get_level_values(0):
        ref = fixed_compare.loc[tag]
        for key in metrics.keys() & ref.columns:
            d = (a[key] - ref[key]).abs()
            mask = d > ref[key].abs().clip(lower=1) * 5.1e-10
            env_rows.append(dict(case=tag, metric=key, max_abs=d.max(), max_year=d.idxmax(),
                                 first_above_rounding=int(mask[mask].index[0]) if mask.any() else None,
                                 outside_rounding=int(mask.sum()), missing=int(d.isna().sum())))

pd.DataFrame(run_rows).to_csv(output / "Case_Ledger.csv", index=False)
pd.DataFrame(rows).to_csv(output / "Public_Baseline_Annual.csv", index=False, float_format="%.12g")
pd.DataFrame(env_rows).to_csv(output / "Environment_Differences.csv", index=False, float_format="%.12g")
pd.concat(bridge, names=["case", "year"]).to_csv(output / "GDP_Levels.csv", float_format="%.12g")
comp, contrasts = [], []
for tag, a in series.items():
    if not tag.endswith(("_N3", "_F")):
        continue
    base = tag.rsplit("_", 1)[0] + "_SQ"
    if base not in series:
        continue
    sq = series[base]
    for key, (_, _, kind) in metrics.items():
        for period, value, bv in [("2055", a[key].at[2055], sq[key].at[2055])] + (
                [("2027–2055", a[key].sum(), sq[key].sum())] if kind == "flow" else []):
            comp.append(dict(case=tag, comparator=base, metric=key, period=period, value=value,
                             SQ=bv, delta=value-bv, relative=(value-bv)/abs(bv) if bv != 0 else None))
    lhs, rhs = bridge[tag], bridge[base]
    dd = pd.DataFrame(index=lhs.index)
    for key in cols:
        dd[key + "_nominal"] = lhs[key] - rhs[key]
        dd[key + "_real_at_sq_deflator"] = dd[key + "_nominal"] / rhs.deflator
    dd["nominal_gap"] = lhs.nominal_gdp - rhs.nominal_gdp
    dd["nominal_residual"] = dd.nominal_gap - dd.filter(like="_nominal").sum(axis=1)
    dd["wedge_effect"] = -(lhs.price_wedge - rhs.price_wedge) / rhs.deflator
    dd["deflator_effect"] = (lhs.nominal_gdp - lhs.price_wedge) * (1/lhs.deflator - 1/rhs.deflator)
    dd["real_gap"] = lhs.real_gdp - rhs.real_gdp
    dd["real_residual"] = dd.real_gap - dd.filter(like="_real_at_sq_deflator").sum(axis=1) - dd.wedge_effect - dd.deflator_effect
    dd["supply_capacity_gap"] = lhs.capacity - rhs.capacity
    dd["labor_gap"] = lhs.labor - rhs.labor
    dd["branch"] = a.capacity_branch
    dd["sq_branch"] = sq.capacity_branch
    contrasts.append(dd.assign(case=tag, comparator=base).reset_index())
pd.DataFrame(comp).to_csv(output / "Policy_Differences.csv", index=False, float_format="%.12g")
pd.concat(contrasts).to_csv(output / "GDP_Contributions.csv", index=False, float_format="%.12g")
(output / "Metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
