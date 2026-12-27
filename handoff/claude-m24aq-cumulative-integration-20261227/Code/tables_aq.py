"""M24aq handoff tables from the aggregated annual tables (post-processing only, no model run).
usage (in the delivery directory): python -I -B Code/tables_aq.py ../claude-m24ap-social-insurance-comparison-20261227"""
import sys
from pathlib import Path
import pandas as pd

PREV = Path(sys.argv[1])
A = pd.read_csv("Data/Annual_Comparison.csv", low_memory=False)
S = pd.read_csv("Ledger/Scheme_Ledger.csv", low_memory=False)
benefits = S.groupby(["run", "year"]).benefits_due.sum()
A = A.join(benefits.rename("social_benefits_due"), on=["run", "year"])
META = ["run", "growth", "scenario", "condition", "policy"]

# key, label, unit, kind (flow: annual and 2027-55 sum; stock: annual and 2055 level)
METRICS = [("real_gdp", "実質GDP", "兆円（固定価格）", "flow"), ("nominal_gdp", "名目GDP", "兆円", "flow"),
           ("consumption_volume", "家計市場消費（数量）", "兆円（固定価格）", "flow"), ("consumption_nominal", "家計市場消費（名目）", "兆円", "flow"),
           ("household_accrual_income", "家計の発生所得", "兆円", "flow"), ("household_consumption_cash_income", "消費式が参照する現金所得", "兆円", "flow"),
           ("household_past_recovery", "過年度未収の回収", "兆円", "flow"), ("household_uncollected_claim", "当年未収（債権あり）", "兆円", "flow"),
           ("household_uncollected_clearing", "当年未収（清算口座の残差、債権なし）", "兆円", "flow"), ("household_receivable_stock", "家計の未収債権残高", "兆円", "stock"),
           ("tax_total", "税収計", "兆円", "flow"), ("income_tax", "所得税", "兆円", "flow"), ("consumption_tax", "消費税", "兆円", "flow"),
           ("corporate_tax", "法人税（国＋地方）", "兆円", "flow"), ("social_contributions", "社会保険料", "兆円", "flow"),
           ("social_benefits_due", "社会保険給付（支払予定）", "兆円", "flow"), ("government_unpaid", "政府の未払残高", "兆円", "stock"),
           ("social_funds_unpaid", "社会保険の未払残高", "兆円", "stock"), ("financial_unpaid", "金融部門の未払残高", "兆円", "stock"),
           ("corporate_unpaid", "企業の未払残高", "兆円", "stock"), ("government_debt", "政府債務", "兆円", "stock"),
           ("government_net_debt", "政府純債務", "兆円", "stock"), ("loans_nfc", "企業向け貸出残高", "兆円", "stock"),
           ("nfc_principal_arrears", "企業の元本延滞残高", "兆円", "stock"), ("bank_equity", "金融部門の自己資本", "兆円", "stock"),
           ("corporate_deposit", "企業預金", "兆円", "stock"), ("financial_deposit", "金融部門の預金", "兆円", "stock"),
           ("negative_funding_cases", "資金不足の発生件数", "件", "flow")]

P = A[A.condition == "P"]
annual = P[META + ["year"] + [m[0] for m in METRICS]]
annual.to_csv("Data/Public_Candidate_Annual.csv", index=False, float_format="%.10g")
rows = []
for run, x in P.groupby("run"):
    x = x.set_index("year")
    for key, label, unit, kind in METRICS:
        base = dict(zip(META, [x[c].iloc[0] if c != "run" else run for c in META]))
        rows.append(dict(base, metric=key, label=label, unit=unit, kind=kind,
                         sum_2027_2055=x[key].sum() if kind == "flow" else "", value_2055=x[key].loc[2055]))
pd.DataFrame(rows).to_csv("Data/Public_Candidate_Comparison.csv", index=False, float_format="%.10g")

# step by step from the previous mainline (M24ap M) to the candidate
old = pd.read_csv(PREV / "Data/Summary.csv").rename(columns={"household_cash_income_sum": "household_accrual_income_sum",
                                                            "household_cash_income_real_sum": "household_accrual_income_real_sum"})
new = pd.read_csv("Data/Summary.csv")
R = pd.concat([old, new]).drop_duplicates("run").set_index("run")
COLS = ["real_gdp_sum", "consumption_volume_sum", "household_accrual_income_real_sum", "tax_total_sum", "social_contributions_sum",
        "government_debt_2055", "government_unpaid_2055", "social_funds_unpaid_2055", "financial_unpaid_2055", "corporate_unpaid_2055",
        "nfc_principal_arrears_2055", "negative_funding_cases_sum"]
steps = []
for g in ("GM", "G0"):
    for p in ("SQ", "F", "N3"):
        chain = [("M（M24apの本線）", f"{g}_PZ_M_{p}")]
        if g == "GM":
            chain += [("PA：決済順序と記帳順", f"GM_PZ_PA_{p}"), ("PB：＋介護の分類・F介護広基化", f"GM_PZ_PB_{p}")]
        chain += [("P：＋自己負担の非課税", f"{g}_PZ_P_{p}")]
        for label, run in chain:
            steps.append(dict(growth=g, policy=p, step=label, run=run, **{c: R.loc[run, c] for c in COLS}))
pd.DataFrame(steps).to_csv("Data/Stepwise_Change.csv", index=False, float_format="%.10g")

# household income split, 2027-55 sums and 2055 values
HH = ["household_accrual_income", "household_imputed_rent", "household_ledger_cash_current", "household_bond_coupon",
      "household_consumption_cash_income", "household_past_recovery", "household_uncollected_claim", "household_uncollected_clearing",
      "household_model_cash_resource"]
out = []
for run, x in A[A.condition.isin(["P"])].groupby("run"):
    x = x.set_index("year")
    out.append(dict(run=run, **{c + "_sum": x[c].sum() for c in HH}, **{c + "_2055": x[c].loc[2055] for c in HH},
                    household_receivable_stock_2055=x.household_receivable_stock.loc[2055]))
pd.DataFrame(out).to_csv("Data/Household_Income.csv", index=False, float_format="%.10g")

# non-creditable input tax in medical and long-term care (estimate, no feedback to the simulation)
N = ["nci_medical_total", "nci_medical_comp_low", "nci_medical_comp_high", "nci_medical_comp_frozen_low", "nci_medical_comp_frozen_high", "nci_care_total"]
ann = P[META + ["year", "medical_insurance_purchases", "patient_charge_total", "care_insurance_purchases", "care_household_purchases"] + N].copy()
for mode in ("", "_frozen"):
    ann[f"nci_medical_residual{mode}_low"] = ann.nci_medical_total - ann[f"nci_medical_comp{mode}_high"]
    ann[f"nci_medical_residual{mode}_high"] = ann.nci_medical_total - ann[f"nci_medical_comp{mode}_low"]
ann.to_csv("Data/Noncreditable_Tax_Annual.csv", index=False, float_format="%.10g")
value = [c for c in ann.columns if c.startswith("nci_")]
tot = ann.groupby(META)[value].sum().add_suffix("_sum").join(ann[ann.year == 2055].set_index(META)[value].add_suffix("_2055"))
tot.reset_index().to_csv("Data/Noncreditable_Tax_Summary.csv", index=False, float_format="%.10g")

# N3 corporate rate readings against the candidate (21.8 % effective)
dec = []
for g in ("GM", "G0"):
    ref = A[A.run == f"{g}_PZ_P_N3"].set_index("year")
    for code, label in (("PD20", "実効20%"), ("PNAT", "法定法人税率20%（地方税別途）"), ("PSTAT", "20%を合算の法定実効税率とする")):
        alt = A[A.run == f"{g}_PZ_{code}_N3"].set_index("year")
        tr, ta = ref.corporate_tax / ref.corp_taxable_proxy, alt.corporate_tax / alt.corp_taxable_proxy
        br, ba = ref.corp_taxable_proxy, alt.corp_taxable_proxy
        d = lambda c: (alt[c] - ref[c]).sum()
        dec.append(dict(growth=g, reading=label, run=f"{g}_PZ_{code}_N3", effective_rate_ref=tr.loc[2035], effective_rate_alt=ta.loc[2035],
                        corporate_tax_change=d("corporate_tax"), of_which_rate=((ta - tr) * br).sum(), of_which_base=(ta * (ba - br)).sum(),
                        central_change=d("corp_central"), local_change=d("corp_local"), income_tax_change=d("income_tax"),
                        consumption_tax_change=d("consumption_tax"),
                        other_tax_change=d("tax_total") - d("corporate_tax") - d("income_tax") - d("consumption_tax"),
                        tax_total_change=d("tax_total"), real_gdp_change=d("real_gdp"), government_debt_2055_change=(alt.government_debt - ref.government_debt).loc[2055],
                        identity_residual=d("corporate_tax") - ((ta - tr) * br).sum() - (ta * (ba - br)).sum()))
pd.DataFrame(dec).to_csv("Data/Corporate_Tax_Decomposition.csv", index=False, float_format="%.10g")

pd.set_option("display.width", 220)
print(pd.DataFrame(dec).drop(columns="run").round(4).T.to_string())
h = pd.DataFrame(out).set_index("run")
print(h[[c for c in h.columns if c.endswith("_sum")]].round(1).T[["GM_PZ_P_SQ", "GM_PZ_P_F", "GM_PZ_P_N3", "GM_CP_P_N3"]].to_string())
print("receivable 2055", h.household_receivable_stock_2055.round(2).to_dict())
t = tot.reset_index().set_index("run")
print(t[[c for c in t.columns if c.endswith("_sum")]].round(1).loc[[r for r in t.index if r.startswith(("GM_PZ", "G0_PZ"))]].T.to_string())
print(t[[c for c in t.columns if c.endswith("_2055")]].round(2).loc[["GM_PZ_P_SQ", "GM_PZ_P_F", "GM_PZ_P_N3"]].T.to_string())
