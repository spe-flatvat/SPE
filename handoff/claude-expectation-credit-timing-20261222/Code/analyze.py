"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, expect as E
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rows_):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows_)
def g(x): return "" if x is None else repr(float(x))
OS = C.rows(inp, "w4", "Results/Order_Stages.csv"); FI = C.rows(inp, "w4", "Results/Fixed_Information_Sets.csv"); BR = C.rows(inp, "w4", "Results/Branches_2041.csv")
NS = C.rows(inp, "w4", "Results/NFC_Source_Totals.csv"); CS = C.rows(inp, "w3", "Results/Cases_2041.csv"); LM = C.rows(inp, "w3", "Results/Local_Map_2041.csv"); BOJ = C.rows(inp, "w4", "Inputs/BOJ_Heterogeneity_2026Q1.csv")
num = C.num
# ---- 1 expectation error (information only) ----
bycase = {}
for r in OS: bycase[(r["case"], int(r["year"]))] = r
rows_ = []
for (case, y), r in sorted(bycase.items()):
    prev, gr, nat = num(r["previous_output"]), num(r["previous_growth"]), num(r["native_expected_output"])
    exp = E.gdp_expectation(prev, gr); nxt = bycase.get((case, y + 1)); real = num(nxt["previous_output"]) if nxt else None
    rows_.append([case, y, g(prev), g(gr), g(exp), g(nat), g(abs(exp - nat)), g(real), g(exp / real - 1) if real else "", "REALISED_FROM_NEXT_YEAR_PREVIOUS_OUTPUT" if real else "NOT_AVAILABLE_2044", g(num(r["firm_real_wanted_replacement"])), g(num(r["firm_real_financed"]))])
W("Expectation_Error.csv", ["case", "year", "previous_output", "previous_growth", "proxy_expected", "native_expected", "abs_proxy_minus_native", "realised_output", "expected_over_realised_minus_1", "realised_source", "wanted_replacement_real", "financed_real"], rows_)
EXP = rows_
# ---- 2 parameter decomposition ----
boj = {r["cell"]: num(r["value_trn"]) for r in BOJ}; p29, p40 = boj["P29"], boj["P40"]
ratio = p29 / p40; m = E.liq_min_from_cells(p29, p40, 0.5); cost = m + 0.05
pd_rows = [["P29_BOJ_deposits_at_BOJ", g(p29), "OBSERVED_INPUT", "sjlong 2026/1Q cell P29 (BOJ side, aggregate of all holders)"],
           ["P40_deposit_institutions_cash_deposits", g(p40), "OBSERVED_INPUT", "sjlong 2026/1Q cell P40 (A/L label; aggregate of the sector, not an individual bank)"],
           ["observed_ratio_P29_over_P40", g(ratio), "DERIVED_FROM_OBSERVED", "numerator and denominator belong to different sector balance sheets; coverage consistency not identified"],
           ["factor_0.5", "0.5", "MODEL_ASSUMPTION", "no external calibration found (Work Evidence_Register LIQ_MIN)"],
           ["liq_min", g(m), "MODEL_ASSUMPTION_APPLIED_TO_OBSERVED", "=0.5 x observed ratio; model coefficient, not a statutory ratio"],
           ["leak_0.05", "0.05", "MODEL_ASSUMPTION", "marginal cost / leakage addition (Work Evidence_Register LIQ_COST)"],
           ["LIQ_COST", g(cost), "MODEL_ASSUMPTION", "=liq_min+0.05"],
           ["statutory_max_ratio", "0.013", "INSTITUTIONAL_PRIMARY", "BOJ published statutory ratios 0.05%-1.3% (prior Claude Sources S5); averaging over 16th-15th maintenance month (S4)"],
           ["liq_min_over_statutory_max", g(m / 0.013), "DERIVED", "ratio only; no replacement by statutory ratio is proposed or performed"],
           ["settlement_reserve_component", "", "UNIDENTIFIED", "share of liq_min that represents settlement-balance need vs liquidity-management buffer is not separable from fixed inputs"]]
W("Parameter_Decomposition.csv", ["item", "value", "classification", "basis_and_limit"], pd_rows)
sens = []
for r in FI:
    D, R = num(r["opening_bank_deposits"]), num(r["opening_reserve_proxy"]); mm = num(r["liquidity_model_coefficient"]); free = num(r["opening_free_liquidity"])
    rec = R - mm * D
    Ds, Rs = num(r["screen_bank_deposits"]), num(r["screen_reserve_proxy"]); sig = num(r["signed_liquidity_at_screen"]); recs = Rs - mm * Ds
    sens.append([r["series"], r["year"], g(mm), g(R), g(D), g(R / D), g(free), g(rec), g(abs(rec - free)), g(-D * 0.01), g(Rs), g(Ds), g(sig), g(recs), g(num(r["screen_encumbrance"])), g(recs - sig), "BINDING_AT_OPENING" if abs(free) <= 1e-8 else ("DEFICIT_AT_OPENING" if free < 0 else "SLACK_AT_OPENING")])
W("Liquidity_Identity_And_Slope.csv", ["series", "year", "m", "R_open", "D_open", "R_over_D_open", "free_open_table", "free_open_recomputed", "abs_diff", "dfree_for_dm_plus0.01", "R_screen", "D_screen", "signed_liq_screen_table", "free_screen_recomputed", "encumbrance_table", "recomputed_minus_table", "opening_state"], sens)
# ---- 3 opening vs same-year (look-ahead) ----
la = []
for r in FI:
    cap_open = num(r["opening_shadow_cap"]); appr = num(r["credit_approved"]); la.append([r["series"], r["year"], g(num(r["opening_free_liquidity"])), g(cap_open), g(num(r["signed_liquidity_at_screen"])), g(appr), g(appr - cap_open), g(num(r["same_year_reserve_delta"])), g(num(r["same_year_deposit_delta"])), "APPROVAL_EXCEEDS_OPENING_CAP" if appr - cap_open > 1e-6 else "WITHIN_OPENING_CAP"])
W("Lookahead_Audit.csv", ["series", "year", "opening_free", "opening_cap", "screen_free", "approved", "approved_minus_opening_cap", "same_year_reserve_delta", "same_year_deposit_delta", "classification"], la)
# ---- 4 seller-specific expected receipts (assumption A1) ----
acc = {}
for r in NS:
    k = (r["case"], int(r["year"]), r["detailed_source"]); a = acc.setdefault(k, [0.0, 0.0]); a[0] += num(r["accrued"]); a[1] += num(r["paid"])
srcs = sorted({k[2] for k in acc}); sr = []
for case in sorted({k[0] for k in acc}):
    for y in range(2040, 2044):
        o = bycase.get((case, y)); 
        if not o: continue
        ratio_y = num(o["native_expected_output"]) / num(o["previous_output"])
        for s in srcs:
            pr = acc.get((case, y - 1, s)); cu = acc.get((case, y, s))
            if pr is None or cu is None: continue
            ex = E.scale_by_expectation(pr[0], num(o["native_expected_output"]), num(o["previous_output"]))
            sr.append([case, y, s, g(pr[0]), g(ratio_y), g(ex), g(cu[0]), g(ex / cu[0] - 1) if cu[0] else "", g(cu[1] / cu[0]) if cu[0] else "", "ASSUMPTION_A1_PROPORTIONAL_PERSISTENCE"])
W("Seller_Expected_Receipts.csv", ["case", "year", "source", "prior_year_accrued", "expected_over_previous_output", "expected_accrued_A1", "realised_accrued", "expected_over_realised_minus_1", "realised_paid_over_accrued", "status"], sr)
# ---- 5 2041 three branches by stage ----
cs = {r["case"]: r for r in CS}; tcase = {"TIME_BOTH": "BOTH_BASE", "TIME_BOTH08": "BOTH_SEED08", "TIME_BOTH09": "BOTH_SEED09"}
stg = []; claims = []
for tc, cc in tcase.items():
    o = bycase[(tc, 2041)]; c = cs[cc]; fi = [x for x in FI if x["series"].endswith("N3_BOTH_ANCHOR") or "BOTH" in x["series"]]
    items = [("OPENING", "previous_output", num(o["previous_output"])), ("OPENING", "previous_growth", num(o["previous_growth"])), ("EXPECT", "expected_output_proxy", num(o["native_expected_output"])), ("EXPECT", "wanted_replacement_real", num(o["firm_real_wanted_replacement"])),
             ("EXPECT", "expected_operating_cash", None), ("EXPECT", "ex_ante_committed_investment", None), ("SCREEN", "credit_approval", num(c["approval"])), ("SCREEN", "screen_free_liquidity", num(c["liquidity"])),
             ("DELIVERY", "firm_investment", num(c["firm_investment"])), ("SETTLE", "repayment_funds_R2", num(c["repayment_funds"])), ("SETTLE", "principal_due", num(c["due"])), ("SETTLE", "principal_paid", num(c["principal"])),
             ("CLOSE", "real_gdp", num(c["real_gdp"])), ("CLOSE", "expected_over_realised_minus_1", num(o["native_expected_output"]) / num(c["real_gdp"]) - 1)]
    for s, v, x in items: stg.append([tc, cc, s, v, g(x), "UNIDENTIFIED" if x is None else "FIXED_INPUT"])
    I, ap, F, D, P = num(c["firm_investment"]), num(c["approval"]), num(c["repayment_funds"]), num(c["due"]), num(c["principal"])
    cashI = max(0.0, I - ap); b = E.ordering_bounds(F, D, cashI)
    claims.append([tc, cc, g(F), g(D), g(P), g(I), g(ap), g(cashI), g((P + cashI) / F), g(b["principal_paid_min"]), g(b["principal_paid_max"]), g(b["orders_paid_min"]), g(b["orders_paid_max"]), "STATIC_ARITHMETIC_NOT_CAUSAL"])
W("Branch_Stage_Table_2041.csv", ["case", "native_case", "stage", "variable", "value", "status"], stg)
W("Same_Pool_Claims_2041.csv", ["case", "native_case", "R2_funds", "principal_due", "principal_paid", "firm_investment", "credit_approval", "investment_cash_part", "(paid+cash_part)/R2_funds", "paid_min_over_orderings", "paid_max_over_orderings", "orders_min", "orders_max", "status"], claims)
# ---- 6 local map one-sided slopes ----
lm = []
for case in ("BOTH_BASE", "BOTH_DAMP22", "BOTH_SEED12"):
    pr = [r for r in LM if r["case"] == case]; comps = sorted({int(r["component"]) for r in pr}); dmp = num(cs[case]["damping"]) if case in cs else None
    d = {"+": {}, "-": {}}; sh = {"+": {}, "-": {}}
    for r in pr:
        sg = "+" if num(r["shift"]) > 0 else "-"; d[sg][int(r["component"])] = json.loads(r["map_delta"]); sh[sg][int(r["component"])] = num(r["shift"])
    for sg in ("+", "-"):
        J = E.jacobian_columns(d[sg], sh[sg], comps); damping = dmp if dmp is not None else 0.35
        rho = E.spectral_radius(E.iteration_matrix(J, damping))
        for ri, i in enumerate(comps):
            for ci, j in enumerate(comps): lm.append([case, sg, i, j, g(J[ri][ci]), g(damping), g(rho)])
W("Local_Map_OneSided.csv", ["case", "side", "row_component", "col_component", "slope", "damping_used", "spectral_radius_of_damped_block"], lm)
# ---- 7 spread of expectation error over normal years (information only) ----
ee = [float(r[8]) for r in EXP if r[8] != ""]
summ = [["n_case_years_with_realised", len(ee)], ["min_expected_over_realised_minus_1", g(min(ee))], ["max", g(max(ee))], ["mean", g(sum(ee) / len(ee))]]
W("Expectation_Error_Summary.csv", ["metric", "value"], summ)

# ---- 8 static evidence / decision tables ----
W("Sources.csv", ["id", "content", "locator", "category", "relevance_and_limits", "status"], [
 ["N1", "Civil Code Art.489: when principal, interest and costs are all owed and payment is insufficient, apply to costs, then interest, then principal; para.2 applies Art.488 mutatis mutandis to partial payments within each", "https://law-lib.jp/subjects/2/provisions/652 (fetched 2026-12-22)", "institutional fact (law)", "Allocation within one debt only. Says nothing about priority between principal repayment and new investment orders.", "VERIFIED_TEXT_PARTIAL"],
 ["N2", "Civil Code Art.488 (allocation among several debts of the same kind: designation by debtor, else creditor, else statutory order)", "https://law-lib.jp/subjects/2/provisions/652 states Art.488 is a separate article; its text was not retrievable here", "institutional fact (law)", "Statutory-order wording (due first / debtor benefit / earlier due) NOT confirmed in this delivery; 'prior overdue first, oldest first' therefore stays MODEL_ASSUMPTION (SCHEDULE).", "NOT_CONFIRMED"],
 ["N3", "Civil Code Art.136/137 (period benefit presumed for debtor; loss of benefit)", "prior Claude Sources S1 (secondary commentary)", "institutional fact (law)", "Deferral needs contract change or loss-of-benefit event; no basis for the model 5-year pooled schedule.", "REUSED_FROM_PRIOR"],
 ["N4", "FSA 'examination/supervision approach to lending after abolition of the Inspection Manual' (credit-risk management by institution; manual abolished Dec 2019)", "https://www.fsa.go.jp/policy/yuushidpmst/index.html (search result; page not re-read in full)", "institutional fact (supervision)", "Ex-ante credit review is judged by institution on business plans and cash flow; supports 'review before contract' but gives no numeric rule or universal repayment-vs-investment priority.", "SEARCH_RESULT_ONLY"],
 ["N5", "FSA SME case booklet: modification of repayment terms judged case by case against management-improvement plan vs actual sales (a case with sales at about 70% of plan)", "https://www.fsa.go.jp/policy/chusho/nattoku_jirei.pdf (search result)", "institutional example", "Shows plan-then-revise practice. One example, not a statistic; not a basis for any coefficient.", "SEARCH_RESULT_ONLY"],
 ["N6", "BOJ Tankan: sales plans and capex plans for the fiscal year are published each survey with revisions (revision rate) and assumed FX rates revised across surveys", "https://www.boj.or.jp/statistics/tk/index.htm (landing page; specific tables/cells not extracted)", "observed statistic series", "Supports that plans are revised during the year as information arrives; no table/cell extracted so no coefficient is taken. Large-firm aggregates, not seller-specific.", "SEARCH_RESULT_ONLY"],
 ["N7", "BOJ reserve requirement system: statutory ratio 0.05%-1.3%, 16th-15th maintenance-period averaging, excess reserves norm", "prior Claude Sources S3-S5", "institutional fact", "liq_min is about 10x the statutory maximum; model coefficient, not statutory; no replacement made.", "REUSED_FROM_PRIOR"],
 ["N8", "Work Evidence_Register: BOJ_BALANCES observed, RESERVE_OPEN model proxy, LIQ_MIN/LIQ_COST/SCHEDULE model assumptions, EXPECTATIONS unidentified", "w4 Inputs/Evidence_Register.csv", "Work classification", "Reused unchanged.", "FIXED_INPUT"]])
W("Stage_Information_Map.csv", ["stage", "variable", "known_at_or_after", "treatment", "status"], [
 ["OPENING", "previous output, previous growth, opening deposits/loans/overdue, instalment schedule, opening reserve proxy", "opening", "readable at every stage", "IDENTIFIED"],
 ["EXPECT", "expected output = previous output x (1 + previous growth)", "opening", "existing proxy; function-level only", "IDENTIFIED_PROXY"],
 ["EXPECT", "seller-specific expected receipts", "opening", "A1 proportional persistence of prior-year composition (assumption)", "ASSUMPTION"],
 ["EXPECT", "expected operating cash, ex-ante committed investment", "opening", "blank; no rule in fixed inputs", "UNIDENTIFIED"],
 ["SCREEN", "credit cap from opening free liquidity", "opening", "not the same-year screen value", "IDENTIFIED_INPUT"],
 ["SCREEN", "same-year reserve/deposit change and same-year approval", "after delivery and sales", "blocked before SETTLE by InfoSet", "LOOKAHEAD_IN_NATIVE_PATH"],
 ["DELIVERY", "firm investment executed", "delivery", "only what credit and cash allowed", "IDENTIFIED_AS_OUTPUT"],
 ["SETTLE", "sales receipts, R2 repayment funds, principal paid, overdue", "settlement", "order of principal vs orders unidentified", "ORDER_UNIDENTIFIED"],
 ["CLOSE", "realised output, expectation update for next year", "close", "feeds next year's OPENING only", "IDENTIFIED"]])
W("Candidate_Evaluation.csv", ["candidate", "function_or_artifact", "fixed_input_evidence", "evidence_kind", "status", "limited_ON_condition_or_resolution"], [
 ["information-set partition and future-information barrier", "expect.InfoSet", "Stage_Information_Map, Lookahead_Audit (4 look-ahead rows)", "structural identification + static", "IMPLEMENTED_OFF_DIAGNOSTIC", "Wire at replacement points in Interface.md; OFF regression must be byte-identical to native path."],
 ["existing expectation proxy", "expect.gdp_expectation", "Expectation_Error: identical to native for 30 case-years; error -24.0% to +15.9% (24 case-years)", "identity + information only", "IMPLEMENTED_OFF_DIAGNOSTIC", "Proxy extrapolates last growth; error is largest at turning points. Not a branch-selection criterion. A replacement rule needs observed expectation data (not in fixed inputs)."],
 ["seller-specific expectation conversion A1", "expect.scale_by_expectation", "Seller_Expected_Receipts (264 rows); consumption median abs error about 9%, max about 41%", "assumption, static", "ASSUMPTION_ONLY", "Needs contract/order records by seller or an observed expectation survey with seller breakdown."],
 ["S2 ex-ante plan chain", "Stage ledger + proxy + opening cap", "expected operating cash and committed investment blank", "partial", "STOP_PARTIAL", "STOP for endogenous ON: expectation-to-operating-cash rule unidentified."],
 ["S3 intraperiod staging / ordered settlement", "expect.ordered_settlement, ordering_bounds", "Same_Pool_Claims_2041: SEED09 claims/funds 1.97", "static arithmetic bounds only", "STOP_ORDER_UNIDENTIFIED", "Needs evidence for priority between principal and investment payments and whether R2 funds are net of same-year receipts."],
 ["S1 same-year screen", "Lookahead_Audit", "screen approval exceeds opening cap in 4 rows", "control diagnostic", "CONTROL_ONLY", "Not a candidate for ON."],
 ["liquidity coefficient decomposition", "expect.liq_min_from_cells", "Parameter_Decomposition", "decomposition", "DECOMPOSED_NOT_RECALIBRATED", "0.5 and 0.05 need external calibration; settlement-vs-buffer split unidentified."],
 ["local-map diagnostics", "expect.jacobian_columns, spectral_radius", "Local_Map_OneSided (3 coordinates)", "finite probes, partial block", "DIAGNOSTIC_ONLY", "Not a uniqueness or basin proof."]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
 ["expected operating cash by firm", "no expectation rule in fixed inputs", "observed or Owner-approved expectation rule with seller breakdown"],
 ["ex-ante committed investment / contracts", "no dated contract identifier tying orders to receipts", "contract/order ledger by date"],
 ["priority between principal repayment and investment payment within a year", "no primary-source rule; model branches differ", "contract or supervisory evidence, or Owner-approved model rule"],
 ["whether R2 repayment funds include same-year sales receipts", "R2 defined from trial state; claims exceed funds in SEED09 branch", "ledger decomposition of trial deposit by stage"],
 ["Civil Code Art.488 statutory order text", "not retrievable in this delivery", "fetch e-Gov text of Art.488"],
 ["0.5 factor, 0.05 leakage, 5-year equal instalments", "no external calibration", "external source or Owner decision"],
 ["export receipts cash settlement (ROW paid = 0)", "ROW cash not identified in Work", "BOP settlement ledger"],
 ["NPISH asset scope", "standing HOLD", "-"]])
print("analyze OK", len(EXP), len(sr), len(lm))
