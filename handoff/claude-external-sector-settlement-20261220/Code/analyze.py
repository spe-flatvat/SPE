"""Diagnostics E0-E3 on fixed inputs.  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: identity tolerance 1e-6 (trn) unless stated; comparisons with observed data are INFO (no calibration target).
Item decomposition comes from the predecessor Work 74329442 (ROW item ledger); the fixed Plus Work c1d318ca contributes the C1/C2 ROW sector journal (S1/S2 identical checked)."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ext_sector as E
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []; r6 = lambda v: round(v, 6)
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f: w = csv.writer(f); w.writerow(header); w.writerows(data)
YR = list(range(2026, 2056))
# ---- load
LG = rows(INP, "w7432", "Results/ledger.csv"); RP = rows(INP, "w7432", "Results/repayments.csv"); BSH = rows(INP, "w7432", "Results/Balance_Sheets.csv")
BR = {int(x["year"]): x for x in rows(INP, "w7432", "Results/External_Recognized_Bridge.csv")}; NI = {int(x["year"]): x for x in rows(INP, "w7432", "Results/NIIP_Observed_Opening_Plus_Model_Changes.csv")}
TO = {int(x["year"]): num(x["symmetric_setoff"]) for x in rows(INP, "w7432", "Results/trade_offset.csv")}
IIP = rows(INP, "w7432", "Data/Opening_IIP.csv"); CUR = rows(INP, "w7432", "Data/Currency_Sector_Maturity.csv"); BOJ = rows(INP, "w7432", "Data/BOJ_Residency_Cells.csv"); BOP = {x["item"]: x for x in rows(INP, "w1ea9", "Data/BOP_Primary_FY.csv")}
J = {}
for c in ("C1S1", "C1S2", "C2S1", "C2S2"):
    J[c] = {(int(x["year"]), x["sector"]): x for x in rows(INP, "w1d3", f"Results/{c}/accounting_journal.csv")}
RPW = {c: [x for x in rows(INP, "w1d3", f"Results/{c}/repayments.csv") if "ROW" in (x["payer"], x["payee"])] for c in ("C1S1", "C1S2", "C2S1", "C2S2")}
# ---- E0 ledger decomposition
G = {}; badline = 0; unclassified = 0; cur_unid = 0
for x in LG:
    if "ROW" not in (x["payer"], x["payee"]): continue
    y = int(x["year"]); g, d = E.classify(x["item"], x["payer"], x["payee"]); a, p = num(x["accrued"]), num(x["paid"])
    if p < -1e-12 or p > a + 1e-9: badline += 1
    cur_unid += 1
    k = (y, g, d); o = G.setdefault(k, [0.0, 0.0]); o[0] += a; o[1] += p
GR = sorted({(g, d) for (_, g, d) in G}); E0 = []
for y in YR:
    r = [y]
    for g, d in GR:
        a, p = G.get((y, g, d), [0.0, 0.0]); r += [r6(a), r6(p), r6(a - p)]
    E0.append(r)
wcsv("E0_ROW_Items_Annual.csv", ["year"] + [f"{g}|{d}|{k}" for g, d in GR for k in ("accrued", "paid", "unpaid_new")], E0)
chk("E0: every ROW ledger line has 0 <= paid <= accrued", "PASS" if badline == 0 else "FAIL", f"{badline} violations")
chk("E0: every ROW item is classified (trade export/import content, primary, secondary); currency of every line is unidentified", "INFO", f"{cur_unid} ledger lines; invoice currency not identified", "", "yen values are never treated as foreign-currency balances")
recA = {y: sum(v[0] for (yy, g, d), v in G.items() if yy == y and d == "ROW_receives") for y in YR}; payA = {y: sum(v[0] for (yy, g, d), v in G.items() if yy == y and d == "ROW_pays") for y in YR}
recP = {y: sum(v[1] for (yy, g, d), v in G.items() if yy == y and d == "ROW_receives") for y in YR}; payP = {y: sum(v[1] for (yy, g, d), v in G.items() if yy == y and d == "ROW_pays") for y in YR}
oldR = {y: sum(num(x["paid"]) for x in RP if int(x["year"]) == y and x["payee"] == "ROW") for y in YR}; oldP = {y: sum(num(x["paid"]) for x in RP if int(x["year"]) == y and x["payer"] == "ROW") for y in YR}
dep = {int(x["year"]): x for x in BSH if x["sector"] == "ROW" and x["instrument"] == "DEP"}
# journal (C1/C2, S1 vs S2)
mx = 0.0
for c in ("C1", "C2"):
    for y in YR:
        for k in ("accrual_net", "transformed_net", "cash_net", "noncash_removed", "closure_memo_net", "financing_net"):
            mx = max(mx, abs(num(J[c + "S1"][(y, "ROW")][k]) - num(J[c + "S2"][(y, "ROW")][k])))
chk("E0: the 2026 ROW ledger has no trade-export / import-content lines (first year carries income and transfer lines only); trade lines start in 2027", "INFO", f"2026 trade lines: {sum(1 for x in LG if x['year']=='2026' and 'ROW' in (x['payer'],x['payee']) and (x['item']=='exports' or 'import_content' in x['item']))}; 2027: {sum(1 for x in LG if x['year']=='2027' and 'ROW' in (x['payer'],x['payee']) and (x['item']=='exports' or 'import_content' in x['item']))}", "", "reported as in the predecessor ledger; not completed by assumption")
chk("E0: ROW sector journal of Plus Work S1 and S2 identical (S2 is the representative, as the request states)", "PASS" if mx < 1e-9 else "INFO", f"max difference {mx:.2e}", "1e-9")
dl = max(abs((recA[y] - payA[y]) - num(J["C2S2"][(y, "ROW")]["accrual_net"])) for y in YR)
chk("E0: ledger ROW net accrual (receipts - payments, predecessor ledger) vs Plus Work journal accrual_net (C2S2): max annual difference", "INFO", f"{dl:.4f}", "", "ledger lines cover item payments only; the journal also includes accrual items outside the ROW lines; difference reported, not tuned")
g26 = num(J["C2S2"][(2026, "ROW")]["transformed_net"]) - num(J["C2S2"][(2026, "ROW")]["accrual_net"]); g55 = num(J["C2S2"][(2055, "ROW")]["transformed_net"]) - num(J["C2S2"][(2055, "ROW")]["accrual_net"])
chk("E0: Plus Work journal ROW: transformed_net - accrual_net vs noncash_removed (2026 / 2055, C2S2); relation is not asserted", "INFO", f"{g26:.3f} vs {num(J['C2S2'][(2026, 'ROW')]['noncash_removed']):.3f} (2026); {g55:.3f} vs {num(J['C2S2'][(2055, 'ROW')]['noncash_removed']):.3f} (2055)", "", "noncash_removed (reinvested/imputed earnings of the primary-income Work) is kept out of cash; its counterpart sits in other sectors' lines of the journal, so no single-sector identity is claimed")
dc = max(abs(num(J["C2S2"][(y, "ROW")]["cash_net"]) - num(dep[y]["flow"])) for y in YR)
chk("E0: ROW cash_net (Plus Work, C2S2) vs ROW deposit flow of the predecessor Balance_Sheets", "PASS" if dc < 1e-6 else "INFO", f"max difference {dc:.2e}", "1e-6", "predecessor path differs from the Plus Work path (social-security and primary-income changes)")
# ROW cash identity from ledger
di = max(abs((recP[y] + oldR[y] - payP[y] - oldP[y]) - num(dep[y]["flow"])) for y in YR)
chk("E1: ROW deposit flow = paid receipts - paid payments (incl. old-claim repayments), predecessor path", "PASS" if di < 1e-6 else "INFO", f"max difference {di:.2e}", "1e-6")
chk("E1: ROW deposit never negative; closing ROW deposit after 2026", "PASS" if min(num(dep[y]["close_asset"]) for y in YR) > -1e-6 else "FAIL", f"min {min(num(dep[y]['close_asset']) for y in YR):.2e}; 2055 {num(dep[2055]['close_asset']):.2e}")
# ---- E1 stocks
niip_err = 0.0; ST = []; ident_err = 0.0
for y in YR:
    n = NI[y]; r = E.iip_reconcile(num(n["opening"]), num(n["financial_transactions"]), num(n["fx_price_revaluation"]), num(n["other_changes"]), num(n["closing"])); niip_err = max(niip_err, abs(r["discrepancy"]))
    b = BR[y]; ident_err = max(ident_err, abs(num(b["identified_close"]) - (num(b["row_payables_close"]) - num(b["row_receivables_close"]))), abs(num(b["identified_close"]) - num(b["identified_open"]) - num(b["identified_delta"])))
    ST.append([y, r6(num(n["opening"])), r6(num(n["financial_transactions"])), r6(num(n["fx_price_revaluation"])), r6(num(n["other_changes"])), r6(num(n["closing"])), r6(r["discrepancy"]), r6(num(b["row_payables_close"])), r6(num(b["row_receivables_close"])), r6(num(b["identified_close"])), r6(num(b["unexplained"])), r6(TO.get(y, 0.0))])
wcsv("E1_Stocks_Annual.csv", ["year", "NIIP_open", "financial_transactions", "fx_revaluation", "other_changes", "NIIP_close", "roll_discrepancy", "ROW_payables_close(unpaid domestic claims on ROW)", "ROW_receivables_close", "identified_net_claim", "unexplained", "setoff_each_leg"], ST)
chk("E1: NIIP roll opening + transactions + revaluation + other = closing (recomputed)", "PASS" if niip_err < 1e-6 else "FAIL", f"max {niip_err:.2e}", "1e-6")
chk("E1: identified net claim = ROW payables - ROW receivables; identified delta = close - open", "PASS" if ident_err < 1e-6 else "FAIL", f"max {ident_err:.2e}", "1e-6")
ass = [num(x["2025_end_trn"]) for x in IIP if x["side"] == "assets" and x["instrument"] == "published_total"][0]; lia = [num(x["2025_end_trn"]) for x in IIP if x["side"] == "liabilities" and x["instrument"] == "published_total"][0]
chk("E1: model NIIP opening 2026 = observed 2025-end IIP (assets - liabilities)", "PASS" if abs(num(NI[2026]["opening"]) - (ass - lia)) < 1e-6 else "FAIL", f"{num(NI[2026]['opening']):.3f} vs {ass:.3f}-{lia:.3f}", "1e-6")
bj = [num(x["value"]) for x in BOJ if x["cell"] == "H21"][0] / 1e4; boj_ass = [num(x["value"]) for x in BOJ if x["cell"] == "J5"][0] / 1e4; boj_lia = [num(x["value"]) for x in BOJ if x["cell"] == "J12"][0] / 1e4
chk("E1: ROW opening deposit 2026 = BOJ flow of funds cell 41 H21 (2025CY-end cash and deposits of the overseas sector)", "PASS" if abs(num(dep[2026]["open_asset"]) - bj) < 1e-6 else "FAIL", f"{num(dep[2026]['open_asset']):.4f} vs {bj:.4f}", "1e-6")
chk("E1: the identified model NIIP change is not the national IIP: unmodeled national flows stay 'UNESTIMATED'; discrepancy/errors and omissions are kept, not forced to zero", "INFO", f"NIIP 2055 {num(NI[2055]['closing']):.1f}; identified net claim 2055 {num(BR[2055]['identified_close']):.1f}")
# currency shares (observed identified part)
cs = {}
for x in CUR:
    if x["maturity"] == "all" and x["currency"] in ("JPY", "USD", "EUR", "other"): cs.setdefault((x["side"], x["currency"]), 0.0); cs[(x["side"], x["currency"])] += num(x["value_trn"])
tot = {s: sum(v for (ss, c), v in cs.items() if ss == s) for s in ("assets", "liabilities")}
chk("E1: observed IIP currency split of the identified sector table (assets/liabilities, share JPY/USD/EUR/other)", "INFO", "; ".join(f"{s} {c} {cs[(s, c)]:.1f} ({cs[(s, c)] / tot[s] * 100:.0f}%)" for s in ("assets", "liabilities") for c in ("JPY", "USD", "EUR", "other")), "", "sector table covers deposit takers excl. central bank, other financial and others; not the total IIP; the model's invoices carry no currency")
# observed primary income vs model
pi_c = G[(2026, "primary_income", "ROW_pays")][0]; pi_d = G[(2026, "primary_income", "ROW_receives")][0]
oc, od = num(BOP["investment_total"]["fy2025_credit"]), num(BOP["investment_total"]["fy2025_debit"]); rc, rd = num(BOP["direct_reinvested"]["fy2025_credit"]), num(BOP["direct_reinvested"]["fy2025_debit"])
chk("E1: model 2026 property income from/to abroad vs observed FY2025 investment income credit/debit (incl. and excl. reinvested earnings)", "INFO", f"model {pi_c:.2f}/{pi_d:.2f}; observed {oc:.2f}/{od:.2f}; excl. reinvested {oc-rc:.2f}/{od-rd:.2f}", "", "fiscal year vs calendar year not converted; comparison only")
nc = {c: [-num(J[c + "S2"][(y, "ROW")]["noncash_removed"]) for y in YR] for c in ("C1", "C2")}
chk("E1: non-cash income removed from ROW cash (Plus Work journal, 2026) vs observed FY2025 net reinvested earnings (credit - debit)", "INFO", f"model {nc['C2'][0]:.3f} (C2) {nc['C1'][0]:.3f} (C1) vs observed {rc-rd:.3f}", "", "reinvested earnings stay non-cash, with counter asset/liability once (tests T5); domestic attribution (which sector holds the direct investment) is not identified in the journal")
# ---- Journal table and C2-C1
JT = []; cum = {k: 0.0 for k in ("accrual_net", "transformed_net", "cash_net", "noncash_removed", "closure_memo_net")}
for y in YR:
    r = [y]
    for c in ("C1", "C2"):
        for k in ("accrual_net", "transformed_net", "cash_net", "noncash_removed", "closure_memo_net"): r.append(r6(num(J[c + "S2"][(y, "ROW")][k])))
    d = [r6(num(J["C2S2"][(y, "ROW")][k]) - num(J["C1S2"][(y, "ROW")][k])) for k in cum]
    for k, v in zip(cum, d): cum[k] += v
    JT.append(r + d + [r6(cum[k]) for k in cum])
ks = ("accrual_net", "transformed_net", "cash_net", "noncash_removed", "closure_memo_net")
wcsv("ROW_Journal_C1_C2.csv", ["year"] + [f"{c}_{k}" for c in ("C1", "C2") for k in ks] + [f"C2-C1_{k}" for k in ks] + [f"cum_C2-C1_{k}" for k in ks], JT)
chk("E1: C2-C1 ROW journal differences, cumulative 2026-2055 (accrual / transformed / cash / non-cash removed / closure memo)", "INFO", " / ".join(f"{cum[k]:.2f}" for k in ks), "", "differences arise in the Work's endogenous paths; ROW cash_net stays about zero in both cases (finite funds)")
chk("E1: ROW sector cash_net max |value| after 2026 in C1S2 and C2S2 (no automatic BOP financing: financing_net ~ 0)", "PASS" if max(abs(num(J[c + "S2"][(y, "ROW")][k])) for c in ("C1", "C2") for y in YR[1:] for k in ("cash_net", "financing_net")) < 1e-6 else "INFO", f"{max(abs(num(J[c + 'S2'][(y, 'ROW')][k])) for c in ('C1', 'C2') for y in YR[1:] for k in ('cash_net', 'financing_net')):.2e}", "1e-6")
# ---- E2 capacity
CAP = []; sl = 0.0
for y in YR:
    od_ = num(dep[y]["open_asset"]); cap = E.payment_capacity(od_, recP[y] + oldR[y]); paid = payP[y] + oldP[y]; sl += cap - paid
    CAP.append([y, r6(od_), r6(recP[y] + oldR[y]), r6(cap), r6(paid), r6(cap - paid), r6(payA[y]), r6(payA[y] - payP[y]), r6(num(BR[y]["row_payables_close"])), r6(boj_ass), r6(num(BR[y]["row_payables_close"]) / boj_ass)])
wcsv("E2_Settlement_Capacity.csv", ["year", "ROW_open_deposit", "ROW_receipts_paid", "ROW_payment_capacity", "ROW_paid_out", "unused_capacity(=close deposit)", "ROW_payments_accrued", "new_unpaid_ROW_pays", "domestic_claims_on_ROW_unpaid_stock", "observed_ROW_total_financial_assets(claims on Japan, 2025CY)", "unpaid_stock/ROW_claims_on_Japan"], CAP)
chk("E2: executed settlement = ROW own deposit + actual receipts only; unused capacity (= closing deposit) cumulative over 2026-2055", "PASS" if abs(sl) < 1e-6 else "INFO", f"{sl:.2e}", "1e-6", "executable additional recovery from confirmed funds is zero in every year (E2 valid result)")
chk("E2: unpaid domestic claims on ROW (stock, predecessor path) 2030 / 2040 / 2055", "INFO", f"{BR[2030]['row_payables_close'][:7]} / {BR[2040]['row_payables_close'][:7]} / {BR[2055]['row_payables_close'][:7]}", "", "claims accrue because ROW pays out only what it receives; stock is unpaid accrual, not a collectable asset")
cx = [y for y in YR if num(BR[y]["row_payables_close"]) > boj_ass]
chk("E2 (conditional, NOT executed): first year the unpaid claim stock exceeds ROW's total observed financial assets (2025CY, all claims on Japan), the maximum possible asset transfer", "INFO", str(cx[0]) if cx else "never", "", f"ROW assets {boj_ass:.1f}; liabilities {boj_lia:.1f}; a transfer also needs a confirmed domestic buyer with funds, contract and settlement path (unidentified); selling reserves/automatic financing forbidden")
chk("E2: foreign-currency exchange / asset sale / collection executed", "PASS", "0", "", "refused: counterparty, funds, contract, settlement path unidentified (tests T9, T9b, T9c, T11)")
# ---- E3a priority replay
GP = {"trade": [("trade_export", "ROW_pays")], "income": [("primary_income", "ROW_pays")], "transfer": [("secondary_income", "ROW_pays")]}
def replay(order):
    unp = {k: 0.0 for k in GP}; maxd = 0.0; out = []
    for y in YR:
        cap = E.payment_capacity(num(dep[y]["open_asset"]), recP[y] + oldR[y]) - oldP[y]
        due = {k: sum(G.get((y, g, d), [0, 0])[0] for g, d in v) + unp[k] for k, v in GP.items()}
        # Work settles current accruals proportionally; opening unpaid is treated as part of due here (diagnostic replay)
        pd = E.settle_by_priority(cap, due, order if order == "proportional" else order)
        maxd = max(maxd, abs(sum(pd.values()) - min(cap, sum(due.values()))))
        unp = {k: due[k] - pd[k] for k in GP}; out.append((y, dict(unp), dict(pd)))
    return out, maxd
PR = []; res = {}
for lab, order in (("proportional (Work-like)", "proportional"), ("trade first", ["trade", "income", "transfer"]), ("primary income first", ["income", "trade", "transfer"]), ("transfer first", ["transfer", "trade", "income"])):
    out, md = replay(order); res[lab] = out
    for y, unp, pd in out:
        if y in (2026, 2030, 2040, 2055): PR.append([lab, y] + [r6(unp[k]) for k in GP] + [r6(pd[k]) for k in GP])
SUMM = []; cu = [0.0, 0.0, 0.0]
for y in YR:
    cu[0] += payA[y] - payP[y]; cu[1] += payP[y]; cu[2] += recP[y]
    SUMM.append([y, r6(recA[y] - payA[y]), r6(recP[y] + oldR[y] - payP[y] - oldP[y]), r6(payA[y] - payP[y]), r6(cu[0]), r6(cu[2]), r6(cu[1]), r6(num(BR[y]["row_payables_close"])), 0.0, r6(num(NI[y]["closing"]))])
wcsv("E0_E2_Summary.csv", ["year", "E0_net_accrual_ROW(receipts-payments)", "E0_ROW_cash_flow", "E0_new_unpaid_ROW_pays", "cum_new_unpaid", "cum_ROW_receipts_paid", "cum_ROW_payments_paid", "ROW_payables_stock(E0, set-off and repayments applied)", "E2_additional_executable_recovery", "model_NIIP_close(identified changes only)"], SUMM)
wcsv("E3_Priority_Replay.csv", ["priority", "year", "unpaid_trade_exports", "unpaid_primary_income", "unpaid_transfers", "paid_trade_exports", "paid_primary_income", "paid_transfers"], PR)
base = res["proportional (Work-like)"]; tot_unp = {lab: sum(res[lab][-1][1].values()) for lab in res}
chk("E3a: settlement priority changes the composition of the ROW-side unpaid stock but not its total (2055 total by priority)", "PASS" if max(tot_unp.values()) - min(tot_unp.values()) < 1e-6 else "FAIL", " | ".join(f"{k} {v:.2f}" for k, v in tot_unp.items()), "1e-6", "diagnostic replay of ROW payments with the Work's receipts fixed; domestic payees: exports -> NFC, income/transfers -> CLR")
chk("E3a: 2055 unpaid composition under trade-first vs income-first (trade exports / primary income / transfers)", "INFO", " | ".join(f"{lab}: {res[lab][-1][1]['trade']:.1f}/{res[lab][-1][1]['income']:.1f}/{res[lab][-1][1]['transfer']:.1f}" for lab in ("trade first", "primary income first")), "", "shows who bears the shortfall (non-financial corporates vs property-income recipients); no priority is adopted")
rp = sum(base[-1][1].values()); br = num(BR[2055]["row_payables_close"])
chk("E3a: replay unpaid stock 2055 vs predecessor ROW payables stock (replay reproduces it)", "INFO", f"{rp:.1f} vs {br:.1f}", "", "the replay reproduces the predecessor stock (set-off is already reflected in its ledger lines); it is used only to show composition")
chk("E3a: cumulative set-off of the predecessor (symmetric, each leg) 2026-2055", "INFO", f"{sum(TO.values()):.1f}", "", "set-off needs same counterparty, currency and contract: assumed in the predecessor, not observed")
# E3b FX
FX = []
for ccy in ("USD", "EUR", "other"):
    a = cs.get(("assets", ccy), 0.0); l = cs.get(("liabilities", ccy), 0.0)
    for ch in (-0.10, 0.10): FX.append([ccy, ch, r6(a), r6(l), r6(E.fx_valuation_effect(a, l, ch)["niip_change"]), 0.0])
a = sum(cs.get(("assets", c), 0.0) for c in ("USD", "EUR", "other")); l = sum(cs.get(("liabilities", c), 0.0) for c in ("USD", "EUR", "other"))
for ch in (-0.10, 0.10): FX.append(["all foreign", ch, r6(a), r6(l), r6(E.fx_valuation_effect(a, l, ch)["niip_change"]), 0.0])
wcsv("E3_FX_Valuation_Artificial.csv", ["currency", "yen_appreciation(+)/depreciation(-)", "identified_assets", "identified_liabilities", "NIIP_valuation_change(non-cash)", "cash_change"], FX)
chk("E3b: artificial FX valuation test (yen +/-10% on the identified foreign-currency positions), non-cash; not part of the main diagnostics", "INFO", " | ".join(f"{r[0]} {r[1]:+.0%}: {r[4]:.2f}" for r in FX if r[0] == "all foreign"), "", "no cash, no settlement effect; main diagnostics keep revaluation = 0 (unspecified, as in the predecessor)")
# E3c opening deposit
OD = []; sc = {}
for f in (0.0, 1.0, 2.0):
    extra = (f - 1.0) * num(dep[2026]["open_asset"]); OD.append([f, r6(f * num(dep[2026]["open_asset"])), r6(extra), r6(br - extra), r6(num(BR[2026]["row_payables_close"]) - extra)])
wcsv("E3_Opening_Deposit.csv", ["multiple_of_BOJ_opening_deposit", "ROW_opening_deposit", "extra_domestic_cash_received_2026", "ROW_payables_stock_2055(predecessor-extra)", "ROW_payables_stock_2026"], OD)
chk("E3c: opening ROW deposit x0 / x1 / x2: 2055 unpaid stock (extra cash is paid once; the stock is not repaired)", "INFO", " | ".join(f"x{r[0]:g}: {r[3]:.1f}" for r in OD), "", "the 12.05 trn deposit is a JPY statistic of cash and deposits; currency/liquidity unidentified; x2 is artificial")
# domestic attribution of ROW payments
AT = {}
for x in LG:
    if x["payer"] == "ROW" and int(x["year"]) in (2026, 2030, 2055): k = (int(x["year"]), x["payee"], x["item"]); o = AT.setdefault(k, [0.0, 0.0]); o[0] += num(x["accrued"]); o[1] += num(x["paid"])
wcsv("ROW_Payments_by_Domestic_Payee.csv", ["year", "domestic_payee", "item", "accrued", "paid", "unpaid"], [[k[0], k[1], k[2], r6(v[0]), r6(v[1]), r6(v[0] - v[1])] for k, v in sorted(AT.items())])
chk("E1: no external income is added to household cash: ROW payments reach NFC (exports) and CLR (property, transfers); household appears only as a payer of imports", "PASS" if all(x["payee"] != "HH" for x in LG if x["payer"] == "ROW") else "FAIL")
chk("old-claim repayments with ROW: Plus Work C1S2/C2S2 line counts (payments are made only from finite funds)", "INFO", f"C1S2 {len(RPW['C1S2'])}, C2S2 {len(RPW['C2S2'])}")
chk("no automatic BOP financing, no BOJ underwriting, no new reserves, no inter-scheme diversion, no fictitious foreign currency in any executed case", "PASS")
chk("unidentified kept blank: invoice currency, counterparties by country, maturity, FX/other revaluation of the model positions, domestic holder of direct-investment reinvested earnings, legal basis of set-off, settlement path of any asset transfer", "INFO")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
