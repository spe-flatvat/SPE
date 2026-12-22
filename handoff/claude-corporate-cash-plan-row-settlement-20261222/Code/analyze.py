"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, plan as P, expect as E
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rows_):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows_)
def g(x): return "" if x is None else repr(float(x))
num = C.num
AT = C.rows(inp, "w4", "Results/Accepted_Timing.csv"); ID = C.rows(inp, "w4", "Results/Investment_Delivery_Window.csv"); NC = C.rows(inp, "w4", "Results/NFC_Cash_Sources.csv"); OS = C.rows(inp, "w4", "Results/Order_Stages.csv")
at = {(r["case"], int(r["year"])): r for r in AT}; cases = sorted({r["case"] for r in AT}); years = range(2039, 2044)
# ---- 1 funds reconciliation ----
rows_ = []
for (case, y), r in sorted(at.items()):
    dep_o, dep_c = num(r["opening_nfc_deposit"]), num(r["closing_nfc_deposit"]); cn, rn, fn = num(r["nfc_ledger_cash_net"]), num(r["nfc_ledger_repayment_net"]), num(r["nfc_ledger_financing_net"])
    d1 = num(r["nfc_invoice_receipts"]) - num(r["nfc_invoice_disbursements"])
    de, ab, dr = num(r["r2_deposit_at_evaluation"]), num(r["r2_add_back_principal"]), num(r["r2_excluded_gross_loan_draw"]); funds = num(r["repayment_funds_nfc"]); pp = num(r["principal_paid_nfc"])
    rec = P.reconcile_funds(de, ab, dr); fl = P.floor_identity(de, dr)
    cls = "FLOOR_FUNDS_EQ_PRINCIPAL" if fl and abs(funds - pp) <= 1e-6 else ("DUE_MET_SLACK" if funds >= num(r["contract_total_due_nfc"]) - 1e-9 else "OTHER")
    rows_.append([case, y, g(dep_o), g(dep_c), g(cn), g(rn), g(fn), g(P.deposit_bridge(dep_o, cn, rn, fn) - dep_c), g(d1), g(num(r["trial_operating_cash_at_accepted_point"])), g(de), g(ab), g(dr), g(rec - funds if rec is not None else None), g(de - dr), g(funds), g(pp), g(num(r["contract_total_due_nfc"])), g(num(r["closing_overdue_nfc"])), g(num(r["credit_executed"])), cls])
W("Funds_Reconciliation.csv", ["case", "year", "deposit_open", "deposit_close", "ledger_cash_net", "ledger_repayment_net", "ledger_financing_net", "bridge_residual", "invoice_receipts_minus_disbursements", "trial_operating_cash_model", "deposit_at_evaluation", "principal_addback", "gross_loan_draw", "r2_recon_minus_table", "deposit_eval_minus_draw", "repayment_funds", "principal_paid", "contract_due", "closing_overdue", "credit_executed", "funds_class"], rows_)
FR = rows_
# ---- 2 operating cash definitions ----
oc = []
for (case, y), r in sorted(at.items()):
    rec_, dis = num(r["nfc_invoice_receipts"]), num(r["nfc_invoice_disbursements"]); om = num(r["trial_operating_cash_at_accepted_point"])
    oc.append([case, y, g(rec_), g(dis), g(rec_ - dis), g(om), g(rec_ - om), g(num(r["consumption_nfc_cash"])), g(num(r["investment_nfc_cash"])), g(num(r["government_supplies_nfc_cash"])), g(num(r["export_nfc_cash"])), g(num(r["unidentified_or_other_nfc_cash"]))])
W("Operating_Cash_Definitions.csv", ["case", "year", "total_receipts", "total_disbursements", "receipts_minus_disbursements", "operating_cash_model_trial", "receipts_minus_model_operating_cash", "consumption_cash", "investment_cash", "government_cash", "export_cash", "other_cash"], oc)
# ---- 3 export trace and offset bound ----
exp_rows = []; byk = {}
for r in ID:
    k = (r["case"], int(r["year"]))
    if r["payer"] == "ROW" and r["item"] == "exports": byk.setdefault(k, {})["export"] = r
    if r["payer"] == "NFC" and r["payee"] == "ROW" and r["item"] == "import_content_of_exports": byk.setdefault(k, {})["imp"] = r
nfc_row = {}
for r in NC:
    if r["payer"] == "NFC" and r["payee"] == "ROW": a = nfc_row.setdefault((r["case"], int(r["year"])), [0.0, 0.0]); a[0] += num(r["accrued"]); a[1] += num(r["paid"])
cum = {}
for (case, y), d in sorted(byk.items()):
    e, im = d["export"], d["imp"]; acc, cash = num(e["order"]), num(e["cash"]); linked = num(im["cash"]); allp = nfc_row.get((case, y), [None, None])[1]
    s0 = P.export_settlement(acc, cash, None); sl = P.export_settlement(acc, cash, linked); sa = P.export_settlement(acc, cash, allp)
    cum[case] = cum.get(case, 0.0) + s0["unpaid"]; a = at[(case, y)]; short = num(a["contract_total_due_nfc"]) - num(a["principal_paid_nfc"])
    exp_rows.append([case, y, g(acc), g(cash), e["terms"], e["reason"], e["seller_consents"], g(num(e["cap"])), g(s0["unpaid"]), g(cum[case]), g(num(e["undelivered"])), g(linked), g(allp), g(sl["offset"]), g(sa["offset"]), g(short), g(P.required_export_cash_fraction(short, acc)), g(sl["offset"] / short) if short > 1e-9 else "", "LINKED_OFFSET_NOT_EXECUTED_CURRENCY_CONTRACT_UNIDENTIFIED"])
W("Export_Settlement_Trace.csv", ["case", "year", "export_accrued", "export_cash_paid", "terms", "reason", "seller_consents", "cap", "unpaid_year", "cumulative_unpaid_in_window", "ledger_undelivered", "nfc_to_row_import_content_of_exports_paid", "nfc_to_row_all_paid", "offset_upper_bound_linked", "offset_upper_bound_all_nfc_to_row", "contract_shortfall_principal", "required_export_cash_fraction", "linked_offset_over_shortfall", "status"], exp_rows)
ER = exp_rows
# observed receivable period (MOF corporate statistics 2018FY all industries, 1.85 months) -> static scale only
rp = 1.85 / 12.0; sc = []
for row in exp_rows:
    acc = float(row[2]); sc.append([row[0], row[1], g(acc), g(rp), g(acc * (1 - rp)), g(acc * rp), "STATIC_SCALE_ONLY_NOT_A_ROW_FUNDING_SOURCE"])
W("Export_Receivable_Scale.csv", ["case", "year", "export_accrued", "observed_receivable_period_over_year(1.85/12)", "cash_if_receivable_period_equals_all_industry_mean", "year_end_receivable_if_so", "status"], sc)
# ---- 4 ex-ante plan vs realised ----
pr = []
for (case, y), r in sorted(at.items()):
    if y == 2039: continue
    p = at[(case, y - 1)]; o = bycase = None
    osr = [x for x in OS if x["case"] == case and int(x["year"]) == y][0]; pre = at[(case, y - 1)]
    wanted = num(r["firm_nominal_replacement_order"]) + num(r["firm_nominal_expansion_order"]); capo = num(r["opening_capacity_shadow"]); dep = num(r["opening_nfc_deposit"]); due = num(r["contract_total_due_nfc"])
    ex_p = E.gdp_expectation(num(osr["previous_output"]), num(osr["previous_growth"]))
    prev_osr = [x for x in OS if x["case"] == case and int(x["year"]) == y - 1][0]
    ocp = num(pre["trial_operating_cash_at_accepted_point"]); prc, pdi = num(pre["nfc_invoice_receipts"]), num(pre["nfc_invoice_disbursements"])
    for rule in ("PERSIST", "SCALE_BOTH"):
        if rule == "PERSIST": e_oc = P.expected_operating_cash("PERSIST", prev_cash=ocp)
        else: e_oc = P.expected_operating_cash("SCALE_BOTH", prev_receipts=prc, prev_disb=pdi, expected_output=ex_p, prev_output=num(osr["previous_output"]))
        pl = P.investment_plan(dep, e_oc, due, wanted, capo)
        pr.append([case, y, rule, g(dep), g(e_oc), g(due), g(wanted), g(capo), g(pl["planned_repay"]), g(pl["planned_shortfall"]), g(pl["planned_internal_investment"]), g(pl["planned_credit"]), g(pl["unfunded_wanted"]), g(num(r["principal_paid_nfc"])), g(num(r["closing_overdue_nfc"])), g(num(r["contemporaneous_investment"])), g(num(r["credit_approved"])), g(num(r["trial_operating_cash_at_accepted_point"])), g(e_oc / num(r["trial_operating_cash_at_accepted_point"]) - 1 if e_oc is not None and num(r["trial_operating_cash_at_accepted_point"]) else None), "STATIC_EX_ANTE_PLAN_NOT_ENDOGENOUS"])
W("Plan_vs_Realised.csv", ["case", "year", "operating_cash_rule", "opening_deposit", "expected_operating_cash", "contract_due_known_at_opening", "wanted_investment_nominal", "opening_credit_cap", "planned_repay", "planned_shortfall", "planned_internal_investment", "planned_credit", "unfunded_wanted", "realised_principal_paid", "realised_closing_overdue", "realised_investment", "realised_credit", "realised_operating_cash", "expected_over_realised_minus_1_operating_cash", "status"], pr)
# ---- 5 contract order sensitivity ----
co = []
for (case, y), r in sorted(at.items()):
    inst = [(y, num(r["contract_installment_nfc"])), (y - 1, num(r["prior_overdue_nfc"]))]; f = num(r["repayment_funds_nfc"])
    for o in ("OLDEST_FIRST", "NEWEST_FIRST", "PRO_RATA"):
        pd_, up, lf = P.apply_payment(inst, f, o); co.append([case, y, o, g(inst[0][1]), g(inst[1][1]), g(f), g(sum(pd_)), g(sum(a for _, a in up)), g(up[0][1]), g(up[1][1]), g(lf), g(num(r["closing_overdue_nfc"])), g(sum(a for _, a in up) - num(r["closing_overdue_nfc"]))])
W("Contract_Order_Sensitivity.csv", ["case", "year", "order", "current_instalment", "prior_overdue", "funds", "paid_total", "unpaid_total", "unpaid_current_vintage", "unpaid_prior_vintage", "leftover", "table_closing_overdue", "unpaid_minus_table"], co)
# ---- 6 2041 orders by funding status ----
o41 = []
for case in ("TIME_SQ", "TIME_F", "TIME_N3", "TIME_BOTH", "TIME_BOTH08", "TIME_BOTH09"):
    s = {}
    for r in ID:
        if r["case"] == case and r["year"] == "2041":
            grp = "EXPORT_ROW_TO_NFC" if (r["payer"] == "ROW" and r["item"] == "exports") else ("TERMS_UNIDENTIFIED_OTHER" if r["reason"] == "TERMS_UNIDENTIFIED" else ("LIMIT" if r["reason"].startswith("LIMIT") else "FULFILLED"))
            a = s.setdefault(grp, [0.0, 0.0, 0.0, 0.0]); a[0] += num(r["order"]); a[1] += num(r["cash"]); a[2] += num(r["credit"]); a[3] += num(r["undelivered"])
    for grp, a in sorted(s.items()): o41.append([case, grp, g(a[0]), g(a[1]), g(a[2]), g(a[3])])
W("Orders_Funding_2041.csv", ["case", "group", "order", "cash", "credit", "undelivered"], o41)
# ---- 7 2041 summary across six fixed-input cases ----
sm = []
for case in ("TIME_SQ", "TIME_F", "TIME_N3", "TIME_BOTH", "TIME_BOTH08", "TIME_BOTH09"):
    r = at[(case, 2041)]; p = [x for x in pr if x[0] == case and x[1] == 2041 and x[2] == "PERSIST"][0]; e = [x for x in ER if x[0] == case and x[1] == 2041][0]
    sm.append([case, g(num(r["opening_nfc_deposit"])), g(num(p[4])), g(num(r["trial_operating_cash_at_accepted_point"])), g(num(r["contract_total_due_nfc"])), g(num(p[8])), g(num(r["principal_paid_nfc"])), g(num(r["closing_overdue_nfc"])), g(num(r["firm_nominal_replacement_order"]) + num(r["firm_nominal_expansion_order"])), g(num(r["contemporaneous_investment"])), g(num(p[11])), g(num(r["credit_approved"])), e[2], e[3], e[13], FR[[i for i, x in enumerate(FR) if x[0] == case and x[1] == 2041][0]][20]])
W("Summary_2041.csv", ["case", "opening_deposit", "expected_operating_cash_PERSIST", "realised_operating_cash_model", "contract_due", "planned_repay_PERSIST", "realised_principal_paid", "realised_closing_overdue", "wanted_investment", "realised_investment", "planned_credit_PERSIST", "realised_credit", "export_accrued", "export_cash_paid", "linked_offset_upper_bound", "funds_class"], sm)
# ---- 8 static evidence / decision tables ----
W("Sources.csv", ["id", "content", "locator", "category", "relevance_and_limits", "status"], [
 ["M1", "Customs (MOF) share of currency in Japan's trade by half-year, exports and imports, by region/country, CSV time series", "https://www.customs.go.jp/toukei/shinbun/tuuka.html (2025 H2 release 2026-01-29)", "observed statistic series", "Shows export currency mix exists and is observed (the 2025H2 table's first block lists USD 51.1 / JPY 34.7 / EUR 6.3 / CNY 2.2 / AUD 1.3 / other 4.4, region label not visible in extracted text). Model invoices have currency UNIDENTIFIED; no currency is assigned. Share of currency is not a payment-term statistic.", "SEARCH_RESULT_ONLY"],
 ["M2", "Corporate Statistics (MOF) item definition: notes receivable + accounts receivable (sales receivables), operating unpaid amounts, excluding doubtful claims", "https://www.e-stat.go.jp/surveyitems/items/359010011", "observed definition", "Defines the claim concept (claims vs cash). Aggregate by industry/size; no export/domestic split and no seller-specific recovery rate.", "SEARCH_RESULT_ONLY"],
 ["M3", "MOF corporate statistics note: sales-receivable turnover period (receivables / sales x 12), FY2018 all industries all sizes 1.85 months; manufacturing 1.64-2.45 months and non-manufacturing 1.07-1.97 months by capital size", "https://www.mof.go.jp/pri/reference/ssc/japan/japan02_15.pdf", "observed statistic (FY2018)", "Used only as a static scale: year-end receivable about 15% of annual sales. Not an export-specific rate, not a model parameter, FY2018 not 2040s.", "SEARCH_RESULT_ONLY"],
 ["M4", "Prior Claude sources N1-N8 (Civil Code Art.489, 136/137, FSA, Tankan, BOJ reserve system)", "pc Results/Sources.csv", "reused", "Unchanged; Art.488 text still not confirmed.", "REUSED_FROM_PRIOR"],
 ["M5", "Work ledger: export invoice row terms UNIDENTIFIED, seller_consents False, cap 0, reason TERMS_UNIDENTIFIED, cash 0 (27/30 case-years)", "w4 Results/Investment_Delivery_Window.csv", "Work fixed output", "Model-internal fact. Cash 0 is an outcome of unidentified terms and ROW cash after other payments, not an observed payment behaviour.", "FIXED_INPUT"],
 ["M6", "Work ledger: NFC pays ROW cash in full for import_content_of_exports (21.8-28.8 per year across the window) while export receivable stays unpaid", "w4 Results/Investment_Delivery_Window.csv, NFC_Cash_Sources.csv", "Work fixed output", "Same counterparty, directly linked item: basis of an offset upper bound. Currency, contract and consent are unidentified, so no offset is executed.", "FIXED_INPUT"]])
W("Candidate_Evaluation.csv", ["candidate", "function", "fixed_input_evidence", "evidence_kind", "status", "limited_ON_condition_or_resolution"], [
 ["R2 funds definition reconciliation", "plan.reconcile_funds, floor_identity, deposit_bridge", "Funds_Reconciliation: 30/30 identities; 22/30 floor (funds equals principal by construction), 8/30 slack", "identity", "IDENTIFIED_DIAGNOSTIC", "Funds in floor cases carry no information beyond principal paid; legitimate in-year receipt replenishment is inside the bridge (no double use in ledger)."],
 ["contract repayment ledger without deferral", "plan.apply_payment", "Contract_Order_Sensitivity: unpaid total identical under 3 orders", "static", "IMPLEMENTED_OFF", "Ordering changes only vintage of overdue, not its total. Aging consequences (interest, classification) not modelled; no priority adopted."],
 ["ex-ante contract-honouring investment plan", "plan.investment_plan + expect.InfoSet", "Plan_vs_Realised (48 plan rows)", "static ex-ante plan from opening information", "IMPLEMENTED_OFF_STATIC", "Needs an expectation-to-operating-cash rule; PERSIST (prior-year model operating cash) is a placeholder, not evidence."],
 ["expected operating cash, SCALE_BOTH on invoice receipts/disbursements", "plan.expected_operating_cash", "negative of order -100 to -170: invoice net is not operating cash", "rejected definition", "REJECTED_DEFINITION", "Operating cash definition must be fixed before any scaling rule."],
 ["export cash settlement", "plan.export_settlement", "Export_Settlement_Trace; terms unidentified, ROW pays only own cash", "static + assumption flag", "STOP_TERMS_UNIDENTIFIED", "Executable only with a payment-term/currency/consent source; auto ROW funding forbidden."],
 ["linked offset (export vs import content of exports)", "plan.export_settlement(offset_cap)", "offset upper bound 21.8-28.8 per year (window)", "static upper bound", "NOT_EXECUTED", "Needs same-currency, consent and contract evidence; offset shifts shortfall to ROW's other payees (CLR etc.), not new funds."],
 ["receivable-period scale", "Export_Receivable_Scale", "1.85 months all-industry FY2018", "observed scale only", "INFO_ONLY", "Would require a ROW funding counterpart; not a source of cash."]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
 ["export payment terms, currency, consent", "invoice terms UNIDENTIFIED; no contract data", "contract or observed payment-term series by exporter and currency"],
 ["ROW cash available for exports after other priorities", "ROW payment order among exports, income, transfers not identified", "BOP settlement ledger with priority evidence"],
 ["operating cash definition (trial_operating_cash vs invoice net)", "Work column D_nfc_operating_cash_raw not documented", "Work definition of the trial column"],
 ["expectation-to-operating-cash rule", "no observed expectation data by seller", "survey or Owner-approved rule"],
 ["ex-ante committed investment / contract identifiers", "no dated order IDs in ledger", "order/contract ledger"],
 ["priority between principal repayment and investment payment", "no primary rule", "contract/supervisory evidence or Owner decision"],
 ["Civil Code Art.488 text", "not retrievable", "e-Gov text"],
 ["0.5, 0.05, 5-year equal instalments", "no external calibration", "external source or Owner decision"],
 ["ledger meaning of nfc_ledger_repayment_net (+ sign)", "column definition not documented", "Work definition"]])
print("analyze OK", len(FR), len(ER), len(pr), len(co))
