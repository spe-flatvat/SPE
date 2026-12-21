"""Collect native results, audit accounting identities and update the fixed standalone UI."""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

runs, fixed, out, medical_main = map(Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
references = {
    "SQ_COMMON": "SQ", "F_COMMON": "F 医療控除46%", "N3_COMMON": "N3",
    "F_RATE": "F_COMMON", "F_TAX": "F_RATE", "F_INCOME": "F_RATE",
    "F_HYPER": "F_RATE", "F_BOTH": "F_RATE",
}
metrics = """real_gdp gdp_nominal capacity HH_cash_resource HH_disposable
cash_delivery_household_consumption formation_real capital_close gg_pb gg_debt
D_nfc_investment_budget D_nfc_operating_cash_raw F_room cash_delivery_formation_real""".split()
tax_columns = """tax_accrued tax_current_paid tax_current_unsettled tax_old_paid tax_close
entrepreneurial_profit retention_accrual""".split()
case_checks, annual, corporations, cash_checks, rollups, stops = [], [], [], [], [], []


def measure(case, check, values, limit):
    residual = float(values.abs().max()) if len(values) else 0.
    status = "PASS" if residual <= limit else "FAIL"
    case_checks.append(dict(case=case, check=check, residual=residual, limit=limit, status=status))


def read(case, name):
    return pd.read_csv(runs / case / (name + ".csv"))


for case in references:
    log = (runs / (case + ".log")).read_text()
    match = re.search(r"STOP nonconvergence (\d+)", log)
    if not (runs / case / "Kernel_ON_Annual.csv").exists():
        stops.append(dict(case=case, year=int(match[1]) if match else None, status="NO_ANNUAL"))
        continue
    a = read(case, "Kernel_ON_Annual")
    assert list(a.year) == list(range(2026, 2026 + len(a)))
    if len(a) != 30:
        stops.append(dict(case=case, year=2026 + len(a), status="PARTIAL"))
    measure(case, "fixed_2026", a.loc[0, ["real_gdp", "gdp_nominal"]] - [580, 600], 0.)
    measure(case, "supply_ceiling", (a.real_gdp - a.capacity).clip(lower=0), 1e-8)
    a = a[["year", *metrics]].copy()
    fiscal = read(case, "Kernel_ON_Fiscal")
    fiscal = fiscal[fiscal.year.gt(2026)]
    measure(case, "S3_primary_balance_by_scope",
            fiscal.primary_revenue-fiscal.primary_expenditure-fiscal.pb, 1e-8)
    institutional = fiscal[fiscal.scope.ne("GENERAL_GOVERNMENT")].groupby("year").pb.sum()
    fiscal = fiscal[fiscal.scope.eq("GENERAL_GOVERNMENT")]
    measure(case, "S3_consolidated_primary_balance", fiscal.set_index("year").pb-institutional, 1e-8)
    a = a.merge(fiscal[["year", "uncovered_need"]], on="year", how="left", validate="one_to_one")
    credit = read(case,"Credit_Annual").set_index("year").reserves_close.rename("reserves_close")
    central_bank = read(case,"BOJ_Annual").set_index("year").confirmed_reserves
    assert credit.reindex(a.year[1:]).notna().all() and central_bank.reindex(a.year[1:]).notna().all()
    a = a.merge(credit, on="year", how="left", validate="one_to_one")
    a = a.merge(central_bank, on="year", how="left", validate="one_to_one")
    a["reserve_proxy_minus_boj"] = a.reserves_close-a.confirmed_reserves

    c = read(case, "enterprise_profit")
    d = read(case, "Corporate_Tax_Diagnostic")
    c = c.merge(d, on=["year", "sector"], how="left", validate="one_to_one")
    z = c[c.year.gt(2026)]
    measure(case, "tax_target_equals_native_claim", z.central + z.local - z.tax_accrued, 2e-8)
    measure(case, "earnings_input_binding", z.profit_proxy-z.entrepreneurial_profit, 1e-10)
    measure(case, "tax_floor", z.tax_accrued.clip(upper=0), 0.)
    measure(case, "tax_arrears_roll", c.tax_close - c.groupby("sector").tax_close.shift(1).fillna(0.)
            - c.tax_current_unsettled + c.tax_old_paid, 1e-8)

    ledger = read(case, "Tax_Sources")
    corporate = ledger[ledger.source.eq("corporate_tax")]
    corp_totals = corporate.groupby("year")[["accrued", "cash", "unpaid", "old_cash"]].sum()
    for model, source in zip(tax_columns[:4], corp_totals.columns, strict=True):
        actual = c.groupby("year")[model].sum()
        measure(case, "tax_source_" + source, actual - corp_totals[source], 1e-8)
    measure(case, "tax_counterparty", corporate.loc[corporate.payee.ne("GOV"), "accrued"], 0.)
    source = read(case, "Fiscal_Source_Components")
    actual = source.pivot(index="year", columns="scope", values="corporate_tax")
    fiscal_tax = z.groupby("year")[["central", "local"]].sum()
    for scope in fiscal_tax:
        measure(case, "fiscal_" + scope, actual[scope.upper()] - fiscal_tax[scope], 2e-8)

    vat = ledger[ledger.source.eq("consumption_tax")].groupby("year").accrued.sum()
    t = read(case, "Policy_Tax").set_index("year")
    payable = t.identified_vat + t.remainder_held
    if "medical_credit_net_payable" in t:
        payable += t.medical_credit_net_payable.fillna(0.)
    measure(case, "VAT_claim_separate_from_corporate", payable - vat.reindex(t.index), 1e-7)

    deposits = read(case, "Cash_Annual").set_index("year")
    j = read(case, "accounting_journal")
    j = j[(j.year > 2026) & j.sector.ne("SS")].copy()
    j["residual"] = [deposits.at[y, "dep_" + s] - deposits.at[y-1, "dep_" + s] - cash - old - fin
                     for y, s, cash, old, fin in zip(j.year, j.sector, j.cash_net, j.repayment_net, j.financing_net)]
    measure(case, "sector_cash", j.residual, 1e-6)
    j.insert(0, "series", case)
    cash_checks.append(j[["series", "year", "sector", "residual"]])

    invoices = read(case, "Trade_Invoices")
    assert invoices.invoice_id.is_unique
    # Selected sale/purchase invoices only. These are independent of the SNA-style
    # operating-surplus base and must not be added to entrepreneurial profit.
    for role, name in (("payee", "delivery_sales"), ("payer", "delivery_purchases")):
        flows = invoices.groupby(["year",role])[["order","cash","credit","delivered","undelivered"]].sum()
        for item in flows.columns:
            c[name+"_"+item] = [flows[item].get((y,sector),0.) if y > 2026 else float("nan")
                                for y,sector in zip(c.year,c.sector)]
    base = c[c.year.gt(2026)].copy()
    prev_carry = base.groupby("sector").carry_out.shift(1).fillna(0.)
    measure(case, "tax_deduction_carry_roll", base.carry_in-prev_carry, 1e-8)
    measure(case, "depreciation_balance_difference",
            base.standard_balance-base.accelerated_balance
            - base.groupby("sector").extra_deduction.cumsum(), 1e-8)
    measure(case, "invoice_fulfilment", invoices.order-invoices.cash-invoices.credit-invoices.undelivered, 1e-8)
    claim_roll = read(case, "Claim_Roll")
    measure(case, "claim_counterparty_roll", claim_roll.residual, 1e-8)
    it = read(case, "Iterations").groupby("year").tail(1).copy()
    it = it[it.year.isin(a.year)]
    for residual in ("gdp_residual", "consumption_residual", "income_residual", "enterprise_tax_residual"):
        measure(case, residual, it[residual], 1e-8)

    a = a.merge(c.groupby("year")[tax_columns].sum(), on="year", validate="one_to_one")
    a = a.merge(d.groupby("year")[["standard_balance", "accelerated_balance", "surcharge", "hyper_tax_change",
                                  "carry_out", "eligible_proxy"]].sum(), on="year", how="left", validate="one_to_one")
    a = a.rename(columns=dict(zip(tax_columns[:4], ["corporate_tax_accrued", "corporate_tax_cash",
                                                   "corporate_tax_unpaid", "corporate_tax_old_cash"], strict=True)))
    a.insert(0, "series", case)
    c.insert(0, "series", case)
    annual.append(a)
    corporations.append(c)
    rollups.append(it.assign(series=case))

old = pd.read_csv(fixed / "Annual.csv")
assert len(old) == 180 and old.groupby("series").size().eq(30).all()
data = pd.concat([old, *annual], ignore_index=True)
data["comparator"] = data.series.map(references).fillna("SQ")
data.to_csv(out / "Annual.csv", index=False)
pd.DataFrame(stops, columns=["case","year","status"]).to_csv(out / "Completion.csv", index=False)
pd.DataFrame(case_checks).to_csv(out / "Checks.csv", index=False)
pd.concat(corporations, ignore_index=True).to_csv(out / "Corporate_Sectors.csv", index=False)
pd.concat(cash_checks, ignore_index=True).to_csv(out / "Cash_Checks.csv", index=False)
pd.concat(rollups, ignore_index=True).to_csv(out / "Convergence.csv", index=False)

comp = data.set_index(["series","year"])
effects = []
for case, ref in references.items():
    if case not in comp.index.get_level_values("series"):
        continue
    cols = ["real_gdp", "gdp_nominal", "HH_cash_resource", "formation_real", "gg_pb",
            "uncovered_need", "corporate_tax_accrued", "corporate_tax_cash", "corporate_tax_unpaid"]
    reference = comp.loc[ref, cols]
    if case == "F_COMMON":
        off_tax = read("F_OFF", "enterprise_profit").groupby("year")[tax_columns[:4]].sum()
        off_tax.columns = ["corporate_tax_accrued", "corporate_tax_cash",
                           "corporate_tax_unpaid", "corporate_tax_old_cash"]
        off_fiscal = read("F_OFF", "Kernel_ON_Fiscal")
        off_fiscal = off_fiscal[off_fiscal.scope.eq("GENERAL_GOVERNMENT")].set_index("year").uncovered_need
        reference = reference.combine_first(off_tax.join(off_fiscal)[["uncovered_need",
                                            "corporate_tax_accrued", "corporate_tax_cash",
                                            "corporate_tax_unpaid"]])[cols]
    delta = (comp.loc[case, cols] - reference).reset_index()
    if case == "F_BOTH" and {"F_TAX", "F_HYPER"} <= set(comp.index.get_level_values("series")):
        interaction = (comp.loc["F_BOTH",cols] - comp.loc["F_TAX",cols]
                       - comp.loc["F_HYPER",cols] + comp.loc["F_RATE",cols]).reset_index()
        interaction.insert(0,"series","F_BOTH_INTERACTION")
        interaction.insert(1,"reference","F_BOTH - F_TAX - F_HYPER + F_RATE")
        effects.append(interaction)
    delta.insert(0,"series",case)
    delta.insert(1,"reference",ref)
    effects.append(delta)
pd.concat(effects).to_csv(out / "Effects_Annual.csv", index=False)

html = (fixed / "Comparison_Standalone.html").read_text()
# Use the same comparison data with no external JS, images or fonts.
show = list(dict.fromkeys(["series", "year", "comparator", *metrics, "uncovered_need",
                          "corporate_tax_accrued", "corporate_tax_cash", "corporate_tax_unpaid",
                          "corporate_tax_old_cash", "tax_close", "retention_accrual",
                          "entrepreneurial_profit", "standard_balance", "accelerated_balance",
                          "surcharge", "hyper_tax_change", "carry_out", "eligible_proxy",
                          "identified_vat", "cash", "unpaid", "reserves_close", "confirmed_reserves", "reserve_proxy_minus_boj"]))
payload = data[show].to_json(orient="records", double_precision=15, force_ascii=False)
html, n = re.subn(r'const data=.*?;\n', lambda _: 'const data=' + payload + ';\n', html, count=1)
assert n == 1
html = html.replace("掲載データは前回固定の6系列。", "前回固定の6系列と法人税診断の実計算を収録。Fの法人税診断は医療控除46%を使用。付加税・償却の細目は説明用条件です。")
html = html.replace("['series','year']", "['series','year','comparator']")
html = html.replace("x.series==='SQ'", "x.series===r[0].comparator")
html = html.replace("'SQ差'", "r[0].comparator+'との差'")
labels = dict(corporate_tax_accrued="法人税発生", corporate_tax_cash="法人税当年収納",
              corporate_tax_unpaid="法人税当年未払", corporate_tax_old_cash="法人税旧債回収",
              tax_close="法人税未払残高", entrepreneurial_profit="起業家所得代理",
              retention_accrual="留保フロー・発生", standard_balance="通常償却残高・診断",
              accelerated_balance="加速償却残高・診断", surcharge="防衛付加税・説明用",
              hyper_tax_change="加速償却による税額差・説明用", carry_out="未使用控除繰越・説明用",
              eligible_proxy="適格投資の代理額", D_nfc_investment_budget="NFC投資可能資金",
              capital_close="期末実物資本", uncovered_need="未カバー財政資金需要")
html = html.replace("const names={", "const names={" + ",".join(f"{k}:{json.dumps(v,ensure_ascii=False)}" for k,v in labels.items()) + ",")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b', html)
decoded = pd.DataFrame(json.loads(re.search(r'const data=(.*?);\n',html)[1]))
pd.testing.assert_frame_equal(decoded, pd.read_csv(out/"Annual.csv")[show], check_dtype=False,
                              check_exact=False, atol=1e-12, rtol=1e-12)
(out / "Comparison_Standalone.html").write_text(html)

for name, left, right, extra in [
    ("OFF", runs/"F_OFF", medical_main, ("Corporate_Tax_Diagnostic.csv",)),
    ("REPEAT", runs/"F_REPEAT", runs/"F_BOTH", ()),
]:
    left_files = {p.name for p in left.glob("*.csv")} - set(extra)
    right_files = {p.name for p in right.glob("*.csv")} - set(extra)
    rows = []
    for f in sorted(left_files | right_files):
        lhs = hashlib.sha256((left/f).read_bytes()).hexdigest() if f in left_files else ""
        rhs = hashlib.sha256((right/f).read_bytes()).hexdigest() if f in right_files else ""
        rows.append(dict(file=f,left_sha256=lhs,right_sha256=rhs,match=lhs==rhs))
    pd.DataFrame(rows).to_csv(out/(name+"_Identity.csv"),index=False)
    print(name, sum(row["match"] for row in rows), "/", len(rows))
print("HTML/CSV rows", len(data))
print("Partial or unavailable", stops)
print(pd.DataFrame(case_checks).query("status != 'PASS'").to_string(index=False))
