"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, intl as I
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rows_):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows_)
def g(x): return "" if x is None else repr(float(x))
num = C.num
NR = C.rows(inp, "w5", "Results/Native_ROW_NFC.csv"); AT = C.rows(inp, "w4", "Results/Accepted_Timing.csv")
pol = {"ROW_SQ": "SQ", "ROW_F": "F", "ROW_N3": "N3_COMMON_PERSONAL_TAX", "ROW_BOTH": "N3_REPLACE_100"}; tcase = {"ROW_SQ": "TIME_SQ", "ROW_F": "TIME_F", "ROW_N3": "TIME_N3", "ROW_BOTH": "TIME_BOTH"}
LIQ_COST = 0.18159428651214327  # model parameter from fixed Work (not recalibrated)
def v(r, k): return num(r[k]) or 0.0
# ---- 1 ROW funding identity and structural zero ----
fi = []; rows_by = {}
for r in NR:
    y = int(r["year"]); c = r["case"]; rows_by[(c, y)] = r
    op, nw = v(r, "row_export_unpaid_open"), v(r, "row_export_new_unpaid"); rec = v(r, "row_old_export_cash_received_by_nfc") + v(r, "row_old_export_cash_received_by_fin") + v(r, "row_old_export_cash_received_by_other")
    cur = v(r, "row_current_export_cash"); close = v(r, "row_export_unpaid_close"); X = rec + cur; disb = v(r, "row_old_all_cash_disbursed")
    fi.append([pol[c], y, g(op), g(nw), g(rec), g(cur), g(close), g(I.stock_roll(op, nw, rec) - close), g(X), g(disb), g(disb - X), g(v(r, "row_linked_import_cash")), g(v(r, "row_bop_auto_funding")), g(v(r, "row_closing_model_deposit")), "OLD_STOCK_EXCEEDS_EXPORT_CASH" if op > X + 1e-9 else "OLD_STOCK_CLEARED_OR_ZERO"])
W("ROW_Funding_Identity.csv", ["policy", "year", "export_unpaid_open", "export_new_claims", "old_recovered_total", "current_cash", "export_unpaid_close", "roll_residual", "export_cash_total_X", "row_all_cash_disbursed", "disbursed_to_non_export_or_unlisted", "linked_import_cash_nfc_to_row", "bop_auto_funding", "row_closing_deposit", "structural_class"], fi)
# ---- 2 waterfall replay (OFF regression of the existing allocation) ----
wr = []
for r in NR:
    y = int(r["year"]); c = r["case"]; op, nw = v(r, "row_export_unpaid_open"), v(r, "row_export_new_unpaid") + v(r, "row_current_export_cash"); inv = v(r, "row_current_export_invoice")
    rec = v(r, "row_old_export_cash_received_by_nfc") + v(r, "row_old_export_cash_received_by_fin") + v(r, "row_old_export_cash_received_by_other"); cur = v(r, "row_current_export_cash"); X = rec + cur
    o, cc, l = I.waterfall(X, [op], [inv], "WORK_E1")
    wr.append([pol[c], y, g(X), g(rec), g(sum(o)), g(cur), g(sum(cc)), g(abs(sum(o) - rec)), g(abs(sum(cc) - cur)), g(l)])
W("Waterfall_Replay.csv", ["policy", "year", "export_cash_total_X", "recorded_old", "replayed_old", "recorded_current", "replayed_current", "abs_diff_old", "abs_diff_current", "replay_leftover"], wr)
# ---- 3 ordering comparison with X fixed ----
oc = []
for r in NR:
    y = int(r["year"]); c = r["case"]; op = v(r, "row_export_unpaid_open"); inv = v(r, "row_current_export_invoice")
    rec = v(r, "row_old_export_cash_received_by_nfc") + v(r, "row_old_export_cash_received_by_fin") + v(r, "row_old_export_cash_received_by_other"); X = rec + v(r, "row_current_export_cash")
    for m in ("WORK_E1", "CURRENT_FIRST", "PRORATA_ALL"):
        o, cc, l = I.waterfall(X, [op], [inv], m); oc.append([pol[c], y, m, g(X), g(sum(o)), g(sum(cc)), g(sum(o) + sum(cc)), g(op + inv - sum(o) - sum(cc))])
W("Ordering_Comparison.csv", ["policy", "year", "order", "export_cash_X", "old_recovered", "current_cash", "total_recovered_by_holder_NFC", "closing_unpaid"], oc)
# ---- 4 scale versus observed ----
OBS_TRADE_CREDIT_ASSET = 14.687; OBS_TRADE_CREDIT_LIAB = 4.507; OBS_ROW_CLAIMS = 1263.1
sc = []
for r in NR:
    y = int(r["year"])
    if y in (2039, 2041, 2043, 2055): cl = v(r, "row_export_unpaid_close"); sc.append([pol[r["case"]], y, g(cl), g(OBS_TRADE_CREDIT_ASSET), g(cl / OBS_TRADE_CREDIT_ASSET), g(OBS_ROW_CLAIMS), g(cl / OBS_ROW_CLAIMS), "OBSERVED_VALUES_FROM_PRIOR_CLAUDE_REPORT_IIP_2025_NOT_REFETCHED"])
W("Scale_Versus_Observed.csv", ["policy", "year", "model_export_unpaid_close", "observed_IIP_trade_credit_and_prepayment_asset_2025", "ratio", "observed_ROW_total_claims_on_Japan", "ratio_to_total_claims", "status"], sc)
# ---- 5 setoff diagnostic: identified flags = None -> executed 0; artificial all-True upper bound ----
so = []
for r in NR:
    y = int(r["year"]); c = r["case"]; op = v(r, "row_export_unpaid_open") + v(r, "row_export_new_unpaid"); pay = v(r, "row_linked_import_cash")
    a = I.setoff(op, pay, None, None, None, None); b = I.setoff(op, pay, True, True, True, True)
    disb = v(r, "row_old_all_cash_disbursed"); X = v(r, "row_old_export_cash_received_by_nfc") + v(r, "row_old_export_cash_received_by_fin") + v(r, "row_old_export_cash_received_by_other") + v(r, "row_current_export_cash")
    so.append([pol[c], y, g(a["upper_bound"]), g(a["executed"]), g(b["executed"]), g(b["counterpart_receipts_reduction"]), g(disb - X), "ARTIFICIAL_ALL_FLAGS_TRUE_NOT_EVIDENCE"])
W("Setoff_Diagnostic.csv", ["policy", "year", "upper_bound", "executed_identified_flags", "executed_artificial", "row_receipts_reduction_if_artificial", "row_other_disbursement_in_year", "status"], so)
# ---- 6 trade finance / purchase capacity, window, artificial advance rate ----
at = {(r["case"], int(r["year"])): r for r in AT}; tf = []
for r in NR:
    y = int(r["year"]); c = r["case"]
    if not 2039 <= y <= 2043: continue
    a = at[(tcase[c], y)]; free = num(a["opening_free_liquidity"]); face = v(r, "row_export_unpaid_open")
    adv = I.bank_advance(free, LIQ_COST, face, 0.5)
    rec = v(r, "row_old_export_cash_received_by_nfc"); tf.append([pol[c], y, g(face), g(free), g(adv["capacity"]), g(adv["advance"]), g(adv["advance"] / face if face else None), g(adv["liquidity_used"]), g(adv["rejected"]), g(rec), "ARTIFICIAL_ADVANCE_RATE_0.5_OPENING_LIQUIDITY_FROM_FIXED_WORK"])
W("Trade_Finance_Window.csv", ["policy", "year", "export_claim_stock_open", "bank_opening_free_liquidity", "bank_capacity_units", "advance", "advance_over_stock", "liquidity_used", "advance_rejected_by_capacity", "old_recovery_to_nfc_in_year", "status"], tf)
# ---- 6b financial-account scale and artificial purchase scenario ----
OBS_NET_FA = 29.684  # observed 2025 net acquisition of external assets (trn JPY), reused from prior Claude report; scale only
fa = []; pc = []; ws2 = {}
for c in ("ROW_SQ", "ROW_F", "ROW_N3", "ROW_BOTH"):
    R = sorted([r for r in NR if r["case"] == c], key=lambda r: int(r["year"])); A = 0.0; B = 0.0
    for r in R:
        y = int(r["year"]); op = v(r, "row_export_unpaid_open"); nw = v(r, "row_export_new_unpaid"); rec = v(r, "row_old_export_cash_received_by_nfc") + v(r, "row_old_export_cash_received_by_fin") + v(r, "row_old_export_cash_received_by_other"); cl = v(r, "row_export_unpaid_close")
        inc = cl - op; fa.append([pol[c], y, g(inc), g(OBS_NET_FA), g(inc / OBS_NET_FA), "SCALE_ONLY_OBSERVED_2025_POINT"])
        if y == 2026: A = op; B = 0.0
        ra, rb = I.holder_split_recovery(rec, A, B) if A + B > 0 else (0.0, 0.0)
        A2 = A - ra + nw; B2 = B - rb
        bought, A3, B3 = I.purchase_step(A2, B2, OBS_NET_FA if y >= 2039 else 0.0, OBS_NET_FA)
        nfc_cash = ra + bought; base = rec + v(r, "row_current_export_cash")
        pc.append([pol[c], y, g(base), g(ra + v(r, "row_current_export_cash")), g(bought), g(ra + v(r, "row_current_export_cash") + bought), g(A3), g(B3), g(A3 + B3 - cl), "ARTIFICIAL_CAP_FROM_OBSERVED_SCALE_NOT_ENDOGENOUS"])
        A, B = A3, B3
W("Financial_Account_Scale.csv", ["policy", "year", "model_export_stock_increase", "observed_net_external_asset_acquisition_2025", "ratio", "status"], fa)
W("Purchase_Scenario.csv", ["policy", "year", "native_nfc_cash_from_export_claims", "scenario_nfc_recovery_cash", "scenario_purchase_cash", "scenario_nfc_total_cash", "nfc_held_close", "buyer_held_close", "stock_conservation_residual", "status"], pc)
# ---- 7 window and full-period sums ----
ws = []
for c in ("ROW_SQ", "ROW_F", "ROW_N3", "ROW_BOTH"):
    for lab, lo, hi in (("2039-2043", 2039, 2043), ("2026-2055", 2026, 2055)):
        R = [r for r in NR if r["case"] == c and lo <= int(r["year"]) <= hi]
        s = lambda k: sum(v(r, k) for r in R)
        ws.append([pol[c], lab, g(s("row_current_export_invoice")), g(s("row_current_export_cash")), g(s("row_old_export_cash_received_by_nfc")), g(s("row_old_export_cash_received_by_fin") + s("row_old_export_cash_received_by_other")), g(s("row_linked_import_cash")), g(s("row_old_all_cash_disbursed")), g(max(v(r, "row_export_unpaid_close") for r in R)), g(s("row_bop_auto_funding"))])
W("Window_And_Full_Sums.csv", ["policy", "period", "current_export_invoice", "current_export_cash", "old_recovery_nfc", "old_recovery_fin_other", "linked_import_cash_nfc_to_row", "row_all_cash_disbursed", "max_unpaid_close", "bop_auto_funding"], ws)
# ---- 8 static tables ----
W("Evidence_Matrix.csv", ["subject", "holder", "currency", "time", "liquidity", "observed_or_model", "use_in_this_delivery", "limit"], [
 ["ROW deposits at Japanese banks", "ROW", "JPY-valued aggregate", "2025 end (BOJ flow of funds 41!H21 = 12.0506)", "demand-type assumed, not verified", "OBSERVED_AGGREGATE; model posting with FIN counterpart", "opening ROW pool only (already posted)", "currency, account type and reserve not identified; do not add again"],
 ["ROW receipts from domestic payers", "ROW", "unidentified", "annual model flow", "cash", "MODEL_FLOW", "the only funding of ROW payments (finite pool)", "no BOP or automatic funding (0 in all 120 rows)"],
 ["Export claims on ROW held by NFC", "NFC", "invoice currency UNIDENTIFIED", "model stock, 2026-2055", "claim, not cash", "MODEL_STOCK", "claim book / recovery / purchase functions", "stock far above observed trade credit (Scale_Versus_Observed)"],
 ["IIP total assets/liabilities 2025", "national", "mixed", "2025 end 1805.634 / 1243.884", "mixed, mostly securities/direct investment", "OBSERVED_AGGREGATE (prior Claude report)", "scale reference only", "Not payment funds; not currency-split by holder"],
 ["IIP trade credit and prepayment", "national", "mixed", "2025 end asset 14.687 / liability 4.507", "claim", "OBSERVED_AGGREGATE (prior Claude report)", "scale comparison of model export receivables", "single point; definition by IIP; not exporter-specific"],
 ["Trade invoicing currency shares", "exporters/importers", "USD/JPY/EUR etc.", "half-year 2025H2", "n/a", "OBSERVED_AGGREGATE (customs.go.jp)", "informs that FX invoicing exists", "cannot identify a transaction currency or terms"],
 ["Interbank / foreign-bank credit lines", "banks", "unidentified", "none in fixed inputs", "-", "UNIDENTIFIED", "functions with artificial inputs only", "no limits, maturities, rates or fees in fixed inputs"],
 ["Foreign securities held by residents", "FIN/other", "unidentified", "model asset classes exist", "securities", "MODEL_ASSET", "not used as payment funds", "sale needs buyer cash, route and contract (Work: claims and securities supply no cash by themselves)"]])
W("Candidate_Evaluation.csv", ["candidate", "function", "fixed_input_evidence", "evidence_kind", "status", "limited_ON_condition_or_resolution"], [
 ["currency-tagged position book and FX exchange", "intl.FXBook, fx_exchange, revaluation", "123 hand-vector tests; no fixed observation of holder x currency", "artificial inputs only", "IMPLEMENTED_OFF_ARTIFICIAL", "Needs holder-level currency balances and confirmed routes; revaluation stays non-cash."],
 ["existing waterfall (old first, current pro rata) replay", "intl.waterfall WORK_E1", "Waterfall_Replay: 120/120 rows reproduce recorded old and current cash", "identity", "OFF_REGRESSION_REPRODUCED", "Native connection must reproduce recorded values."],
 ["alternative orderings", "intl.waterfall CURRENT_FIRST, PRORATA_ALL", "Ordering_Comparison: with all claims held by NFC, total recovery and closing stock are identical", "static", "NO_EFFECT_ON_NFC_TOTAL", "Ordering matters only when holders differ or ROW funds allocated to exports change; no ordering adopted."],
 ["claim purchase / transfer", "intl.ClaimBook.purchase, recover", "tests: single transfer, single payment, duplicate recovery rejected", "artificial", "IMPLEMENTED_OFF", "Needs buyer cash and price evidence; recoveries then go to the buyer, so NFC future recovery falls."],
 ["trade-finance advance", "intl.bank_advance", "Trade_Finance_Window: capacity from fixed opening free liquidity is tiny vs the claim stock", "artificial advance rate 0.5", "STATIC_ARTIFICIAL", "Bank liquidity capacity (model parameter 0.1816) limits advances; no credit loosening."],
 ["setoff", "intl.setoff", "executed 0 under unidentified flags; upper bound only", "diagnostic", "NOT_EXECUTED", "Needs same counterparty, currency, consent, contract; reduces ROW receipts and thus other payees."],
 ["automatic BOP funding guard", "intl.bop_guard", "bop_auto_funding 0 in 120/120 rows", "identity", "ENFORCED", "-"]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
 ["holder-level currency balances of ROW and banks", "only JPY-valued aggregates", "holder x currency balance data or Owner-approved model split"],
 ["interbank/foreign-bank credit lines: limits, maturity, rates, fees", "none in fixed inputs", "observed or contract series"],
 ["export payment terms, invoice currency, consent", "TERMS_UNIDENTIFIED", "contract or observed payment-term series by exporter"],
 ["ROW payment priority among exports, income and transfers", "not in fixed outputs (ROW pays 35.3 per year to unlisted payees in 2039 SQ)", "BOP settlement ledger with priority evidence"],
 ["buyer and price of claim purchases", "no market for export receivables in the model", "purchase contracts or observed factoring data"],
 ["bank liquidity 0.5 factor, 0.05 leakage", "no external calibration", "external source or Owner decision"],
 ["expected operating cash, 5-year instalments", "unchanged from prior deliveries", "see prior Unidentified.csv"]])
W("Sources.csv", ["id", "content", "locator", "category", "relevance_and_limits", "status"], [
 ["Q1", "Customs: share of currency in trade (exports/imports, half-year, by region)", "https://www.customs.go.jp/toukei/shinbun/tuuka.html", "observed aggregate", "Invoicing currency mix; not a payment term; model currency stays unidentified", "REUSED_FROM_PRIOR_SEARCH"],
 ["Q2", "BOJ flow of funds 2025 CY: overseas sector cash and deposits 12.0506 (41!H21)", "w5 Evidence.csv OPENING; prior Claude report", "observed aggregate", "Already posted in model with FIN counterpart; adding again would double count", "FIXED_INPUT"],
 ["Q3", "IIP 2025 end: assets 1805.634, liabilities 1243.884; trade credit and prepayment assets 14.687 / liabilities 4.507; ROW observed total claims 1263.1", "project docs claude/SPE_External_Financial_Settlement_Report_DRAFT_20261220.md and claude/SPE_External_Sector_Settlement_Report_DRAFT_20261220.md (values reused, source tables not re-fetched here)", "observed aggregate (secondary reuse)", "Scale comparison only; not payment funds", "SECONDARY_REUSE"],
 ["Q4", "Work E1 rule: old claims first, remainder pro rata to current claims; cap 0 is a new-credit-terms classification, not a cash cap", "w5 Report.md, Evidence.csv PRIORITY/CREDIT", "model rule", "No contractual priority inferred", "FIXED_INPUT"]])
W("Correction_Notice.csv", ["item", "previous_statement", "corrected_value", "where_to_check"], [
 ["previous delivery b9510a66 Report/Interface/Checks: ROW export cash in 3 case-years", "'about 1.93'", "1.93e-14 (numerically zero); export cash is 0 in 30/30 case-years (display truncation in an exploratory print)", "pc Results/Export_Settlement_Trace.csv export_cash_paid column; w5 Report.md"],
 ["previous delivery: 'ROW pays exports only from own cash, terms unidentified' as cause of zero", "terms and cash after priorities", "Current invoice cash is zero because the opening unpaid stock exceeds the cash ROW allocates to exports (old claims first); cap 0 is not a cash cap. Old claims are recovered by NFC every year (550.164-565.147 in 2039-43)", "Results/ROW_Funding_Identity.csv, w5 Report.md"]])
print("analyze OK", len(fi), len(wr), len(oc), len(sc), len(so), len(tf))
