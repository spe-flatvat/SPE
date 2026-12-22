"""usage: analyze.py <inputs_dir> <out_dir>. Deterministic, fixed inputs only. Fixed-input diagnostics are NOT endogenous GDP effects."""
import sys, os, csv, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, opcash as O
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rws):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rws)
Rd = lambda tag, rel: C.rows(inp, tag, rel); F = lambda x: float(x) if x not in ("", None) else 0.0
txt = lambda tag, rel: open(C.path(inp, tag, rel), encoding="utf-8").read()
# ---------- A. formula trace, each statement verified against the fixed source text
cb, st, ay, p7 = txt("w6", "Code/CashBridge.py"), txt("w6", "Code/Settlement.py"), txt("w6", "Code/AgentYear.py"), txt("w7", "Code/AgentYear.patch")
claims = [
 ("cash gap of a sector", "sum over claims of (accrued - paid): payer +, payee -", "w6 CashBridge.py cash_trial", "gap[payer] += accrued - paid", cb, "NFC gap = unpaid own payables - uncollected receivables of the year"),
 ("excluded from the gap", "items capex_purchase*, consumption_incl_vat*", "w6 CashBridge.py cash_trial", 'item.startswith(("capex_purchase", "consumption_incl_vat"))', cb, "orders and financing are not operating income"),
 ("old-claim repayment in the gap", "payer -amount, payee +amount (collection of earlier unpaid claims enters the operating cash)", "w6 CashBridge.py cash_trial", "gap[payer] -= amount", cb, "old collections are inside the gap"),
 ("unpaid claims clearing", "annual proportional payment per payer: fraction = (funding + incoming)/outgoing, clipped to [0,1]", "w6 Settlement.py settle", "(funding[s] + incoming[s])/outgoing[s]", st, "cash-limited payment, arrears carried"),
 ("operating cash used for funding plan", "operating_cash = IF + firm_cash_gap (trial value of the same year)", "w7 AgentYear.patch", 'operating_cash=IF+iv["firm_cash_gap"]', p7, "same-year value, converged guess"),
 ("firm cash gap is an iteration variable", "iv.update(..., firm_cash_gap=guess[4]); target.extend([... trial.cash_gap['NFC']])", "w6 AgentYear.py", "firm_cash_gap=guess[4]", ay, "trial is replaced each iteration; confirmed value = converged one"),
 ("gap enters available cash of NFC", 'avail_n = max(0.0, IF + iv["firm_cash_gap"])', "w6 AgentYear.py", 'avail_n = max(0.0, IF + iv["firm_cash_gap"])', ay, "IF itself is an accrual-income measure of the native model; its internal formula is not in the fixed repository files (UNID)"),
 ("opening deposit link", "financing = deposit change - net claims; opening deposit comes from the prior closing state", "w6 CashBridge.py cash_trial", 'ledger.A[s]["DEP"] - ledger._open[(s, "DEP")][0] - net[s]', cb, "no re-addition of collections already in deposits is visible here; see opening_minus_prior_close column"),
]
W("Formula_Trace.csv", ["variable", "definition", "source", "anchor_text", "anchor_found_in_fixed_source", "reading"], [[a, b, c, d, str(d in e), r] for a, b, c, d, e, r in claims])
# ---------- B. bridge rows from the fixed trace
Tr = Rd("w7", "Results/Fixed_M1_M7_Trace.csv"); cases = sorted(set(r["case"] for r in Tr)); ys = lambda c: sorted(int(r["year"]) for r in Tr if r["case"] == c)
T = {(r["case"], int(r["year"])): r for r in Tr}; B = {}; rowsB = []
for c in cases:
    ar = 0.0
    for y in ys(c):
        r = T[(c, y)]; g = lambda k: F(r[k]); inv, cash, old = g("row_current_export_invoice"), g("row_current_export_cash"), g("row_old_export_cash_received_by_nfc")
        op, IF, gap = g("D_nfc_operating_cash_raw"), g("F_IF"), g("D_nfc_cash_gap"); ar_open = ar; ar = O.roll_claims(ar_open, inv, cash, min(old, ar_open + inv - cash) if False else old)
        unp = inv - cash; ident = old - unp; B[(c, y)] = dict(op=op, IF=IF, gap=gap, inv=inv, cash=cash, old=old, unp=unp, resid=gap - ident, ar_open=ar_open, ar_close=ar, gdp=g("gdp_nominal"), dep_open=g("D_nfc_deposit_open"), omp=g("opening_minus_prior_close"))
        rowsB.append([c, y, g("gdp_nominal"), op, IF, gap, op - (IF + gap), inv, cash, unp, old, ident, gap - ident, ar_open, ar, g("D_nfc_deposit_open"), g("opening_minus_prior_close")])
W("Bridge_Rows.csv", ["case", "year", "gdp_nominal", "operating_cash", "IF", "cash_gap", "identity_residual", "export_invoice", "export_cash_current", "export_unpaid_new", "old_export_collected", "identifiable_gap(old-unpaid)", "unidentified_gap_residual", "export_receivable_open", "export_receivable_close", "nfc_opening_deposit", "opening_minus_prior_close"], rowsB)
# ---------- C. decomposition of changes (earlier year minus later year, as in the request)
rowsC = []
for c, a, b in (("RF_KIND", 2043, 2044), ("RF_KIND", 2044, 2045), ("EF_BOTH", 2043, 2044), ("RF_BOTH", 2043, 2044), ("EF_BOTH", 2040, 2041), ("RF_BOTH", 2040, 2041), ("RF_KIND", 2042, 2043)):
    x, y = B[(c, a)], B[(c, b)]; s = O.split_change(x["op"], y["op"], x["IF"], y["IF"], x["gdp"], y["gdp"])
    d_old = x["old"] - y["old"]; d_unp = -(x["unp"] - y["unp"]); d_res = x["resid"] - y["resid"]
    rowsC.append([c, a, b, s["total"], s["d_if"], s["if_level"], s["if_ratio"], s["d_gap"], d_old, d_unp, d_res, s["d_gap"] - (d_old + d_unp + d_res), x["IF"] / x["gdp"], y["IF"] / y["gdp"], x["resid"], y["resid"]])
W("Decomposition.csv", ["case", "year_a", "year_b", "operating_cash_change(a-b)", "IF_change", "IF_level_effect(nominal GDP at ratio_a)", "IF_ratio_effect", "gap_change", "old_export_collection_change", "new_export_unpaid_effect(-(unpaid_a-unpaid_b))", "unidentified_residual_change", "closure_check", "IF_over_gdp_a", "IF_over_gdp_b", "residual_a", "residual_b"], rowsC)
rowsR = []
for c in cases:
    rs = [B[(c, y)]["resid"] for y in ys(c) if y >= 2027]; gp = [abs(B[(c, y)]["gap"]) for y in ys(c) if y >= 2027]
    rowsR.append([c, len(rs), statistics.mean(rs), min(rs), max(rs), sum(1 for v in rs if v > 0), sum(abs(v) for v in rs) / sum(gp)])
W("Residual_Summary.csv", ["case", "years_2027_55", "mean_residual", "min_residual", "max_residual", "years_positive", "abs_residual_over_abs_gap"], rowsR)
# ---------- D. expected operating cash candidates on the trace (history only: year t uses t-1 and earlier)
def hist(c, y): return [B[(c, k)] for k in ys(c) if k < y]
rowsD = []
for c in cases:
    for y in ys(c):
        h = hist(c, y)
        if len(h) < 3: continue
        p, pp = h[-1], h[-2]; real = B[(c, y)]["op"]
        A = p["op"]
        cr = (p["old"] / p["ar_open"]) if p["ar_open"] > 1e-9 else None
        cash_share = (p["cash"] / p["inv"]) if p["inv"] > 1e-9 else None
        Bc = O.expected_operating_cash(p["IF"], 0.0, p["ar_close"], cr, 0.0, 0.0, p["inv"], cash_share, 0.0, 0.0) if cr is not None and cash_share is not None else None
        Cc = None if Bc is None else Bc + p["resid"]
        N = A - p["old"] + sum(q["old"] for q in h[-3:]) / len(h[-3:])
        for name, e in (("A_LAST_OPCASH", A), ("B_IF_PLUS_EXPORT_CLAIMS(residual excluded)", Bc), ("C_B_PLUS_LAST_RESIDUAL", Cc), ("N_LAST_OPCASH_WITH_SMOOTHED_COLLECTION", N)):
            rowsD.append([c, y, name, e, real, O.expected_operating_cash(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0) if False else (None if e is None else real - e), None if e in (None, 0) else (real - e) / abs(e)])
W("Expected_Cash_Candidates.csv", ["case", "year", "rule", "expected_at_opening", "realised_operating_cash", "error(realised-expected)", "relative_error"], rowsD)
rowsDS = []
for c in cases:
    for name in sorted(set(r[2] for r in rowsD)):
        es = [r for r in rowsD if r[0] == c and r[2] == name and r[6] is not None]
        if es:
            r44 = next((abs(r[5]) for r in es if r[1] == 2044), None); rowsDS.append([c, name, len(es), statistics.mean(abs(r[6]) for r in es), max(abs(r[5]) for r in es), r44])
W("Expected_Cash_Summary.csv", ["case", "rule", "years", "mean_abs_relative_error", "max_abs_error_trn", "abs_error_2044_trn"], rowsDS)
# ---------- E. staged funding on the Work ledger (all CP cases): plan with expectation, execute with realised cash
L = Rd("w7", "Results/Corporate_Funding_Ledger.csv"); LL = {(r["case"], int(r["year"])): r for r in L}; lc = sorted(set(r["case"] for r in L))
rowsE = []; maxd = 0.0; lagd = 0.0
for c in lc:
    yl = sorted(y for (cc, y) in LL if cc == c)
    for y in yl:
        r = LL[(c, y)]; f = lambda k: float(r[k]); real = f("operating_cash")
        hs = [float(LL[(c, k)]["operating_cash"]) for k in yl if k < y]; olds = [float(LL[(c, k)]["old_export_cash"]) for k in yl if k < y]
        if not hs: continue
        if r["expected_operating_cash_lagged"] not in ("", "nan"): lagd = max(lagd, abs(float(r["expected_operating_cash_lagged"]) - hs[-1]))
        rules = {"LAST": hs[-1], "MEAN3": sum(hs[-3:]) / len(hs[-3:]), "NORM_COLLECTION": hs[-1] - olds[-1] + sum(olds[-3:]) / len(olds[-3:])}
        kw = dict(opening=f("opening"), restricted=f("restricted"), floor=f("operating_floor"), commitments=f("contract_commitments"), maintenance=f("maintenance_demand"), expansion=f("expansion_demand"), legacy_room=f("legacy_room"), approval=f("credit_approval"))
        for rule, e in rules.items():
            s = O.staged_funding(expected=e, realised=real, **kw); maxd = max(maxd, abs(s["executed"]["investment_budget"] - f("investment_budget")), abs(s["executed"]["credit_request"] - f("credit_request")))
            rowsE.append([c, y, rule, e, real, s["revision"], s["planned"]["credit_request"], s["executed"]["credit_request"], s["planned"]["investment_budget"], s["executed"]["investment_budget"], s["overcommit"], s["planned"]["planned"], f("investment"), "APPROVAL_HELD_AT_LEDGER_VALUE_NOT_AN_EQUILIBRIUM"])
W("Staged_Funding.csv", ["case", "year", "rule", "expected_at_opening", "realised_operating_cash", "revision", "planned_credit_request", "executed_credit_request", "planned_budget", "executed_budget", "overcommit", "planned_investment_need", "ledger_realised_investment", "status"], rowsE)
rowsES = []
for c in lc:
    for rule in ("LAST", "MEAN3", "NORM_COLLECTION"):
        rs = [r for r in rowsE if r[0] == c and r[2] == rule and 2039 <= r[1] <= 2055]
        if rs: rowsES.append([c, rule, len(rs), sum(r[10] for r in rs), sum(1 for r in rs if r[10] > 1e-9), max(r[10] for r in rs), sum(r[6] for r in rs), sum(r[7] for r in rs), sum(abs(r[5]) for r in rs) / len(rs)])
W("Staged_Summary.csv", ["case", "rule", "years_2039_55", "overcommit_sum", "years_with_overcommit", "max_overcommit", "planned_credit_request_sum", "executed_credit_request_sum", "mean_abs_revision"], rowsES)
W("Staged_Replay_Check.csv", ["check", "rows", "max_abs_diff"], [["executed budget and request equal the Work ledger (rule independent)", len(rowsE), maxd], ["Work lagged expectation equals prior-year ledger operating cash", len(L), lagd]])
# ---------- F. branch diagnostics from the ledger (2041 three branches, 2043-44, cash 5/15/30, in-kind)
rowsF = []
for c in ("CP_ROW_BOTH", "CP_ROW_08", "CP_ROW_09", "CP_ROW_5", "CP_ROW_30", "CP_KIND"):
    for y in (2041, 2043, 2044, 2045):
        r = LL.get((c, y))
        if r: rowsF.append([c, y] + [float(r[k]) for k in ("opening", "operating_floor", "operating_cash", "contract_commitments", "credit_request", "credit_approval", "investment_self_funds", "investment_budget", "old_export_cash", "investment")] + ["DIAGNOSTIC_NO_BRANCH_PREFERRED"])
W("Branch_Diagnostics.csv", ["case", "year", "opening", "floor", "operating_cash", "commitments", "credit_request", "credit_approval", "own_funds", "budget", "old_export_cash", "investment", "status"], rowsF)
# ---------- G. primary statistics: definitions available and what they can/cannot identify
mof = {(r["item"], int(r["period"])): float(r["value"]) / 1e4 for r in Rd("ps", "Data/Extracted/MOF_r6.csv")}
sna = {int(r["period"]): float(r["value"]) / 1e3 for r in Rd("ps", "Data/Extracted/2024a1_jp.csv") if r["sheet"] == "年度" and r["item"] == "国内総生産" and r["cell"].endswith("15")}
g = lambda k, y: mof[(k, y)]
oc = [["ordinary profit FY2024", g("経常利益", 2024), "OBSERVED", "MOF, trn JPY, all industries ex finance"], ["operating profit FY2024", g("営業利益", 2024), "OBSERVED", ""], ["capex FY2024", g("設備投資", 2024), "OBSERVED", "investment section"],
      ["change in short + long borrowings FY2024-FY2023", g("短期借入金", 2024) + g("長期借入金", 2024) - g("短期借入金", 2023) - g("長期借入金", 2023), "DERIVED", "financing section"], ["change in cash and deposits", g("現金・預金", 2024) - g("現金・預金", 2023), "DERIVED", "year-end stocks"],
      ["change in retained earnings", g("利益剰余金", 2024) - g("利益剰余金", 2023), "DERIVED", "stock change, includes valuation and other items"],
      ["operating profit over nominal GDP", g("営業利益", 2024) / sna[2024], "DERIVED_REFERENCE", "definition differs from model IF"], ["ordinary profit over nominal GDP", g("経常利益", 2024) / sna[2024], "DERIVED_REFERENCE", ""],
      ["receivables, payables, inventory, depreciation, tax paid, dividends", None, "UNIDENTIFIED", "not in the acquired MOF tables; the accrual-to-cash bridge cannot be closed from observations"]]
W("Observed_Cash_Identity.csv", ["item", "value_trn_jpy", "status", "note"], oc)
W("Stat_Definitions.csv", ["model_item", "observed_counterpart", "scope_year_unit", "match"], [
    ["IF (accrual income measure)", "MOF operating/ordinary profit", "FY2023-24, trn JPY, all industries ex finance, sample survey", "definition differs; IF formula not in repository files"], ["export invoice / unpaid", "none (sales by customer not acquired)", "-", "UNIDENTIFIED"],
    ["cash gap", "none; would need receivables/payables stock changes", "-", "UNIDENTIFIED"], ["NFC deposits", "MOF cash and deposits; BOJ sheet33 N7", "stock", "scope differs"], ["labour cost", "MOF labour cost", "FY flow", "partial"]])
# ---------- H. evaluation, unidentified, sources, correction
W("Candidate_Evaluation.csv", ["candidate", "evidence", "reading", "status"], [
    ["X1 split operating cash into accrual income and cash gap", "Bridge_Rows.csv (identity residual 0)", "the gap, not only IF, carries the 2044 break; gap = unpaid payables - uncollected receivables + old collections - old payments", "IMPLEMENTED (diagnostic)"],
    ["X2 identify export claims inside the gap", "Decomposition.csv", "export unpaid and old collection are identifiable; a larger residual remains and is not plugged", "PARTIAL; residual UNID"],
    ["X3 opening expectation from IF + claim stocks", "Expected_Cash_Summary.csv rules B/C", "uses opening stocks and history rates; rates are history-derived artificial values", "ARTIFICIAL candidate; not adopted"],
    ["X4 plan with expectation, execute with realised cash", "Staged_Funding.csv, Staged_Summary.csv", "overcommit = plan above realised; expectation never spent", "IMPLEMENTED (default OFF)"],
    ["X5 cash-limited settlement", "opcash.settle_year", "conservation of cash and arrears; PRO_RATA is the native style, ORDER is diagnostic only", "NO NEW PRIORITY ADOPTED"]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
    ["IF internal formula (depreciation, tax accrual, interest)", "formula lives in the native model code that is not part of the repository files", "Work exports IF components by item"],
    ["item-level NFC claims (accrued, paid, old repayments) behind cash_gap", "only the aggregate gap is exported", "Work exports result['ledger'] and result['repayments'] rows for NFC"],
    ["domestic residual of the cash gap", "gap minus export claims; swing 2043->44 is the largest component", "same item export"],
    ["receivable, payable, inventory days and non-cash items by industry", "balance-sheet tables not acquired", "MOF annual balance sheet tables (cell-level)"],
    ["collection and payment rates for expectation", "no observation", "history-derived artificial values only"],
    ["causal direction between GDP fall and cash gap", "fixed-input comparison only", "native run with funding plan toggled"]])
W("Sources.csv", ["source", "scope"], [["w6 CashBridge.py/Settlement.py/AgentYear.py", "native definitions of the cash gap and clearing (81ee12e2)"], ["w7 Fixed_M1_M7_Trace.csv, Corporate_Funding_Ledger.csv, Annual.csv", "fixed outputs (506bf488)"], ["MOF_r6.csv", "corporate statistics FY2023/24, 100M JPY -> trn"], ["2024a1_jp.csv", "SNA FY nominal GDP"], ["extra primary fetch", "NONE"]])
cn = Rd("cw", "Results/Correction_Notice.csv")
W("Correction_Notice.csv", ["item", "previous_statement", "corrected_value", "where_to_check"], [[r["item"], r["previous_statement"], r["corrected_value"], r["where_to_check"]] for r in cn])
