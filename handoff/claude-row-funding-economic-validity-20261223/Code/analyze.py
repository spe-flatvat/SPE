"""usage: analyze.py <inputs_dir> <out_dir>. Deterministic; fixed inputs only; fixed-input comparisons are NOT endogenous effects."""
import sys, os, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, contract as K
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rws):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rws)
Rd = lambda tag, rel: C.rows(inp, tag, rel)
A = {(r["case"], int(r["year"])): r for r in Rd("w6", "Results/Annual.csv")}
D = {(r["case"], int(r["year"])): r for r in Rd("w6", "Results/Annual_Differences.csv")}
EF = {(r["case"], int(r["year"])): r for r in Rd("w5b", "Results/Annual.csv")}
cases = sorted(set(c for c, y in A)); REF = {c: A[(c, 2026)]["reference"] for c in cases}
VARS = ["real_gdp", "I_firm", "HH_disposable", "cash_delivery_household_consumption", "capital_close", "closing_hh_deposit", "closing_nfc_deposit", "principal_nfc", "arrears_nfc_close", "demand_nfc", "approved_nfc", "executed_nfc", "uncovered_need", "closing_export_claim", "export_old_recovery", "repayment_funds_nfc"]
def lv(c, y, k): v = A[(c, y)].get(k); return None if v in ("", None) else float(v)
def df(c, y, k): v = D[(c, y)].get(k); return None if v in ("", None) else float(v)
def ref(c, y, k):
    a, d = lv(c, y, k), df(c, y, k); return None if a is None or d is None else a - d
rows0 = []
for c in cases:
    mx = 0.0; n = 0
    for y in range(2026, 2056):
        for k in ("real_gdp", "I_firm", "capital_close", "closing_hh_deposit", "closing_nfc_deposit", "export_old_recovery", "closing_export_claim", "principal_nfc"):
            r_ = ref(c, y, k); e = EF.get((REF[c], y)); ev = None if e is None or e.get(k) in ("", None) else float(e[k])
            if r_ is not None and ev is not None: mx = max(mx, abs(r_ - ev)); n += 1
    rows0.append([c, REF[c], n, mx])
W("Reference_Validation.csv", ["case", "reference", "compared_cells", "max_abs_diff_derived_vs_reference_Annual"], rows0)
THR = 1e-6; rows1 = []
for c in cases:
    for k in VARS:
        fy = None
        for y in range(2026, 2056):
            d = df(c, y, k)
            if d is not None and abs(d) > THR: fy = y; break
        rows1.append([c, k, fy if fy else "NONE", df(c, fy, k) if fy else "", "ACCOUNTING_POSITION_OR_STOCK" if k in ("closing_hh_deposit", "closing_nfc_deposit", "closing_export_claim", "export_old_recovery", "principal_nfc", "arrears_nfc_close", "repayment_funds_nfc") else "BEHAVIOURAL_OR_OUTCOME"])
W("First_Divergence.csv", ["case", "variable", "first_year_abs_diff_gt_1e-6", "diff_at_first_year", "class"], rows1)
TC = ["RF_BOTH", "RF_KIND", "RF_NONE", "RF_BANK", "RF_BOTH_5", "RF_BOTH_30"]; rows2 = []
for c in TC:
    for y in range(2039, 2056):
        for k in VARS:
            if lv(c, y, k) is not None: rows2.append([c, y, k, lv(c, y, k), ref(c, y, k), df(c, y, k)])
W("Trace_Cases.csv", ["case", "year", "variable", "case_level", "reference_level_derived", "difference"], rows2)
rows3 = []; CC = ["RF_SQ", "RF_F", "RF_N3", "RF_BOTH", "RF_BOTH_5", "RF_BOTH_30", "RF_KIND", "RF_BOTH_08", "RF_BOTH_09"]
for c in CC:
    for y in range(2039, 2056):
        rec, cp, pp = lv(c, y, "export_old_recovery"), lv(c, y, "coupon_paid") or 0.0, lv(c, y, "principal_paid") or 0.0; rr = ref(c, y, "export_old_recovery")
        pool = rec + cp + pp; dpool = pool - rr
        rows3.append([c, y, rec, cp, pp, rr, pool, dpool, 0.0, dpool, "POOL_CHANGE_NOT_EXPLAINED_BY_REALLOCATION" if abs(dpool) > 1e-6 else "POOL_UNCHANGED"])
W("Pool_Reallocation.csv", ["case", "year", "old_recovery_case", "coupon_paid", "principal_paid", "old_recovery_reference", "pool_case", "pool_change_vs_reference", "explained_by_reallocation", "unexplained_change", "status"], rows3)
rows4 = []
for c in ["RF_BOTH", "RF_KIND", "RF_BOTH_30"]:
    for lab, getter in (("case", lambda y, k, c=c: lv(c, y, k)), ("reference", lambda y, k, c=c: ref(c, y, k))):
        for y in range(2039, 2056):
            dep, dem, ap, un, I = getter(y, "closing_nfc_deposit"), getter(y, "demand_nfc"), getter(y, "approved_nfc"), getter(y, "uncovered_need"), getter(y, "I_firm")
            prev = getter(y - 1, "closing_nfc_deposit"); use = K.usable_opening_deposit(prev, 0.0, 0.0); sf = (ref(c, y, "I_firm") - I) if lab == "case" else None
            rows4.append([c, lab, y, dep, dem, ap, un, I, K.idle_cash_with_credit_demand(dep, dem, 1e-6), use, sf, (min(use, sf) / sf if sf and sf > 1e-6 and use is not None else "")])
W("Idle_Cash_Credit.csv", ["case", "side", "year", "closing_nfc_deposit", "credit_demand", "approved", "uncovered_need", "I_firm", "idle_cash_with_credit_demand", "prev_year_deposit_as_usable_upper_bound", "investment_shortfall_vs_reference", "upper_bound_coverage_of_shortfall(FIXED_INPUT_SCALE_NOT_A_SIMULATION)"], rows4)
rows5 = []
for c in ["RF_BOTH_5", "RF_BOTH", "RF_BOTH_30", "RF_KIND", "RF_NONE", "RF_BANK", "RF_SQ", "RF_F", "RF_N3"]:
    ys = list(range(2042, 2056)); ci = [lv(c, y, "I_firm") for y in ys]; ri = [ref(c, y, "I_firm") for y in ys]
    rows5.append([c, A[(c, 2026)]["funding_mode"], A[(c, 2026)]["wish"], sum(1 for v in ci if v < 1), sum(1 for v in ri if v < 1), K.shortfall_ratio(ci, ri), df(c, 2055, "real_gdp"), df(c, 2055, "capital_close"), "SHORTFALL_SATURATES_NEAR_80PCT_OF_REFERENCE_INVESTMENT_NOT_ZERO"])
W("Investment_Floor.csv", ["case", "mode", "wish", "years_case_I_below_1_in_2042_55", "years_reference_I_below_1", "mean_shortfall_ratio_2042_55(1=switched off)", "gdp_diff_2055", "capital_diff_2055", "note"], rows5)
rows6 = []
for c in ["RF_BOTH", "RF_KIND", "RF_BOTH_5", "RF_BOTH_30"]:
    for y in range(2042, 2056):
        g, k_ = df(c, y, "real_gdp"), df(c, y, "capital_close"); rg, rk = ref(c, y, "real_gdp"), ref(c, y, "capital_close")
        rows6.append([c, y, g, k_, g / k_ if k_ and abs(k_) > 1e-6 else "", rg / rk if rk else "", df(c, y, "I_firm")])
W("GDP_Capital_Link.csv", ["case", "year", "gdp_diff", "capital_diff", "gdp_diff_over_capital_diff", "reference_gdp_over_capital", "I_firm_diff"], rows6)
F = Rd("w6", "Results/Funding.csv"); H = Rd("w6", "Results/Bond_Cohorts.csv"); X = Rd("w6", "Results/Export_Claim_Journal.csv")
fl = lambda r, k: float(r[k] or 0)
FC = [r for r in F if r["mode"] == "CASH"]
m1 = max(abs(fl(r, "issue") - fl(r, "hh_cash_debit")) + abs(fl(r, "issue") - fl(r, "row_cash_receipt")) + abs(fl(r, "issue") - fl(r, "nfc_cash_credit")) for r in FC)
m2 = max(abs(fl(r, "opening_reservation") - fl(r, "issue") - fl(r, "refund")) for r in FC)
m3 = max(abs(K.cohort_roll(fl(r, "opening"), fl(r, "issue"), fl(r, "principal_paid"), fl(r, "valuation")) - fl(r, "closing")) for r in H)
m4 = max(abs(fl(r, "residual")) for r in X)
W("Funding_Identity.csv", ["identity", "rows", "max_abs_residual"], [["cash issue: issue = household debit = ROW receipt = NFC credit", len(FC), m1], ["reservation - issue = refund", len(FC), m2], ["bond cohort roll via contract.cohort_roll", len(H), m3], ["export claim journal residual", len(X), m4]])
cur = Rd("oi", "Data/Currency_Sector_Maturity.csv"); oth = sum(float(r["value_trn"]) for r in cur if r["side"] == "assets" and r["sector"] == "others" and r["maturity"] == "all")
iip = {(r["side"], r["instrument"]): float(r["2025_end_trn"]) for r in Rd("oi", "Data/Opening_IIP.csv")}; obs = float(Rd("oi", "Results/Observed_IIP_2025_Changes.csv")[2]["observed_transactions"])
rows8 = []
for c in ("RF_BOTH_5", "RF_BOTH", "RF_BOTH_30"):
    w_ = float(A[(c, 2026)]["wish"]); h0 = lv(c, 2039, "opening_hh_deposit"); cum = max(lv(c, y, "hh_bond_face") or 0 for y in range(2039, 2056))
    rows8.append([c, w_, h0, w_ / h0, cum, cum / lv(c, 2055, "closing_hh_deposit"), w_ / obs, cum / iip[("assets", "published_total")], cum / oth, "wish=ASSUMED; opening deposit=MODEL; observed 2025 net external asset transactions 29.684, IIP assets 1805.634 and the 'others' currency-table assets are REFERENCE SCALES ONLY; household share of 'others' UNID"])
W("Asset_Choice_Scale.csv", ["case", "annual_wish_assumed", "hh_opening_deposit_2039_model", "wish_over_deposit", "max_bond_face_held_by_HH", "bond_over_2055_hh_deposit", "wish_over_observed_2025_net_acquisition", "bond_over_published_IIP_assets", "bond_over_others_currency_table_assets", "status"], rows8)
rows9 = []
for c in ("RF_BOTH", "RF_BOTH_30"):
    for y in range(2039, 2056):
        cp, pp, rec = lv(c, y, "coupon_paid") or 0.0, lv(c, y, "principal_paid") or 0.0, lv(c, y, "export_old_recovery"); pool = cp + pp + rec; dues = {"coupon": cp, "redemption": pp, "old": lv(c, y, "opening_export_claim")}
        for lab, res in (("COUPON_FIRST(Work)", K.settle_priority(pool, dues, ["coupon", "redemption", "old"])), ("OLD_CLAIMS_FIRST", K.settle_priority(pool, dues, ["old", "coupon", "redemption"])), ("PRO_RATA", K.settle_pro_rata(pool, dues))):
            rows9.append([c, y, lab, pool, res["paid"]["coupon"], res["paid"]["redemption"], res["paid"]["old"], res["arrears"]["coupon"] + res["arrears"]["redemption"], res["unused"], "FIXED_INPUT_COMPARISON_NOT_ENDOGENOUS; dues of old claims = opening claim stock; order is a diagnostic condition"])
W("Priority_Comparison.csv", ["case", "year", "order", "pool", "coupon_paid", "redemption_paid", "old_claims_paid", "bond_arrears_created", "unused", "status"], rows9)
mxc = mxp = 0.0; nrep = 0
for c in CC:
    for y in range(2039, 2056):
        cd = sum(fl(r, "coupon_accrued") + fl(r, "coupon_arrears_open") for r in H if r["case"] == c and int(r["year"]) == y); pd = sum(fl(r, "principal_due") for r in H if r["case"] == c and int(r["year"]) == y)
        cp, pp, rec = lv(c, y, "coupon_paid") or 0.0, lv(c, y, "principal_paid") or 0.0, lv(c, y, "export_old_recovery")
        s = K.settle_priority(cp + pp + rec, {"coupon": cd, "redemption": pd, "old": lv(c, y, "opening_export_claim")}, ["coupon", "redemption", "old"])
        mxc = max(mxc, abs(s["paid"]["coupon"] - cp)); mxp = max(mxp, abs(s["paid"]["redemption"] - pp)); nrep += 1
W("Replay_Check.csv", ["check", "case_years", "max_abs_diff"], [["coupon paid: contract.settle_priority vs Work", nrep, mxc], ["principal paid: contract.settle_priority vs Work", nrep, mxp]])
rows11 = []
for c in ("RF_BOTH", "RF_BOTH_08", "RF_BOTH_09"):
    rows11.append([c, A[(c, 2026)]["seed"], lv(c, 2041, "real_gdp"), df(c, 2041, "real_gdp"), lv(c, 2055, "real_gdp"), df(c, 2055, "real_gdp"), lv(c, 2041, "principal_nfc"), lv(c, 2041, "I_firm"), "STATIC_DIAGNOSTIC: each initial multiplier is its own reference; no branch preferred; not a resolution"])
W("Branch_2041_Static.csv", ["case", "initial_multiplier", "gdp_2041", "gdp_diff_2041_vs_own_reference", "gdp_2055", "gdp_diff_2055_vs_own_reference", "principal_paid_nfc_2041", "I_firm_2041", "status"], rows11)
W("Candidate_Evaluation.csv", ["candidate", "evidence", "economic_reading", "status"], [
    ["M1 investment funds exclude idle year-end corporate deposits (corporate cash held while credit is demanded)", "Idle_Cash_Credit.csv", "validity problem in the fund-circulation structure, not in the asset-choice assumption; candidate pure fn contract.usable_opening_deposit", "LIMITED STOP: native investment/credit rule not in fixed inputs; limited-ON test needs Owner approval; not adopted"],
    ["M2 15/30 saturation: investment shortfall ratio 0.80 at both 15 and 30 (0.18 at 5)", "Investment_Floor.csv", "not an issuance cap (issue fully executed at 5, 15, 30) and not household or ROW capacity; the retained ~20% of reference investment is unexplained from fixed outputs", "DIAGNOSTIC / UNIDENTIFIED mechanism"],
    ["M3 ROW pool changes with state (export-allocated cash varies in the reference itself)", "Pool_Reallocation.csv", "pool change not explained by reallocation", "UNIDENTIFIED: needs ROW cash-allocation observation"],
    ["M4 in-kind exchange: cash identical early, GDP falls later", "First_Divergence.csv / Trace_Cases.csv", "accounting change small, response is a regime switch", "DIAGNOSTIC (no causal claim)"],
    ["M5 household purchase wish as a fixed amount", "Asset_Choice_Scale.csv", "wish is assumed, not demand; no purchase obligation", "STOP: no household asset demand function identified"],
    ["M7 HYPOTHESIS (untested): the credit/investment screen reads the opening export-claim stock (or its recovery expectation), which falls when claims are converted to bonds", "First_Divergence.csv: in the in-kind run the corporate deposit and household deposit are unchanged for years while the claim stock differs from 2039 and investment collapses in 2044", "would make an accounting reclassification change investment although cash is identical; needs the screen variables of the native run", "UNIDENTIFIED: Work must export screen variables (expected operating cash, borrowing base) per case-year; no coefficient change"],
    ["M6 alternative contract priorities", "Priority_Comparison.csv", "fixed-input comparison only", "DIAGNOSTIC"]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
    ["firm operating cash, credit screen and investment rule internals for RF runs", "RF Annual.csv lacks trial_operating_cash etc.; native model not runnable in this workspace", "Work exports screen variables per case-year"],
    ["why ROW export-allocated cash varies year to year", "no breakdown of ROW disbursements by use", "Work breakdown of ROW disbursements"],
    ["household asset-choice function for ROW bonds", "no holder-level observation; wish assumed", "holder x instrument observation"], ["ROW borrower capacity and offer terms", "none", "observation"], ["bank acquisition capacity of new ROW bonds", "Work: unidentified", "observation"]])
W("Sources.csv", ["source", "scope"], [["w6 Results/*.csv", "Work 81ee12e2 13 runs x 30 years (levels and differences vs reference)"], ["w5b Results/Annual.csv", "Work 74b448ef reference (EF_*) runs incl. operating cash"], ["MOF IIP via oi", "2025 end stocks, 2025 roll, currency x sector table (reference scales only)"], ["extra primary fetch", "NONE"]])
cn = Rd("c1", "Results/Correction_Notice.csv")
W("Correction_Notice.csv", ["item", "previous_statement", "corrected_value", "where_to_check"], [[r["item"], r["previous_statement"], r["corrected_value"], r["where_to_check"]] for r in cn])
