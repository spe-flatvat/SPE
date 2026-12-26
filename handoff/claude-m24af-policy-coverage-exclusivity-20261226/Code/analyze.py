#!/usr/bin/env python3
"""M24af analysis. usage: python3 -I -B analyze.py RUNS_DIR OUT_DIR   (RUNS_DIR has X_<tag>/; writes OUT_DIR/{Data,Results})."""
import sys
from pathlib import Path
import pandas as pd

RUNS, OUT = Path(sys.argv[1]), Path(sys.argv[2])
CASES = {  # case: (tag, policy, basis)
 "SQ_base": ("AE_SQV", "SQ", "S+V"), "F_base": ("AE_SFV", "F", "S+V"), "N3_base": ("AE_SNV", "N3", "S+V"),
 "SQ_fix": ("AF_CQ", "SQ", "非課税分離"), "F_fix": ("AF_CF", "F", "非課税分離＋広基化(教育・賃貸)"), "N3_fix": ("AF_CNI", "N3", "非課税分離＋所得課税100%"),
 "F_sep_only": ("AF_CFNB", "F", "非課税分離のみ"), "N3_sep_only": ("AF_CN", "N3", "非課税分離のみ"),
 "N3_pit_only": ("AF_NI", "N3", "所得課税100%のみ"), "N3_fix_pit50": ("AF_CNIH", "N3", "非課税分離＋所得課税50%（感度）")}
SQREF = {c: ("SQ_fix" if b != "S+V" else "SQ_base") for c, (_, _, b) in CASES.items()}
(OUT / "Data").mkdir(parents=True, exist_ok=True); (OUT / "Results").mkdir(parents=True, exist_ok=True)

def rd(tag, name):
    p = RUNS / ("X_" + tag) / name
    return pd.read_csv(p) if p.exists() else None
def yr(tag, name):
    d = rd(tag, name)
    return None if d is None or not len(d) else d.set_index("year")
def col(d, n, idx, default=0.0):
    if d is None or n not in d: return pd.Series(default, index=idx)
    return d[n].reindex(idx).fillna(default)

idx = pd.RangeIndex(2027, 2056)
ANN, ACT = {}, {}
for c, (t, pol, basis) in CASES.items():
    k, v = yr(t, "Kernel_ON_Annual.csv"), yr(t, "Volume_Measure_Annual.csv")
    fs = rd(t, "Fiscal_Source_Components.csv").groupby("year").sum(numeric_only=True)
    cash, cr = yr(t, "Cash_Annual.csv"), yr(t, "Credit_Annual.csv")
    kf = rd(t, "Kernel_ON_Fiscal.csv"); kf = kf[kf.scope == "GENERAL_GOVERNMENT"].set_index("year") if "GENERAL_GOVERNMENT" in set(kf.scope) else kf.groupby("year").sum(numeric_only=True)
    pub = rd(t, "Public_SS_Annual.csv").groupby("year")[["cash_benefits_accrued", "in_kind_accrued"]].sum()
    reb = yr(t, "Rebate_Ledger.csv")
    a = pd.DataFrame(index=idx); a.index.name = "year"
    a.insert(0, "case", c)
    a["nominal_gdp"] = col(v, "gdp_nominal", idx); a["real_gdp_constant_price"] = col(v, "real_gdp_constant_price", idx)
    a["household_consumption_nominal"] = col(v, "market_consumption_nominal", idx); a["household_consumption_volume"] = col(v, "market_volume_constant_price", idx)
    a["household_cash_disposable"] = col(k, "HH_disposable", idx)
    for n in ("income_tax", "consumption_tax", "corporate_tax", "other_tax", "social_contributions"):
        a[n + "_accrued"] = col(fs, n, idx)
    a["social_cash_benefits"] = col(pub, "cash_benefits_accrued", idx); a["social_in_kind_benefits"] = col(pub, "in_kind_accrued", idx)
    a["government_transfer_to_social_security"] = col(fs, "transfer_in", idx)
    a["rebate_paid"] = col(reb, "paid", idx)
    a["government_bond_net_issuance"] = col(kf, "net_issuance", idx); a["government_bond_redemption"] = col(kf, "net_redemption", idx)
    a["government_uncovered_need"] = col(kf, "uncovered_need", idx); a["government_debt"] = col(k, "gg_debt", idx)
    a["employed_persons"] = col(k, "labor", idx); a["capital_close"] = col(k, "capital_close", idx)
    a["capacity"] = col(k, "capacity", idx); a["formation_real"] = col(k, "formation_real", idx)
    a["firm_investment_nominal"] = col(k, "I_firm", idx)
    a["unpaid_claims_close_all_sectors"] = col(cash, "payables_close", idx); a["new_unpaid_all_sectors"] = col(cash, "new_unpaid", idx)
    a["government_deposit_end"] = col(cash, "dep_GOV", idx); a["row_unpaid_payable_close"] = col(cash, "pay_ROW", idx)
    a["nfc_deposit_end"] = col(k, "DEP_NFC", idx); a["household_deposit_end"] = col(k, "DEP_HH", idx)
    a["nfc_credit_approved"] = col(cr, "approved_nfc", idx); a["credit_rejected"] = col(cr, "rejected", idx)
    a["row_payable"] = col(k, "AP_ROW", idx); a["row_deposit_end"] = col(k, "DEP_ROW", idx)
    a["unrealised_household_demand"] = col(k, "RAT_unrealised_C_hh", idx)
    ANN[c] = a

    # ---- activation ledger (policy-specific mechanisms; 0 = not activated) ----
    pt, sb, sp = yr(t, "Policy_Tax.csv"), yr(t, "SS_Burden_Annual.csv"), yr(t, "SS_Policy_Annual.csv")
    pit, cb, corp = yr(t, "Personal_Tax.csv"), rd(t, "Common_Base_Annual.csv"), rd(t, "Corporate_Tax_Diagnostic.csv")
    z = pd.DataFrame(index=idx); z.index.name = "year"
    z.insert(0, "case", c); z.insert(1, "policy", pol)
    z["vat_rate_standard"] = col(pt, "rate_standard", idx); z["vat_rate_food"] = col(pt, "rate_food", idx)
    z["n3_vat_review_reason"] = col(pt, "n3_reason", idx, "")
    z["consumer_price_factor"] = col(pt, "price_factor", idx)
    z["F_medical_broadening_output_tax"] = col(pt, "medical_output_vat", idx); z["F_medical_input_credit"] = col(pt, "medical_input_credit", idx)
    z["F_medical_net_payable"] = col(pt, "medical_credit_net_payable", idx)
    for cls in ("EDU", "RENT", "FIN"):
        s = None if cb is None else cb[cb.cls == cls].set_index("year")
        z[f"exempt_{cls}_base_separated"] = col(s, "base", idx)
        z[f"exempt_{cls}_tax_removed_at_policy_rate"] = col(s, "removed_tax", idx)
        z[f"exempt_{cls}_tax_held_at_SQ_rate"] = col(s, "moved_to_remainder", idx)
        z[f"F_broadening_{cls}_net_payable"] = col(s, "net_payable", idx)
    z["household_premium_relief"] = col(sb, "relief", idx)
    z["net_treasury_change_relief_minus_copay_return"] = sum(col(sb, "treasury_change_" + s, idx) for s in ("PEN", "MED", "LTC", "OTH"))
    z["patient_effective_share"] = col(sb, "patient_share", idx)
    z["patient_extra_paid_by_household"] = col(sb, "patient_extra", idx)
    z["copay_public_return_to_treasury"] = col(sb, "copay_public_return", idx); z["copay_premium_return_to_payers"] = col(sb, "copay_premium_return", idx)
    z["pension_recipient_ratio"] = col(sp, "recipient_ratio", idx, 1.0)
    z["pension_benefit_after"] = col(sp, "pension_after", idx)
    z["N3_income_tax_WAGE"] = col(pit, "n3_WAGE", idx); z["N3_income_tax_BUSINESS"] = col(pit, "n3_BUSINESS", idx); z["N3_income_tax_FIN"] = col(pit, "n3_FIN", idx)
    z["existing_income_tax_displaced"] = col(pit, "displaced", idx); z["personal_tax_accrued"] = col(pit, "accrued", idx)
    z["personal_tax_transition"] = col(pit, "transition", idx); z["personal_tax_coverage"] = col(pit, "coverage", idx)
    z["F_rebate_paid"] = col(reb, "paid", idx)
    for n in ("surcharge", "hyper_tax_change"):
        z["corporate_" + n] = 0.0 if corp is None else corp.groupby("year")[n].sum().reindex(idx).fillna(0.0)
    ACT[c] = z

for a in ANN.values():
    a["tax_total_to_nominal_gdp"] = a[["income_tax_accrued", "consumption_tax_accrued", "corporate_tax_accrued", "other_tax_accrued"]].sum(axis=1) / a.nominal_gdp
A = pd.concat(ANN.values()); Z = pd.concat(ACT.values())
A.to_csv(OUT / "Data/Annual_Comparison.csv", float_format="%.10g")
Z.to_csv(OUT / "Data/Activation_Ledger.csv", float_format="%.10g")

FLOW = [n for n in A.columns if n != "case" and not n.endswith(("_end", "_close", "_close_all_sectors", "_debt", "_persons", "_payable", "capacity", "_payable_close", "_to_nominal_gdp"))]
rows = []
for c, a in ANN.items():
    for label, s in (("2045", a.loc[2045]), ("2055", a.loc[2055]), ("cum2027_2055", a[FLOW].sum())):
        r = {"case": c, "period": label}; r.update({n: s[n] for n in a.columns if n != "case" and n in s.index}); rows.append(r)
pd.DataFrame(rows).to_csv(OUT / "Data/Selected_and_Cumulative.csv", index=False, float_format="%.10g")

# contribution of each correction (chain) and policy difference against SQ on the same basis
def pair(name, hi, lo):
    d = ANN[hi].drop(columns="case") - ANN[lo].drop(columns="case")
    out = []
    for label, s in (("2045", d.loc[2045]), ("2055", d.loc[2055]), ("cum2027_2055", d[[n for n in FLOW]].sum())):
        r = {"contribution": name, "minus": f"{hi} - {lo}", "period": label}; r.update(s.to_dict()); out.append(r)
    return out
dec = (pair("非課税分離(SQ)", "SQ_fix", "SQ_base") + pair("非課税分離(F)", "F_sep_only", "F_base") + pair("広基化 教育・賃貸(F)", "F_fix", "F_sep_only")
       + pair("非課税分離(N3)", "N3_sep_only", "N3_base") + pair("所得課税100%(N3、分離後)", "N3_fix", "N3_sep_only")
       + pair("所得課税100%(N3、分離前)", "N3_pit_only", "N3_base") + pair("対象50%と100%の差(N3)", "N3_fix_pit50", "N3_fix"))
pd.DataFrame(dec).to_csv(OUT / "Data/Correction_Contributions.csv", index=False, float_format="%.10g")
diff = []
for c in CASES:
    if CASES[c][1] == "SQ": continue
    diff += [dict(r, contribution="政策差") for r in pair("政策差", c, SQREF[c])]
pd.DataFrame(diff).to_csv(OUT / "Data/Policy_Differences_vs_SQ.csv", index=False, float_format="%.10g")

# activation summary: first / last year with a non-zero amount, and cumulative amount
TOL = 1e-12
EXCL = ("case", "policy", "n3_vat_review_reason", "vat_rate_standard", "vat_rate_food", "consumer_price_factor", "patient_effective_share", "pension_recipient_ratio", "pension_benefit_after", "personal_tax_accrued", "personal_tax_coverage", "personal_tax_transition")
summ = []
base_share = ACT["SQ_base"].patient_effective_share.iloc[0]
for c, z in ACT.items():
    for n in z.columns:
        if n in EXCL: continue
        on = z.index[z[n].abs() > TOL]
        summ.append(dict(case=c, policy=CASES[c][1], mechanism=n, first_year=on.min() if len(on) else "", last_year=on.max() if len(on) else "", cumulative=z[n].sum(), active_years=len(on)))
    for n, ref in (("patient_effective_share", base_share), ("pension_recipient_ratio", 1.0)):
        on = z.index[(z[n] - ref).abs() > 1e-12]
        summ.append(dict(case=c, policy=CASES[c][1], mechanism=n + "_differs_from_current", first_year=on.min() if len(on) else "", last_year=on.max() if len(on) else "", cumulative="", active_years=len(on)))
S = pd.DataFrame(summ); S.to_csv(OUT / "Data/Activation_Summary.csv", index=False, float_format="%.10g")

# ---- checks ----
checks = []
def chk(i, name, value, tol, ok):
    checks.append(dict(id=i, check=name, value=value, tolerance=tol, result="PASS" if ok else "FAIL"))
def same(a, b):
    n = d = 0
    for f in sorted((RUNS / ("X_" + a)).rglob("*.csv")):
        n += 1; g = RUNS / ("X_" + b) / f.relative_to(RUNS / ("X_" + a))
        d += (not g.exists()) or f.read_bytes() != g.read_bytes()
    return n, d
for i, (a, b) in enumerate((("AE_SQV", "AF_OFFQ"), ("AE_SFV", "AF_OFFF"), ("AE_SNV", "AF_OFFN")), 1):
    n, d = same(a, b); chk(f"C0{i}", f"OFF regression {b} vs M24ae {a}: differing CSV of {n}", d, 0, n == 100 and d == 0)
def fnonzero(cases, cols):
    return max(float(ACT[c][cols].abs().to_numpy().max()) for c in cases)
SQc = [c for c in CASES if CASES[c][1] == "SQ"]; Fc = [c for c in CASES if CASES[c][1] == "F"]; N3c = [c for c in CASES if CASES[c][1] == "N3"]
F_ONLY = ["F_medical_broadening_output_tax", "F_medical_net_payable", "F_broadening_EDU_net_payable", "F_broadening_RENT_net_payable", "F_broadening_FIN_net_payable", "F_rebate_paid", "corporate_surcharge", "corporate_hyper_tax_change"]
N3_ONLY = ["N3_income_tax_WAGE", "N3_income_tax_BUSINESS", "N3_income_tax_FIN", "existing_income_tax_displaced"]
x = fnonzero(SQc + N3c, F_ONLY); chk("C04", "F-only mechanisms zero in SQ and N3 (trn)", x, TOL, x <= TOL)
x = fnonzero(SQc + Fc, N3_ONLY); chk("C05", "N3 income tax zero in SQ and F (trn)", x, TOL, x <= TOL)
x = max((ACT[c].pension_recipient_ratio - 1).abs().max() for c in SQc + Fc); chk("C06", "pension age change absent in SQ and F (recipient ratio - 1)", x, TOL, x <= TOL)
x = fnonzero(SQc, ["household_premium_relief", "patient_extra_paid_by_household"]); chk("C07", "no premium relief / copay change in SQ (trn)", x, TOL, x <= TOL)
def first(c, n):
    z = ACT[c]; on = z.index[z[n].abs() > TOL]; return int(on.min()) if len(on) else None
T = [("F_fix", "household_premium_relief", 2028), ("N3_fix", "household_premium_relief", 2027), ("F_fix", "patient_extra_paid_by_household", 2028),
     ("N3_fix", "patient_extra_paid_by_household", 2033), ("F_fix", "F_medical_net_payable", 2033), ("F_fix", "F_broadening_EDU_net_payable", 2033),
     ("F_fix", "F_broadening_RENT_net_payable", 2033), ("N3_fix", "N3_income_tax_WAGE", 2027)]
bad = [(c, n, first(c, n), y) for c, n, y in T if first(c, n) != y]
chk("C08", "first activation year of each policy mechanism equals the stated timing (mismatches)", len(bad), 0, not bad)
x = min(int(ACT["N3_fix"].index[ACT["N3_fix"].pension_recipient_ratio < 1 - 1e-12].min()), 9999); chk("C09", "N3 pension age change starts 2033 (year)", x, 2033, x == 2033)
x = fnonzero(["SQ_fix"], [f"exempt_{c}_tax_removed_at_policy_rate" for c in ("EDU", "RENT", "FIN")]); 
d = max((ACT["SQ_fix"][f"exempt_{c}_tax_removed_at_policy_rate"] - ACT["SQ_fix"][f"exempt_{c}_tax_held_at_SQ_rate"]).abs().max() for c in ("EDU", "RENT", "FIN"))
chk("C10", "SQ separation: tax removed = tax held, direct revenue adjustment is zero (trn)", d, 0.0, d == 0.0)
cb = rd("AF_CF", "Common_Base_Annual.csv")
g = cb.groupby("year").adjust_total.first(); s = cb.groupby("year")[["moved_to_remainder", "removed_tax", "net_payable"]].sum()
d = float((s.moved_to_remainder - s.removed_tax + s.net_payable - g).abs().max()); chk("C11", "F base adjustment = held - removed + new net (trn)", d, 1e-10, d <= 1e-10)
d = float((cb.net_payable - (cb.output_tax - cb.input_credit)).abs().max()); chk("C12", "broadening net = output tax - input credit, no double credit (trn)", d, 1e-10, d <= 1e-10)
x = fnonzero(Fc, ["F_broadening_FIN_net_payable"]); chk("C13", "financial services stay exempt in F (trn)", x, TOL, x <= TOL)
# counterparties of household relief and copay (SS burden rows)
m = 0.0
for c, (t, pol, _) in CASES.items():
    sb = yr(t, "SS_Burden_Annual.csv")
    if sb is None: continue
    hh = sum(sb["household_change_" + s] for s in ("PEN", "MED", "LTC", "OTH")); em = sum(sb["employer_change_" + s] for s in ("PEN", "MED", "LTC", "OTH"))
    tr = sum(sb["treasury_change_" + s] for s in ("PEN", "MED", "LTC", "OTH"))
    # household + employer + treasury changes = revision - copay public/premium return (relief only moves burden between household and treasury)
    rev = sb.revision_total_MED + sb.revision_total_LTC
    m = max(m, float((hh + em + tr - (rev - sb.copay_public_return - sb.copay_premium_return)).abs().max()))
chk("C14", "premium burden identity: household+employer+treasury = revision - copay return (trn)", m, 1e-9, m <= 1e-9)
it = max(rd(t, "Iterations.csv").iteration.max() for t, _, _ in CASES.values()); chk("C15", "maximum solver iterations (ceiling 1800)", int(it), 1800, it <= 1800)
last = max(rd(t, "Iterations.csv").groupby("year").tail(1)[["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual"]].abs().max().max() for t, _, _ in CASES.values())
chk("C16", "last-iteration residual max (all years, all cases)", last, 1e-8, last <= 1e-8)
d = max(float((ANN[c].real_gdp_constant_price - ANN[c].capacity).abs().max()) for c in CASES); chk("C17", "constant-price real GDP = capacity (price/volume consistency, trn)", d, 1e-8, d <= 1e-8)
x = min(float(ANN[c].unrealised_household_demand.min()) for c in CASES); chk("C18", "supply constraint binds: minimum unrealised household demand (trn, >0)", x, 0, x > 0)
d = 0.0
for c, (t, _, _) in CASES.items():
    pt = yr(t, "Policy_Tax.csv"); v = yr(t, "Volume_Measure_Annual.csv")
    d = max(d, float((pt.price_factor.loc[2027:] - v.price_factor.loc[2027:]).abs().max()))
chk("C19", "consumer price factor identical in tax and volume ledgers", d, 1e-12, d <= 1e-12)
L = {2027: 0.0275, 2028: 0.01, 2029: 0.0625}
d = max(abs(ACT[c].vat_rate_food[y] - (min(0.01, r) if CASES[c][1] == "F" else r)) for c in CASES for y, r in L.items())
chk("C20", "temporary food VAT 2027-29: SQ and N3 = statute (month-weighted), F = lower of own path and statute (no double cut)", d, 1e-12, d <= 1e-12)
pd.DataFrame(checks).to_csv(OUT / "Results/Checks.csv", index=False, float_format="%.6g")
print(pd.DataFrame(checks).to_string(index=False))
if bad: print("timing mismatches", bad)
