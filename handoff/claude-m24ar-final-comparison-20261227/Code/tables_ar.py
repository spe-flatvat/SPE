"""M24ar handoff tables from the aggregated annual tables (post-processing only, no model run).
usage (in the delivery directory): python -I -B Code/tables_ar.py ../claude-m24aq-cumulative-integration-20261227"""
import json, sys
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

P = A[A.condition != "M"].copy()
keys = [m[0] for m in METRICS]
# 2026 is the initial year (before any policy year); only the macro columns exist for it
B = pd.read_csv("Data/Base_Year_2026.csv")
MAP26 = dict(nominal_gdp="kernel.gdp_nominal")   # volume tables start in 2027; the kernel real_gdp of 2026 is on another basis
base = B[B.condition != "M"][META + ["year"]].copy()
for k, c in MAP26.items():
    base[k] = B.loc[base.index, c]
annual = pd.concat([base, P[META + ["year"] + keys]]).sort_values(["run", "year"])
annual.to_csv("Data/Public_Candidate_Annual.csv", index=False, float_format="%.10g")
rows = []
for run, x in P.groupby("run"):
    x = x.set_index("year")
    meta = dict(run=run, **{c: x[c].iloc[0] for c in META[1:]})
    for key, label, unit, kind in METRICS:
        rows.append(dict(meta, metric=key, label=label, unit=unit, kind=kind,
                         sum_2027_2055=x[key].sum() if kind == "flow" else "", value_2055=x[key].loc[2055]))
long = pd.DataFrame(rows)
long.to_csv("Data/Public_Candidate_Comparison.csv", index=False, float_format="%.10g")

SM = pd.read_csv("Data/Summary.csv").set_index("run")
HEAD = ["real_gdp_sum", "nominal_gdp_2055", "consumption_volume_sum", "household_consumption_cash_income_sum", "tax_total_sum",
        "social_contributions_sum", "government_debt_2055", "government_unpaid_2055", "social_funds_unpaid_2055",
        "financial_unpaid_2055", "corporate_unpaid_2055", "nfc_principal_arrears_2055", "negative_funding_cases_sum"]
last = P[P.year == 2055].set_index("run")
SM["nominal_gdp_2055"] = last.nominal_gdp
main = SM[(SM.condition == "P")][["growth", "scenario", "policy"] + HEAD].reset_index()
main.to_csv("Data/Mainline_24.csv", index=False, float_format="%.10g")

# crisis against the calm run of the same growth and policy (same code, same inputs)
rec = []
for run in SM[(SM.condition == "P") & (SM.scenario != "NONE")].index:
    g, c, cond, pol = run.split("_")
    x = A[A.run == run].set_index("year"); z = A[A.run == f"{g}_PZ_P_{pol}"].set_index("year")
    for m in ("real_gdp", "consumption_volume"):
        gap = x[m] / z[m] - 1
        trough = int(gap.idxmin())
        back = [y for y in gap.index if y >= trough and gap.loc[y] >= -0.005]
        rec.append(dict(run=run, growth=x.growth.iloc[0], scenario=x.scenario.iloc[0], policy=pol, metric=m,
                        lowest_gap_pct=100 * gap.min(), lowest_gap_year=trough, cumulative_difference_trn=(x[m] - z[m]).sum(),
                        gap_2055_pct=100 * gap.loc[2055], first_year_within_0_5pct_after_lowest=back[0] if back else ""))
pd.DataFrame(rec).to_csv("Data/Crisis_Recovery.csv", index=False, float_format="%.10g")

# social-insurance readings S0-S5 (M = the candidate P itself)
ss = SM[SM.condition.str.match(r"^P(S\d)?$")][["growth", "scenario", "condition", "policy"] + HEAD].reset_index()
ss["reading"] = ss.condition.map(lambda c: "M（候補Pそのもの）" if c == "P" else c[1:])
ss = ss[ss.run.map(lambda r: "_".join(r.split("_")[:2])).isin({"GM_PZ", "GM_CP", "G0_PZ"})]
ss.sort_values(["growth", "scenario", "policy", "reading"]).to_csv("Data/SS_Readings.csv", index=False, float_format="%.10g")

sens = []
for run in SM[SM.condition.isin(["PV2", "PD20", "PSTAT", "PNAT", "PC50", "PFA"])].index:
    g, c, cond, pol = run.split("_")
    ref = f"{g}_{c}_P_{pol}"
    sens.append(dict(run=run, reference=ref, condition=cond, **{m: SM.loc[run, m] for m in HEAD},
                     **{"diff_" + m: SM.loc[run, m] - SM.loc[ref, m] for m in HEAD}))
old = pd.read_csv(PREV / "Data/Summary.csv").set_index("run")
old["nominal_gdp_2055"] = pd.read_csv(PREV / "Data/Annual_Comparison.csv", low_memory=False).query("year == 2055").set_index("run").nominal_gdp
for g in ("GM", "G0"):
    run, ref = f"{g}_PZ_P_N3", f"{g}_PZ_P_N3"
    sens.append(dict(run=f"M24aq:{run}（旧診断：一律55%）", reference=ref, condition="OLD55", **{m: old.loc[run, m] for m in HEAD},
                     **{"diff_" + m: old.loc[run, m] - SM.loc[ref, m] for m in HEAD}))
pd.DataFrame(sens).to_csv("Data/Sensitivity.csv", index=False, float_format="%.10g")

# same conditions as M24aq: SQ and F should reproduce, N3 differs by the co-payment reading
same = []
for run in SM.index.intersection(old.index):
    cols = [c for c in SM.columns if c in old.columns and c.endswith(("_sum", "_2055"))]
    a_, b_ = pd.to_numeric(SM.loc[run, cols], errors="coerce"), pd.to_numeric(old.loc[run, cols], errors="coerce")
    d_ = (a_ - b_).abs()
    same.append(dict(run=run, policy=run.split("_")[-1], columns=len(cols), max_abs_difference=d_.max(), column=d_.idxmax()))
pd.DataFrame(same).to_csv("Results/Reproduction_vs_M24aq.csv", index=False, float_format="%.6g")

fc = [c for c in SM.columns if c.startswith("f_")]
SM[(SM.policy == "F") & (SM.condition.isin(["P", "PFA"]))][["growth", "scenario", "condition"] + fc].reset_index().to_csv(
    "Data/F_Allocation_Summary.csv", index=False, float_format="%.10g")

HH = ["household_accrual_income", "household_imputed_rent", "household_ledger_cash_current", "household_bond_coupon",
      "household_consumption_cash_income", "household_past_recovery", "household_uncollected_claim", "household_uncollected_clearing",
      "household_model_cash_resource"]
out = []
for run, x in A[A.condition == "P"].groupby("run"):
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


# RP-024 hand-over: every value with its definition, and the machine-readable data for a viewer
D = pd.DataFrame([dict(metric=k, label=l, unit=u, kind=kd) for k, l, u, kd in METRICS])
prev_def = pd.read_csv(PREV / "Data/RP024_Definitions.csv").set_index("metric").definition
D["definition"] = D.metric.map(prev_def)
D.to_csv("Data/RP024_Definitions.csv", index=False)
v = long.copy()
v["source"] = "M24ar（2026-12-27）、比較本線候補P、自己検査のみ"
v["status"] = "候補値（未検算・未採用）"
v.to_csv("Data/RP024_Values.csv", index=False, float_format="%.10g")

series = {}
for run, x in annual.groupby("run"):
    x = x.set_index("year").reindex(range(2026, 2056))
    series[run] = dict(meta={c: str(x[c].dropna().iloc[0]) for c in META[1:]},
                       values={k: [None if pd.isna(q) else round(float(q), 4) for q in x[k]] for k in keys})
ui = dict(schema="spe-m24ar-ui-1", status="candidate values, self-checked only, not independently verified, not adopted",
          years=list(range(2026, 2056)), metrics=D.fillna("").to_dict("records"), runs=series)
json.dump(ui, open("Data/UI_Data_M24ar.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("annual", len(annual), "runs", len(series), "metrics", len(D))
