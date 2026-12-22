"""usage: analyze.py <inputs_dir> <out_dir>. Deterministic. Fixed inputs only; scenario parameters are ARTIFICIAL diagnostics."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, extacct as X, rowfund as R
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rws):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rws)
Rd = lambda tag, rel: C.rows(inp, tag, rel); U = "UNID"
nat = Rd("w5", "Results/Native_ROW_NFC.csv"); iip = Rd("oi", "Data/Opening_IIP.csv"); bp = {r["item"]: r for r in Rd("bp", "Data/BOP_Primary_FY.csv")}
cs = Rd("oi", "Data/Currency_Sector_Maturity.csv"); chg = {r["side"]: r for r in Rd("oi", "Results/Observed_IIP_2025_Changes.csv")}
I = {(r["side"], r["instrument"]): float(r["2025_end_trn"]) for r in iip}
g = lambda r, k: C.num(r[k]) or 0.0
# 1 ROW need decomposition (120 rows)
N = {}; rows1 = []
for r in nat:
    c, y = r["case"], int(r["year"]); rec = g(r, "row_old_export_cash_received_by_nfc") + g(r, "row_old_export_cash_received_by_fin") + g(r, "row_old_export_cash_received_by_other")
    N[(c, y)] = dict(op=g(r, "row_export_unpaid_open"), new=g(r, "row_export_new_unpaid"), cl=g(r, "row_export_unpaid_close"), rec=rec, alld=g(r, "row_old_all_cash_disbursed"), imp=g(r, "row_linked_import_cash"), exp_cash=g(r, "row_current_export_cash"), dep=g(r, "row_closing_model_deposit"))
    n = N[(c, y)]; cls = sum(g(r, k) for k in r if k.startswith("row_") and (k.endswith("_close_asset") or k.endswith("_close_liability")) and not k.startswith("row_DEP"))
    rows1.append([c, y, g(r, "row_current_export_invoice") - g(r, "row_linked_import_invoice"), n["imp"], n["exp_cash"], n["rec"], n["alld"] - n["rec"], n["alld"], n["op"], n["new"], n["cl"], n["dep"], cls,
                  "AGGREGATE_INVOICE_SURPLUS_NOT_SOLVENCY: ROW pays only from own receipts; no ROW debt, bank or government split in model (UNID)"])
W("ROW_Need_Decomposition.csv", ["case", "year", "invoice_balance_exports_minus_imports", "linked_import_cash_received", "current_export_cash_paid", "old_export_claim_recovery", "other_disbursed", "all_disbursed", "export_unpaid_open", "export_new_unpaid", "export_unpaid_close", "closing_deposit", "non_deposit_balance_sheet_items", "note"], rows1)
# 2 ROW obligations observed
def ratio(c, s): return float(c) / s if s else None
obl = [["direct investment", I[("assets", "direct_investment")], "direct_total", bp["direct_total"]["fy2025_credit"]], ["portfolio (bonds+equity)", I[("assets", "portfolio")], "portfolio_total", bp["portfolio_total"]["fy2025_credit"]],
       ["  of which bond interest (income only)", I[("assets", "portfolio")], "portfolio_bond_interest", bp["portfolio_bond_interest"]["fy2025_credit"]], ["other investment (loans, deposits)", I[("assets", "loans")] + I[("assets", "currency_deposits")] + I[("assets", "other_accounts")], "other_investment", bp["other_investment"]["fy2025_credit"]]]
W("ROW_Obligations_Observed.csv", ["instrument", "japan_asset_stock_2025_end(ROW liability)", "bop_item", "fy2025_income_receivable_from_ROW", "implied_rate_reference", "maturity", "borrower_split_government_bank_firm", "status"],
  [[a, b, c, d, ratio(d, b), U, U, "REFERENCE_ONLY: FY flow vs CY-end stock, equity/bond mix, not a contract or coefficient"] for a, b, c, d in obl])
# 3 scope audit of holder shares
tot = {}; 
for r in cs:
    if r["maturity"] == "all": tot[(r["side"], r["sector"])] = tot.get((r["side"], r["sector"]), 0.0) + float(r["value_trn"])
A_tot = sum(v for (s, k), v in tot.items() if s == "assets"); L_tot = sum(v for (s, k), v in tot.items() if s == "liabilities")
A_pub = I[("assets", "published_total")]; L_pub = I[("liabilities", "published_total")]
sh = {k: v / A_tot for (s, k), v in tot.items() if s == "assets"}
rows3 = [["denominator: currency-table asset total", A_tot, A_tot / A_pub, "share of published IIP assets 1805.634"], ["published IIP assets", A_pub, 1.0, ""], ["not covered by currency table (published minus table)", A_pub - A_tot, (A_pub - A_tot) / A_pub, "instrument/sector composition UNID"],
         ["reserve assets (official)", I[("assets", "reserves")], I[("assets", "reserves")] / A_pub, "outside the three private-sector columns by definition"], ["direct investment", I[("assets", "direct_investment")], I[("assets", "direct_investment")] / A_pub, "sector split not in table"],
         ["deposit-takers share within table", tot[("assets", "deposit_takers_ex_cb")], sh["deposit_takers_ex_cb"], "share of the table only"], ["other financial share within table", tot[("assets", "other_financial")], sh["other_financial"], "share of the table only"],
         ["financial sectors (two) within table", tot[("assets", "deposit_takers_ex_cb")] + tot[("assets", "other_financial")], sh["deposit_takers_ex_cb"] + sh["other_financial"], "the '93%' applies ONLY to this table"],
         ["financial sectors as share of ALL published assets (lower bound if the rest were non-financial)", tot[("assets", "deposit_takers_ex_cb")] + tot[("assets", "other_financial")], (tot[("assets", "deposit_takers_ex_cb")] + tot[("assets", "other_financial")]) / A_pub, "NOT an estimate of true holdings"]]
W("Scope_Audit.csv", ["item", "value_trn", "share", "note"], [r + [] for r in rows3])
# 4 observable domestic holders
rows4 = []
for r in cs:
    if r["maturity"] == "all": rows4.append([r["side"], r["sector"], r["currency"], r["cell"], r["value_trn"], "OBSERVED_STOCK_NOT_PURCHASE_OBLIGATION"])
for hh in ("households", "insurance_pension", "non_financial_corporations(separate)", "government"): rows4.append(["assets", hh, "all", U, U, "not separable in fixed inputs (inside 'other financial'/'others' or outside table)"])
W("Domestic_Holder_Observable.csv", ["side", "holder", "currency", "cell", "value_trn", "status"], rows4)
# 5 stage order
W("Contract_Stage_Order.csv", ["order", "stage", "information_allowed", "forbidden"], [
    [1, "opening balances", "previous year-end balances only", "current-year sales/investment results"], [2, "expectation and funds plan", "opening info (InfoSet)", "same-year realised outcomes"],
    [3, "ROW request and buyer bid formed independently", "opening claims, opening buyer funds, offer rate, required yield", "other side's final decision, BOP residual, observed 29.684 as automatic supply"],
    [4, "contract and screening", "match only on agreed qty/price/currency/maturity", "unfunded or unmatched execution"], [5, "delivery and settlement within year", "ROW pool from native old-claim recovery; coupon, redemption, then export claims", "using proceeds before they are raised"],
    [6, "year-end issuance / exchange and proceeds settle NFC claims", "executed quantity capped by claims held", "double use of the same deposit"], [7, "closing roll", "transactions, valuation, other separate", "residual plug"]])
# 6 scenarios
info = {(r["policy"], r["year"]): r for r in Rd("pc", "Results/Trade_Finance_Window.csv")}
mp = {"ROW_SQ": "SQ", "ROW_F": "F", "ROW_N3": "N3_COMMON_PERSONAL_TAX", "ROW_BOTH": "N3_REPLACE_100"}
LIQ = 0.18159428651214327; START = 2039; MAT = 5; LIMIT = 30.0; REQ_Y = 0.02
SCEN = {"S1_EXCHANGE_IN_KIND": dict(kind="exch", offer=0.03, nb=0.0, bank=0.0), "S2_FUNDED_nb5": dict(kind="cash", offer=0.03, nb=5.0, bank=0.0), "S2_FUNDED_nb15": dict(kind="cash", offer=0.03, nb=15.0, bank=0.0),
        "S2_FUNDED_nb30": dict(kind="cash", offer=0.03, nb=30.0, bank=0.0), "S2U_UNMATCHED_nb15": dict(kind="cash", offer=0.015, nb=15.0, bank=0.0), "S3_INTERMEDIATED_nb15_bank15": dict(kind="cash", offer=0.03, nb=15.0, bank=15.0)}
H = ("nfc", "nonbank", "bank")
def run(case, sc):
    p = SCEN[sc]; E = 0.0; face = {h: 0.0 for h in H}; sched = {}; od_c = {h: 0.0 for h in H}; od_r = {h: 0.0 for h in H}; cumc = 0.0; cumnb = 0.0; rows = []
    for y in range(2026, 2056):
        n = N[(case, y)]
        if y < START: E = n["cl"]; continue
        Eo = E; fo = dict(face); accr = {h: p["offer"] * fo[h] for h in H}
        due_c = {h: accr[h] + od_c[h] for h in H}; mat = sched.pop(y, {h: 0.0 for h in H}); due_r = {h: mat[h] + od_r[h] for h in H}
        Cd, Rd_ = sum(due_c.values()), sum(due_r.values()); wf = R.service_waterfall(n["rec"], Cd, Rd_)
        pe = min(wf["remainder"], Eo); unused = wf["remainder"] - pe
        paid_c = {h: (wf["coupon_paid"] * due_c[h] / Cd if Cd > 0 else 0.0) for h in H}; paid_r = {h: (wf["redemption_paid"] * due_r[h] / Rd_ if Rd_ > 0 else 0.0) for h in H}
        for h in H: od_c[h] = due_c[h] - paid_c[h]; od_r[h] = due_r[h] - paid_r[h]; face[h] -= paid_r[h]
        Ea = Eo + n["new"] - pe
        req = R.form_request({"opening_claims": Eo}, Eo, LIMIT, p["offer"]); rem = req["qty"]; qn = qk = qx = 0.0; reason = ""
        if p["kind"] == "exch":
            q, reason = R.match(req, R.form_bid(Eo, LIMIT, REQ_Y)); q = min(q, Ea); qx = q; face["nfc"] += q; sched.setdefault(y + MAT, {h: 0.0 for h in H})["nfc"] += q
        else:
            q1, reason = R.match(req, R.form_bid(p["nb"], p["nb"], REQ_Y)) if p["nb"] > 0 else (0.0, "NO_BID"); qn = min(q1, rem, Ea); rem -= qn
            qk = 0.0; cap = None
            if p["bank"] > 0:
                if (mp[case], str(y)) in info:
                    cap = float(info[(mp[case], str(y))]["bank_capacity_units"]); cap = cap if cap > 1e-6 else 0.0; q2, r2 = R.match(R.form_request({}, rem, rem, p["offer"]), R.form_bid(p["bank"], min(p["bank"], cap), REQ_Y)); qk = min(q2, Ea - qn)
                    reason = reason + "|" + r2
            if qn > 0: face["nonbank"] += qn; sched.setdefault(y + MAT, {h: 0.0 for h in H})["nonbank"] += qn
            if qk > 0: face["bank"] += qk; sched.setdefault(y + MAT, {h: 0.0 for h in H})["bank"] += qk
        P = qn + qk; E = Ea - P - qx
        cn = paid_c["nfc"] + paid_r["nfc"]; nfc_cash = pe + P + cn; delta = nfc_cash - n["rec"]; cumc += accr["nfc"] * 0 + sum(accr.values())
        cumnb += qn - paid_c["nonbank"] - paid_r["nonbank"]
        tot_claims = E + sum(face.values()) + sum(od_c.values()) + sum(od_r.values()); cum_cd = cumc
        liq = LIQ * qk if (p["bank"] > 0 and qk >= 0 and y <= 2043) else ("" if p["bank"] <= 0 else U)
        rows.append([sc, case, y, Eo, n["new"], n["rec"], sum(due_c.values()), sum(due_r.values()), wf["coupon_paid"], wf["redemption_paid"], pe, unused, req["qty"], qn, qk, qx, P + qx, req["qty"] - (P + qx), reason,
                     E, face["nfc"], face["nonbank"], face["bank"], sum(od_c.values()), sum(od_r.values()), nfc_cash, delta, cn, cumnb, liq, sum(accr.values()), tot_claims, tot_claims - n["cl"], cum_cd, tot_claims - n["cl"] - cum_cd, 0.0, "ARTIFICIAL_DIAGNOSTIC_FIXED_INPUT_NOT_ENDOGENOUS"])
    return rows
HDR = ["scenario", "case", "year", "export_claims_open", "export_new_unpaid", "native_old_recovery_pool", "coupon_due_incl_overdue", "redemption_due_incl_overdue", "coupon_paid", "redemption_paid", "paid_to_export_claims", "pool_unused", "row_request_qty", "executed_nonbank_cash", "executed_bank_credit", "executed_in_kind", "executed_total", "unmet_request",
       "match_reason", "export_claims_close", "bond_held_nfc", "bond_held_nonbank", "bond_held_bank", "overdue_coupon", "overdue_redemption", "nfc_cash", "nfc_cash_delta_vs_native", "nfc_cash_from_bonds", "nonbank_deposit_net_cum", "bank_liquidity_used", "primary_income_accrued", "resident_total_claims_on_ROW", "claims_delta_vs_native", "cum_accrued_coupon", "claims_identity_residual", "row_cash_effect", "status"]
ALL = []
for sc in SCEN:
    for case in sorted(mp): ALL += run(case, sc)
W("Scenario_Annual.csv", HDR, ALL)
ix = {k: i for i, k in enumerate(HDR)}
summ = []
for sc in SCEN:
    for case in sorted(mp):
        for lab, a, b in (("2039-2043", 2039, 2043), ("2039-2055", 2039, 2055)):
            rs = [r for r in ALL if r[0] == sc and r[1] == case and a <= r[2] <= b]; s = lambda k: sum(r[ix[k]] for r in rs)
            last = rs[-1]; summ.append([sc, case, lab, s("executed_total"), s("unmet_request"), s("nfc_cash_delta_vs_native"), s("coupon_paid"), s("redemption_paid"), s("overdue_coupon") * 0 + last[ix["overdue_coupon"]], last[ix["overdue_redemption"]], last[ix["export_claims_close"]],
                                         last[ix["bond_held_nfc"]] + last[ix["bond_held_nonbank"]] + last[ix["bond_held_bank"]], last[ix["claims_delta_vs_native"]], s("bank_liquidity_used") if all(isinstance(r[ix["bank_liquidity_used"]], float) for r in rs) else "", s("pool_unused")])
W("Scenario_Summary.csv", ["scenario", "case", "period", "executed_total", "unmet_request", "nfc_cash_delta_sum", "coupon_paid_sum", "redemption_paid_sum", "overdue_coupon_end", "overdue_redemption_end", "export_claims_end", "bonds_outstanding_end", "claims_delta_vs_native_end", "bank_liquidity_used_sum", "pool_unused_sum"], summ)
# 7 ledger replay (principal side through Books/rowfund) SQ, S2_FUNDED_nb15, 2039-2043
def replay(case="ROW_SQ", sc="S2_FUNDED_nb15"):
    rr = [r for r in ALL if r[0] == sc and r[1] == case and r[2] <= 2043]; B = X.Books(); rows = []; idn = 0
    B.open("NFC", "A", "claim_export", N[(case, 2039)]["op"]); B.open("ROW", "L", "claim_export", N[(case, 2039)]["op"]); B.open("NB", "A", "deposit_JPY", 1000.0)
    for r in rr:
        y = r[2]; pe = r[ix["paid_to_export_claims"]]; q = r[ix["executed_nonbank_cash"]]
        B.open("ROW", "A", "deposit_JPY", pe + r[ix["redemption_paid"]]); idn += 1
        R.settle_claim(B, f"s{y}", "ROW", "NFC", "claim_export", pe) if pe > 0 else None
        if r[ix["redemption_paid"]] > 0: R.redeem_bond(B, f"r{y}", "ROW", "NB", r[ix["redemption_paid"]])
        B.open("NFC", "A", "claim_export", r[ix["export_new_unpaid"]]); B.open("ROW", "L", "claim_export", r[ix["export_new_unpaid"]])
        if q > 0: R.issue_bond(B, f"i{y}", "ROW", "NB", q); R.settle_claim(B, f"p{y}", "ROW", "NFC", "claim_export", q)
        rows.append([y, B.bal("NFC", "A", "claim_export"), r[ix["export_claims_close"]], B.bal("NB", "A", "bond_JPY"), r[ix["bond_held_nonbank"]], B.bal("ROW", "L", "bond_JPY"), B.bal("ROW", "A", "deposit_JPY"), B.networth("ROW"), B.networth("NB") - 1000.0])
    return rows
W("Ledger_Replay.csv", ["year", "ledger_nfc_claims", "loop_export_claims_close", "ledger_nb_bonds", "loop_nonbank_bonds", "ledger_row_bond_liability", "ledger_row_deposit", "row_networth_principal_side", "nb_networth_change_principal_side"], replay())
# 8 branch static
sm = {r["case"]: r for r in Rd("p2", "Results/Summary_2041.csv")}; r41 = [r for r in ALL if r[0] == "S2_FUNDED_nb15" and r[1] == "ROW_BOTH" and r[2] == 2041][0]; rows8 = []
for c in ("TIME_BOTH", "TIME_BOTH08", "TIME_BOTH09"):
    x = sm[c]; due = float(x["contract_due"]); paid = float(x["realised_principal_paid"])
    rows8.append([c, due, paid, due - paid, r41[ix["executed_total"]], r41[ix["nfc_cash_delta_vs_native"]], "year-end issuance proceeds arrive after the year's repayment stage: affect NEXT-year opening cash only", "STATIC_DIAGNOSTIC_NOT_RESOLUTION"])
W("Branch_2041_Static.csv", ["branch", "contract_due", "realised_principal_paid", "shortfall", "diag_issuance_ROW_BOTH_2041_S2_nb15", "diag_nfc_cash_delta_2041", "timing_note", "status"], rows8)
# 9 candidates / unid / sources / correction
W("Candidate_Evaluation.csv", ["candidate", "evidence", "ledger_effect", "limited_ON_pre_judgement"], [
    ["K1 in-kind exchange of export claim for ROW bond", "mechanics only; ROW offer terms UNID", "no cash to NFC (delta from coupons/redemption only); claims reclassified; ROW coupon burden shifts pool", "diagnostic only; STOP until ROW offer and NFC acceptance are identified"],
    ["K2 ROW bond/loan sold to domestic non-bank holders for existing deposits", "holder sectors observed only for the currency table; buyer funds UNID", "buyer deposit decline, NFC cash up by proceeds, ROW debt service from the same pool", "limited ON only with buyer funds and required yield observed or Owner-approved"],
    ["K3 domestic bank buys ROW bond by credit-created deposit", "capacity from fixed Work liquidity in 2039-43 only", "bank balance sheet gross-up, liquidity use 0.1816 per unit, no loosening", "limited ON inside existing capacity; window only"],
    ["K4 foreign bank loan creating ROW deposit", "no evidence in fixed inputs", "would add ROW funds from an unidentified counterparty", "STOP (unlimited foreign bank funding forbidden)"],
    ["K5 FX denominated issuance with currency swap", "currency tag absent", "needs both currency legs (rowfund.fx_swap); valuation separate", "STOP until currency tags identified"],
    ["K6 government/official sector as buyer", "reserve assets observed by definition", "no automatic underwriting, no reserve addition", "STOP"]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
    ["ROW borrower split (foreign bank/firm/government)", "model ROW is one agent; BOJ ROW cells aggregate", "observed sector split"], ["ROW issuance limit, offer rate, maturity", "no contract data", "observed/Owner-approved"],
    ["domestic buyer funds, exposure caps, required yield by sector", "no holder-level data; households/insurance-pension not separable", "holder x instrument data"], ["holder shares for all external assets", "currency table covers 36.7% of published assets", "full holder x instrument matrix"],
    ["coupon/maturity of existing 2025 ROW liabilities", "stocks only", "instrument-level contract data"], ["bank liquidity capacity outside 2039-43 and release on redemption", "fixed Work shadow only", "Work run extension"],
    ["currency tag of model export invoices", "none", "Owner-approved model split"], ["priority of coupon vs export-claim recovery", "contract-first used as explicit diagnostic rule", "Owner-approved contract rule"]])
W("Sources.csv", ["source", "table_cell_period_unit_scope"], [["Opening_IIP.csv", "MOF IIP 2025 end, trn JPY, national (via Work 74329442)"], ["Currency_Sector_Maturity.csv", "MOF IIP currency x sector (C13..K16), trn JPY, partial scope"], ["BOP_Primary_FY.csv", "MOF BOP primary income FY2025/FY2024"],
    ["Native_ROW_NFC.csv", "Work 4401e173, 4 policies x 2026-2055"], ["Trade_Finance_Window.csv", "Claude 2f8a2f81 liquidity capacity 2039-43"], ["Summary_2041.csv", "Claude b9510a66"], ["extra primary fetch", "NONE (shell cannot reach gov hosts; fixed tables used)"]])
cn = Rd("ef", "Results/Correction_Notice.csv")
W("Correction_Notice.csv", ["item", "previous_statement", "corrected_value", "where_to_check"], [[r["item"], r["previous_statement"], r["corrected_value"], r["where_to_check"]] for r in cn])
