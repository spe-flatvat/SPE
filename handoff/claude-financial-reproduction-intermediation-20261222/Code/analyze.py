"""Diagnostics over the fixed Work output.  usage: analyze.py <inputs_dir> <out_dir>   (deterministic; no model run, no fund creation)"""
import sys, os, csv, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, fin_reproduction as R
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def put(n, h, rs):
    with open(os.path.join(out, n), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(h); w.writerows(rs)
num = C.num
bank = C.rows(inp, "wf", "Results/Bank_Annual.csv"); ins = C.rows(inp, "wf", "Results/Insurance_Annual.csv"); cand = C.rows(inp, "wf", "Results/Candidate_Liquidity.csv")
B = {(r["series"], int(r["year"])): r for r in bank}; I = {(r["series"], int(r["year"])): r for r in ins}
SER = sorted({r["series"] for r in bank}); YRS = sorted({int(r["year"]) for r in bank})
g = lambda r, k: num(r.get(k))
# ---- 1 free-liquidity reproduction
rows1 = []
for (s, y), r in sorted(B.items()):
    got = R.free_liquidity_screen(g(r, "proxy_at_screen"), g(r, "proxy_encumbered"), g(r, "liq_min_parameter"), g(r, "deposits_at_screen")); bk = g(r, "signed_liquidity_at_screen")
    rows1.append([s, y, g(r, "proxy_at_screen"), g(r, "proxy_encumbered"), g(r, "liq_min_parameter"), g(r, "deposits_at_screen"), got, bk, None if got is None or bk is None else got - bk])
put("Free_Liquidity_Reproduction.csv", ["series", "year", "reserve_proxy_at_screen", "encumbered", "liq_min", "deposits_at_screen", "reproduced_free", "booked_signed_liquidity_at_screen", "diff"], rows1)
# ---- 2 candidate sequence reproduction
CG = collections.defaultdict(list)
for r in cand: CG[(r["series"], int(r["year"]))].append(r)
rows2, rows3 = [], []
for k in sorted(CG):
    cs = sorted(CG[k], key=lambda r: int(r["rank"])); c0 = cs[0]
    fl, fc = num(c0["free_liquidity_before"]), num(c0["free_capital_before"]); lc, cc = num(c0["liquidity_cost"]), num(c0["capital_cost"])
    seq, pool = R.sequential_candidates(fl, fc, [(c["id"], 0.0 if c["reason"] == "BELOW_HURDLE" else num(c["screened"])) for c in cs], lc, cc)  # BELOW_HURDLE = profitability screen taken as booked (not re-derived)
    for c, q in zip(cs, seq):
        rows2.append([k[0], k[1], c["id"], int(c["rank"]), num(c["screened"]), num(c["approved"]), q["approved"], q["approved"] - num(c["approved"]), c["reason"], ("SCREENED_OUT_BELOW_HURDLE(booked)" if c["reason"] == "BELOW_HURDLE" else q["reason"]), num(c["free_liquidity_before"]), q["free_liq_before"], num(c["free_liquidity_after"]), q["free_liq_after"]])
    # ---- 3 order sensitivity (no funds added): permutations of positive-request candidates
    pos = [(c["id"], num(c["screened"])) for c in cs if num(c["screened"]) > 0 and c["reason"] != "BELOW_HURDLE"]
    need = sum(r_ * lc for _, r_ in pos)
    if len(pos) >= 2 and need > fl + 1e-9:
        for perm in itertools.permutations(pos):
            sq, _ = R.sequential_candidates(fl, fc, list(perm), lc, cc); d = {x["id"]: x for x in sq}
            rows3.append([k[0], k[1], ">".join(p[0] for p in perm), fl, need, sum(x["liq_used"] for x in sq)] + [d[i]["approved"] if i in d else None for i in ("HH", "NFC", "GOV", "ROW")] + ["DIAGNOSTIC_ORDER_ONLY_NO_FUNDS_ADDED"])
put("Candidate_Sequence_Reproduction.csv", ["series", "year", "id", "rank", "screened_request(after hurdle)", "booked_approved", "reproduced_approved", "diff", "booked_reason", "reproduced_reason", "booked_free_before", "reproduced_free_before", "booked_free_after", "reproduced_free_after"], rows2)
put("Order_Sensitivity.csv", ["series", "year", "order", "free_liquidity", "required_liquidity_all", "liquidity_used", "HH_approved", "NFC_approved", "GOV_approved", "ROW_approved", "status"], rows3)
# ---- 4 liquidity recovery bridge: free_before(t) = R_open + CF - enc - L*(D_open + legacy - principal collected before screening)
rows4 = []
for (s, y), r in sorted(B.items()):
    p = B.get((s, y - 1)); fb = g(r, "signed_liquidity_at_screen")
    if fb is None or g(r, "bank_cash_flow") is None: continue
    ro, cf, enc, L = g(r, "reserves_open_proxy"), g(r, "bank_cash_flow"), g(r, "proxy_encumbered"), g(r, "liq_min_parameter"); do, leg = g(r, "deposits_open"), g(r, "legacy_deposit_net")
    pr_ = g(r, "principal_repaid"); recon = None if None in (ro, cf, enc, L, do, leg, pr_) else ro + cf - enc - L * (do + leg - pr_)
    rep_prior = g(p, "principal_repaid") if p else None; cre_prior = g(p, "approved_total") if p else None
    rows4.append([s, y, fb, recon, None if recon is None else recon - fb, ro, cf, enc, do, leg, L, rep_prior, None if rep_prior is None else L * rep_prior, cre_prior, None if cre_prior is None else (L + 0.05) * cre_prior, g(r, "principal_repaid"), g(r, "approved_total")])
put("Liquidity_Recovery_Bridge.csv", ["series", "year", "booked_free_before_candidates", "reconstructed", "diff", "reserve_open", "bank_cash_flow", "encumbered", "deposits_open", "legacy_deposit_net(+)", "liq_min", "prior_year_repayment", "prior_repayment_required_reserve_release(L x)", "prior_year_new_loans", "prior_new_loan_liquidity_cost((L+leak) x)", "this_year_repayment", "this_year_new_loans"], rows4)
# ---- 4b pool exhaustion summary per series (free liquidity before candidates)
rows4b = []
for s_ in SER:
    ys = [y for y in YRS if (s_, y) in B and g(B[(s_, y)], "signed_liquidity_at_screen") is not None]
    fr = {y: g(B[(s_, y)], "signed_liquidity_at_screen") for y in ys}; neg = [y for y in ys if fr[y] <= 1e-9]
    cf = sum(g(B[(s_, y)], "bank_cash_flow") or 0 for y in ys); lk = sum(g(B[(s_, y)], "reserve_leak_memo") or 0 for y in ys); rp = sum(g(B[(s_, y)], "principal_repaid") or 0 for y in ys); nl = sum(g(B[(s_, y)], "approved_total") or 0 for y in ys)
    r0, r1 = g(B[(s_, ys[0])], "reserves_open_proxy"), g(B[(s_, ys[-1])], "reserves_close")
    rows4b.append([s_, ys[0], ys[-1], r0, r1, cf, lk, nl, rp, g(B[(s_, ys[0])], "liq_min_parameter") * rp, len(neg), neg[0] if neg else None, max(fr.values()), fr[ys[-1]]])
put("Pool_Exhaustion_Summary.csv", ["series", "first_year", "last_year", "reserve_proxy_first_open", "reserve_proxy_last_close", "cum_bank_cash_flow", "cum_leak_on_new_loans", "cum_new_loans", "cum_repayments", "cum_required_reserve_release(L x repayments, first-year L)", "years_free_liquidity<=0", "first_year_free<=0", "max_free_before", "last_free_before"], rows4b)
# ---- 4c associated cash-flow components (cumulative; NOT an identity - the exact composition of bank_cash_flow is unidentified)
comp = ["bank_cash_flow", "legacy_deposit_net", "legacy_loan_net_hh", "legacy_loan_net_nfc", "bond_net", "dividends_paid", "reserve_leak_memo", "principal_repaid", "approved_total", "provision", "retention_for_equity"]
rows4c = []
for s_ in SER:
    rs = [B[(s_, y)] for y in YRS if (s_, y) in B and g(B[(s_, y)], "bank_cash_flow") is not None]
    rows4c.append([s_, len(rs)] + [sum(g(r, k) or 0 for r in rs) for k in comp] + ["ASSOCIATED_COMPONENTS_NOT_AN_IDENTITY"])
put("Cash_Flow_Component_Totals.csv", ["series", "years"] + comp + ["status"], rows4c)
# ---- 5 roll audit
rows5 = []
for (s, y), r in sorted(B.items()):
    p = B.get((s, y - 1))
    rr = R.reserve_roll(g(r, "reserves_open_proxy"), g(r, "bank_cash_flow"), g(r, "reserve_leak_memo")); rc = g(r, "reserves_close")
    dr = R.deposit_roll(g(r, "deposits_open"), g(r, "deposits_created"), g(r, "deposits_destroyed"), g(r, "legacy_deposit_net")); dc = g(r, "deposits_close")
    eo, ec, ret, prov = g(r, "equity_open"), g(r, "equity_close"), g(r, "retention_for_equity"), g(r, "provision")
    cont = lambda a, b: (None if p is None else R.continuity(g(p, a), g(r, b)))
    rows5.append([s, y, None if None in (rr, rc) else rr - rc, None if None in (dr, dc) else dr - dc, None if None in (eo, ec, ret, prov) else (ec - eo) - (ret - prov),
                  cont("reserves_close", "reserves_open_proxy"), cont("deposits_close", "deposits_open"), cont("equity_close", "equity_open"), cont("bonds_close", "bonds_open"), g(r, "net_interest_new"), g(r, "bank_reserve_close_residual"), g(r, "reserve_leak_memo"), g(r, "approved_total")])
put("Bank_Roll_Audit.csv", ["series", "year", "reserve_roll_diff", "deposit_roll_diff", "equity_roll_diff(dE-(retention-provision))", "cont_reserves", "cont_deposits", "cont_equity", "cont_bonds", "net_interest_new", "reserve_close_residual_memo", "reserve_leak_memo", "new_loans"], rows5)
# ---- 6 insurance pool audit
rows6 = []
for (s, y), r in sorted(I.items()):
    p = I.get((s, y - 1)); co, cc_, cp, ia = g(r, "custody_open"), g(r, "custody_close"), g(r, "coupon_paid"), g(r, "ins_actual")
    roll, st = R.custody_roll(co, cp, ia); inv = R.investable(g(r, "confirmed"), g(r, "floor"), g(r, "policy_benefit_diag")); w = g(r, "willing"); mn = None if None in (inv, w) else min(inv, w)
    bind = None if mn is None or ia is None else ("INVESTABLE" if abs(ia - inv) < 1e-9 and inv <= w else "WILLING" if abs(ia - w) < 1e-9 else "OFFER_REMAINDER_OR_OTHER")
    pr, be = g(r, "policy_premium_diag"), g(r, "policy_benefit_diag")
    rows6.append([s, y, co, cp, ia, cc_, None if None in (roll, cc_) else roll - cc_, g(r, "investable"), None if inv is None or g(r, "investable") is None else inv - g(r, "investable"), w, bind, None if None in (ia, mn) else mn - ia, pr, be, None if None in (pr, be) else pr - be, r["premium_cash_identified"] or None, r["benefit_cash_identified"] or None, None if p is None or g(p, "custody_close") is None or co is None else co - g(p, "custody_close"), st])
put("Insurance_Pool_Audit.csv", ["series", "year", "custody_open", "coupon_paid", "purchase", "custody_close", "roll_diff(open+coupon-purchase-close)", "investable_booked", "investable_diff(custody-floor-benefit_diag)", "willing", "binding", "unused_capacity(min(inv,willing)-purchase)", "premium_diag", "benefit_diag", "net_policy_diag(not in pool)", "premium_cash_identified", "benefit_cash_identified", "continuity_diff", "policy_cash_status"], rows6)
# ---- 7 SQ side-by-side 2043-2049
rows7 = []
for y in range(2043, 2050):
    a, b = B[("UW_SQ_ANCHOR", y)], B[("UW_SQ_BS", y)]; ia, ib = I[("UW_SQ_ANCHOR", y)], I[("UW_SQ_BS", y)]
    ca = {c["id"]: c for c in CG[("UW_SQ_ANCHOR", y)]}; cb = {c["id"]: c for c in CG[("UW_SQ_BS", y)]}
    f = lambda d, i, k: num(d[i][k]) if i in d else None
    rows7.append([y, f(ca, "NFC", "approved"), f(cb, "NFC", "approved"), f(ca, "GOV", "approved"), f(cb, "GOV", "approved"), f(ca, "GOV", "free_liquidity_before"), f(cb, "GOV", "free_liquidity_before"), f(ca, "NFC", "free_liquidity_before"), f(cb, "NFC", "free_liquidity_before"),
                  g(a, "reserves_open_proxy"), g(b, "reserves_open_proxy"), g(a, "deposits_open"), g(b, "deposits_open"), g(a, "principal_repaid"), g(b, "principal_repaid"), g(ia, "custody_open"), g(ib, "custody_open"), g(ia, "ins_actual"), g(ib, "ins_actual"), g(ia, "coupon_paid"), g(ib, "coupon_paid"), g(ia, "willing"), g(ib, "willing")])
put("SQ_2043_2049_Anchor_vs_BS.csv", ["year", "NFC_loan_approved_A", "NFC_loan_approved_BS", "GOV_approved_A", "GOV_approved_BS", "free_liq_at_GOV_A", "free_liq_at_GOV_BS", "free_liq_at_first_corp_A", "free_liq_at_first_corp_BS", "reserve_open_A", "reserve_open_BS", "deposits_open_A", "deposits_open_BS", "repaid_A", "repaid_BS", "custody_open_A", "custody_open_BS", "ins_purchase_A", "ins_purchase_BS", "coupon_A", "coupon_BS", "willing_A", "willing_BS"], rows7)
# ---- 8 observed vs model
het = {(r["subsector"], r["item"]): r for r in C.rows(inp, "wfa", "Data/BOJ_Heterogeneity_2026Q1.csv")}; sna = {r["item"]: r for r in C.rows(inp, "wfa", "Data/SNA_FIN_Income_FY2024.csv")}
rows8 = []
def ob(sub, item, basis): r = het[(sub, item)]; return (num(r["value_trn"]), r["cell"], "BOJ FoF 2026Q1 " + basis)
b0 = B[("UW_SQ_ANCHOR", 2027)]; i0 = I[("UW_SQ_ANCHOR", 2027)]  # 2026 is the opening anchor year with blank closing columns; first populated year is 2027
def row(label, o, mval, note, cls="OBSERVED_vs_MODEL"): rows8.append([label, o[0] if o else None, o[1] if o else None, o[2] if o else None, mval, note, cls])
row("bank deposit liabilities (BANK 現金・預金 liability)", ob("BANK_預金取扱機関", "A/L | 現金・預金", "stock"), g(b0, "deposits_close"), "model deposits_close SQ_ANCHOR 2027 (first populated year; observed is 2026Q1); model is a consolidated sector (boundary differs)")
row("bank loans (BANK 貸出 asset)", ob("BANK_預金取扱機関", "C/A | 貸出", "stock"), (g(b0, "loans_nfc_close") or 0) + (g(b0, "loans_hh_close") or 0), "model loans_nfc+loans_hh close 2027")
row("bank debt securities (BANK 債務証券 asset)", ob("BANK_預金取扱機関", "D/A | 債務証券", "stock"), g(b0, "bonds_close"), "model bonds_close = consolidated FIN bond residual incl. BOJ/ROW/insurer holdings (boundary mismatch)", "BOUNDARY_MISMATCH")
row("bank cash & deposits asset (BANK 現金・預金 asset; includes BOJ current accounts)", ob("BANK_預金取扱機関", "A/A | 現金・預金", "stock"), g(b0, "reserves_close"), "model reserves_close is a PROXY (not observed settlement-account balance)")
row("central bank deposits at BOJ (BOJ 日銀預け金 liability)", ob("BOJ_中央銀行", "Ab/L | 日銀預け金", "stock"), g(b0, "reserves_close"), "order of magnitude comparison only: sector split of BOJ deposits not identified")
row("insurance+pension debt securities", ob("INS_PEN_保険年金", "D/A | 債務証券", "stock"), g(i0, "insurer_bond_close"), "model insurer_bond_close 2027")
row("insurance+pension total liabilities", ob("INS_PEN_保険年金", "X/L | 金融負債残高合計", "stock"), g(i0, "fund_liab"), "model fund_liab; claims on life/annuity/pension reserves (Fb+Fc+Fd) include public/occupational pension rights (scope differs)", "SCOPE_DIFFERS")
row("insurance+pension financial assets", ob("INS_PEN_保険年金", "Z/A | 金融資産残高合計", "stock"), g(i0, "custody_open"), "model custody (cash-like pool only) is not total assets", "SCOPE_DIFFERS")
for k, lbl in (("interest_received", "FIN interest received FY2024"), ("invest_inc_policyholders", "investment income attributed to policyholders FY2024"), ("invest_inc_pension", "investment income attributed to pension FY2024")):
    r = sna[k]; row(lbl + " (SNA flow, accrual)", (num(r["value_trn"]), r["cell"], r["source"]), g(I[("UW_SQ_ANCHOR", 2027)], "coupon_paid") if "invest" in k else None, "model coupon_paid is government-bond coupon cash only; policyholder income is accrual and attributed, not cash", "ACCRUAL_vs_CASH")
put("Observed_vs_Model.csv", ["item", "observed_trn", "cell", "source", "model_trn", "note", "class"], rows8)
# ---- 9 central bank prohibitions
boj = C.rows(inp, "wf", "Results/BOJ_Annual.csv")
put("Prohibitions_Check.csv", ["item", "rows", "max_abs"], [["automatic_underwriting", len(boj), max(abs(num(r["automatic_underwriting"]) or 0) for r in boj)], ["new_reserves", len(boj), max(abs(num(r["new_reserves"]) or 0) for r in boj)]])
# ---- 10 assessment / unidentified / required outputs
put("Rule_Assessment.csv", ["id", "finding", "assessment", "evidence", "treatment"], [
 ["A1", "bank free liquidity = reserve proxy - encumbered - liq_min x deposits (deposits treated as liabilities); candidates share one pool in rank order HH, NFC, GOV, ROW", "REPRODUCED", "Free_Liquidity_Reproduction.csv; Candidate_Sequence_Reproduction.csv", "keep as the OFF rule"],
 ["A2", "reserve roll: close = open + bank cash flow - leakage memo; deposit roll: close = open + created - destroyed + legacy net; both exact", "EXACT IDENTITY", "Bank_Roll_Audit.csv", "ON uses the same identities as hard checks"],
 ["A3", "loan repayment destroys deposits and loans with no reserve inflow; free liquidity recovers only by liq_min x repayment (13.2%), while a new loan costs liq_min + leak (18.2%) per unit", "STRUCTURAL ASYMMETRY (rule-consistent)", "Liquidity_Recovery_Bridge.csv; tests T05", "repayment is not an automatic reserve increase (kept)"],
 ["A4", "the shared pool is consumed in rank order; reversing GOV and NFC changes who is financed, not total liquidity used (no fund added)", "ORDER DEPENDENT ALLOCATION", "Order_Sensitivity.csv", "diagnostic only; no re-ranking proposed"],
 ["A5", "equity roll: dE = retention - provision exactly; but net_interest_new (loan interest) is 0 in all 232 bank-years, so retained earnings are not formed from the modelled loan/bond interest", "FORMATION PATH NOT CONNECTED (INFO)", "Bank_Roll_Audit.csv", "None kept for loan-interest-driven profit; not calibrated"],
 ["A6", "bank_reserve_close_residual is a numerical identity residual (max about 4e-14), not a plug", "NO RESERVE PLUG IN THE FIXED OUTPUT", "Bank_Roll_Audit.csv", "reported; none used"],
 ["B1", "insurer investable = custody - floor - benefit_diag; purchase = min(investable, willing, remaining offer); custody close = open + coupon paid - purchase", "REPRODUCED / EXACT", "Insurance_Pool_Audit.csv", "keep as OFF rule"],
 ["B2", "premium and benefit cash are not in the custody roll; their diagnostic proxies (about 4.0 / 4.4) appear only as a one-year reserve deduction, and identified cash columns are empty", "PREMIUM/BENEFIT/REDEMPTION CASH UNIDENTIFIED", "Insurance_Pool_Audit.csv", "ON path accepts identified cash only; otherwise status UNIDENTIFIED_POLICY_CASH"],
 ["B3", "2047 SQ difference (1.185 vs 12.317) is the same finite custody being spent in a different year: A spends 11.68 in 2045 while BS spends 1.02 there because the bank took the placement; the 2046 purchases are 12.26 vs 11.73", "TIMING OF A FINITE POOL", "SQ_2043_2049_Anchor_vs_BS.csv", "no replenishment candidate has evidence"],
 ["C1", "public social-security reserves are separate from the private insurer pool", "KEPT SEPARATE", "tests T07k", "refused in custody_roll"],
 ["D1", "observed stocks: bank securities and insurer liabilities differ in boundary/scope from the consolidated model FIN", "BOUNDARY / SCOPE INFO", "Observed_vs_Model.csv", "no calibration, no residual fill"]])
put("Evidence_Class_And_Unidentified.csv", ["item", "class", "treatment", "note"], [
 ["bank reserve proxy vs observed BOJ settlement balances", "PROXY (model) / OBSERVED stock exists only for sector totals", "None", "split of BOJ deposits to banks vs other holders not identified"],
 ["bank loan interest income, funding cost, FISIM", "UNIDENTIFIED in the fixed trace (net_interest_new = 0)", "None", "SNA FY2024 FIN interest received 36.148 / paid 35.952 are observed accruals but not mapped to the bank agent"],
 ["bank capital requirement beyond k_min", "ASSUMPTION", "kept", "capital never binds in the fixed output"],
 ["bank cash-flow composition (bank_cash_flow)", "NOT RECONSTRUCTED", "None", "linear fit over bank columns left residual up to 10.5; only roll identities are asserted"],
 ["insurer premium, benefit, maturity redemption cash", "UNIDENTIFIED (columns empty)", "None", "diagnostic proxies kept out of the pool"],
 ["insurer reinvestment of redemptions", "UNIDENTIFIED", "None", "no maturity ladder in fixed inputs"],
 ["public pension / social-security funds", "OUT OF SCOPE (separate scope)", "excluded", "no free use"],
 ["non-bank financial corporations (other intermediaries, funds)", "OBSERVED stocks only (BOJ 2026Q1 OTHER_INT, FUND)", "not modelled as separate agents here", "boundary item for the next Work"]])
put("Required_Additional_Outputs.csv", ["output", "content", "purpose"], [
 ["bank cash-flow ledger by counterparty", "decomposition of bank_cash_flow into government, external, BOJ, non-bank settlements (signed, entry-level)", "reserve proxy origin; removes the linear-fit gap"],
 ["bank interest ledger", "loan interest received, deposit interest paid, bond coupon received by bank (agent-level)", "profit formation instead of exogenous retention"],
 ["insurer premium/benefit/redemption cash ledger", "identified cash by agent and year; maturity ladder of held bonds", "enables a replenishment candidate"],
 ["per-candidate liquidity trace with margin flags", "already present (Candidate_Liquidity); add margin flag when |margin| < 5% of requirement", "knife-edge years"],
 ["non-bank financial pool", "reserves/deposits/securities of OTHER_INT and FUND as separate agents", "bank vs non-bank distinction"]])
print("analyze done", len(rows2), len(rows3), len(rows5), len(rows6))
