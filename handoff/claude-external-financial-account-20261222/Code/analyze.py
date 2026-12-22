"""usage: analyze.py <inputs_dir> <out_dir>. Deterministic. Reads fixed inputs only; all scenario inputs flagged ARTIFICIAL."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, extacct as X
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rws):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rws)
U = "UNID"
R = lambda tag, rel: C.rows(inp, tag, rel)
# ---- observed matrix
iip = R("oi", "Data/Opening_IIP.csv")
HOLDER_NOTE = {"reserves": "official sector (MOF/BOJ) by IIP definition; amount not a bank/firm holding", "trade_advances": "holder sector unidentified (model: NFC export receivable candidate)"}
rows1 = []
for r in iip:
    k = r["instrument"]
    rows1.append([r["side"], k, r["2025_end_trn"], r["2026_Q1_preliminary_trn"], U, U, U, HOLDER_NOTE.get(k, "domestic holder sector unidentified at instrument level"),
                  "counter-entry is the opposite-side IIP item of the same instrument" if k != "published_total" else "total", "MOF IIP 2025 end / 2026Q1 prelim, trn JPY, national, via Work Opening_IIP.csv"])
W("Observed_Stock_Matrix.csv", ["side", "instrument", "stock_2025_end", "stock_2026Q1_prelim", "transactions_2025", "valuation_2025", "other_changes_2025", "domestic_holder", "counter_liability_or_asset", "source_table_scope_unit"], rows1)
# ---- stock flow 2025
chg = {r["side"]: r for r in R("oi", "Results/Observed_IIP_2025_Changes.csv")}
rows2 = []
for s in ("assets", "liabilities", "net"):
    r = chg[s]
    o24 = float(r["observed_2024"]); c25 = float(r["observed_2025"]); tr = float(r["observed_transactions"]); fx = float(r["observed_fx"]); ot = float(r["observed_other"])
    roll = X.stock_flow_roll(o24, tr, fx, ot)
    rows2.append([s, o24, tr, fx, ot, c25, roll, roll - c25, "transactions/FX/other split is aggregate only; instrument-level split not in fixed inputs"])
fa = X.financial_account_net(float(chg["assets"]["observed_transactions"]), float(chg["liabilities"]["observed_transactions"]))
rows2.append(["financial_account_net(asset_txn - liability_txn)", "", fa, "", "", float(chg["net"]["observed_transactions"]), "", fa - float(chg["net"]["observed_transactions"]), "equals published net transactions 29.684; positive = net lending (resident view)"])
rows2.append(["bop_discrepancy(CA,KA,FA)", "", X.bop_discrepancy(None, None, fa), "", "", "", "", "", "current/capital account not in fixed inputs of this delivery: UNID, never used to fill funds"])
W("Observed_Stock_Flow_2025.csv", ["item", "open_2024", "transactions", "valuation_fx", "other_changes", "published_close_2025", "rolled_close", "residual_rolled_minus_published", "note"], rows2)
# ---- holder x currency
cs = R("oi", "Data/Currency_Sector_Maturity.csv"); tot = {}; cur = {}
for r in cs:
    if r["maturity"] != "all": continue
    v = float(r["value_trn"]); tot[(r["side"], r["sector"])] = tot.get((r["side"], r["sector"]), 0.0) + v; cur[(r["side"], r["currency"])] = cur.get((r["side"], r["currency"]), 0.0) + v
rows3 = []
for side in ("assets", "liabilities"):
    st = sum(v for (s, k), v in tot.items() if s == side); sh = X.sector_share({k: v for (s, k), v in tot.items() if s == side})
    for (s, k), v in sorted(tot.items()):
        if s == side: rows3.append([side, "sector_total_all_currencies", k, v, sh[k], "SCOPE: currency-specified part of IIP only (not all instruments); stock share, never a funding quota"])
    for (s, k), v in sorted(cur.items()):
        if s == side: rows3.append([side, "currency_total_all_sectors", k, v, v / st, "SCOPE: same; JPY/USD/EUR/other; derivative/equity coverage unidentified"])
W("Holder_Currency_Matrix.csv", ["side", "view", "key", "value_trn", "share", "scope_note"], rows3)
SH = X.sector_share({k: v for (s, k), v in tot.items() if s == "assets"}); USD_SH = cur[("assets", "USD")] / sum(v for (s, k), v in cur.items() if s == "assets")
# ---- BOP primary
bp = R("bp", "Data/BOP_Primary_FY.csv"); rows4 = []
for r in bp:
    rows4.append([r["item"], r["fy2025_credit"], r["fy2025_debit"], float(r["fy2025_credit"]) - float(r["fy2025_debit"]), r["fy2024_credit"], r["fy2024_debit"], "OBSERVED_REFERENCE_ONLY; credit=receipt from abroad (+CA), debit=payment abroad (-CA); FY basis, not CY; not a future coefficient"])
W("Primary_Income_BOP.csv", ["item", "fy2025_credit", "fy2025_debit", "fy2025_net", "fy2024_credit", "fy2024_debit", "status"], rows4)
# ---- model trace
nat = R("w5", "Results/Native_ROW_NFC.csv"); rows5 = []; N = {}
for r in nat:
    g = lambda k: C.num(r[k]) or 0.0
    op, new, cl = g("row_export_unpaid_open"), g("row_export_new_unpaid"), g("row_export_unpaid_close")
    rec = g("row_old_export_cash_received_by_nfc") + g("row_old_export_cash_received_by_fin") + g("row_old_export_cash_received_by_other")
    roll = X.stock_flow_roll(op, new, -rec - g("row_current_export_cash") * 0.0, 0.0)
    N[(r["case"], int(r["year"]))] = dict(op=op, new=new, cl=cl, rec=rec, nfc=g("row_old_export_cash_received_by_nfc"))
    rows5.append([r["case"], r["year"], op, new, rec, cl, roll - cl, g("row_current_export_cash"), g("row_bop_auto_funding"), g("row_current_cash_net"), g("row_closing_model_deposit"),
                  "resident_net_claim_on_ROW_close=" + repr(cl), "currency:UNID (model invoices carry no currency tag)"])
W("Model_ROW_NFC_Trace.csv", ["case", "year", "export_unpaid_open", "export_new_unpaid", "old_recovery_total", "export_unpaid_close", "roll_residual", "current_export_cash", "bop_auto_funding", "row_current_cash_net", "row_closing_deposit", "financial_account_reading", "currency"], rows5)
# ---- holder transfer diagnostic
POL = {"ROW_SQ": "SQ", "ROW_F": "F", "ROW_N3": "N3_COMMON_PERSONAL_TAX", "ROW_BOTH": "N3_REPLACE_100"}
tf = {(r["policy"], int(r["year"])): r for r in R("pc", "Results/Trade_Finance_Window.csv")}
B = float(chg["net"]["observed_transactions"]); START = 2039; LIQ_COST = 0.18159428651214327
rows6 = []; STAT = {}
for case in sorted(POL):
    nfc = 0.0; byb = 0.0; bnk = 0.0; cum = 0.0
    for y in range(2026, 2056):
        n = N[(case, y)]; opn = nfc + byb + bnk
        rec = n["rec"]; stock_open_native = n["op"]
        resid_open = opn - stock_open_native
        tot_ = nfc + byb + bnk
        rb = rec * byb / tot_ if tot_ > 0 else 0.0; rk = rec * bnk / tot_ if tot_ > 0 else 0.0; rn = rec - rb - rk
        nfc = nfc - rn + 0.0; byb -= rb; bnk -= rk; nfc += n["new"]
        pn = pk = 0.0; used = None; cap = None
        if y >= START:
            bank_part = B * SH["deposit_takers_ex_cb"]; non_part = B - bank_part
            if (POL[case], y) in tf:
                cap = float(tf[(POL[case], y)]["bank_capacity_units"]); cap = max(0.0, cap)
                pk = min(bank_part, cap, nfc); 
            pn = min(non_part, max(0.0, nfc - pk))
            used = LIQ_COST * pk if cap is not None else None
            nfc -= pk + pn; byb += pn; bnk += pk
        nfc_cash_delta = pn + pk - rb - rk; cum += nfc_cash_delta
        cl_native = n["cl"]; cons = nfc + byb + bnk - cl_native
        STAT[(case, y)] = dict(nfc=nfc, byb=byb, bnk=bnk, pn=pn, pk=pk, delta=nfc_cash_delta, cum=cum, rb=rb, rk=rk, cons=cons)
        rows6.append([case, y, resid_open, rn, rb, rk, n["new"], pn, pk, "UNID(capacity outside window)" if (y >= START and cap is None) else (used if used is not None else ""), nfc, byb, bnk, cons, nfc_cash_delta, cum, 0.0, 0.0, 0.0,
                      "ARTIFICIAL_PURCHASE_CAP_29.684_OBSERVED_SCALE_FIXED_INPUT_NOT_ENDOGENOUS" if y >= START else "NATIVE_NO_PURCHASE"])
W("Holder_Transfer_Diagnostic.csv", ["case", "year", "opening_stock_residual_vs_native", "recovery_to_nfc", "recovery_to_nonbank_buyer", "recovery_to_bank_buyer", "new_unpaid_to_nfc", "purchase_nonbank_existing_funds", "purchase_bank_credit_created_deposit",
                                      "bank_liquidity_used", "nfc_held_close", "nonbank_held_close", "bank_held_close", "conservation_residual_vs_native_close", "nfc_cash_delta_vs_native", "nfc_cash_delta_cum", "bop_effect", "net_external_assets_effect", "row_cash_effect", "status"], rows6)
# ---- FX valuation diag
rows7 = []
for case in sorted(POL):
    s = STAT[(case, 2041)]
    for d in (-0.10, 0.10):
        for holder in ("nfc", "nonbank", "bank"):
            h = {"nfc": s["nfc"], "nonbank": s["byb"], "bank": s["bnk"]}[holder]
            rows7.append([case, 2041, holder, h, USD_SH, d, h * USD_SH * d, "ARTIFICIAL_FX_SHOCK_AND_ARTIFICIAL_USD_SHARE(observed currency table assets); valuation only, never cash, never funding"])
W("FX_Valuation_Diagnostic.csv", ["case", "year", "holder", "claim_close", "usd_share_artificial", "fx_change_artificial", "valuation_effect", "status"], rows7)
# ---- 2041 branch relation
sm = {r["case"]: r for r in R("p2", "Results/Summary_2041.csv")}; rows8 = []; s41 = STAT[("ROW_BOTH", 2041)]
for c in ("TIME_BOTH", "TIME_BOTH08", "TIME_BOTH09"):
    r = sm[c]; due = float(r["contract_due"]); paid = float(r["realised_principal_paid"]); short = due - paid
    rows8.append([c, due, paid, short, float(r["realised_closing_overdue"]), s41["pn"] + s41["pk"], s41["delta"], (s41["delta"] >= short) if short > 1e-9 else "NO_SHORTFALL",
                  "DIAGNOSTIC_ONLY: purchase timing vs repayment stage unidentified; ROW_BOTH 2041 diagnostic delta is a fixed-input upper bound, not a resolution"])
W("Branch_2041_Relation.csv", ["branch", "contract_due", "realised_principal_paid", "shortfall", "closing_overdue", "diag_purchase_total_ROW_BOTH_2041", "diag_nfc_cash_delta_ROW_BOTH_2041", "delta_covers_shortfall", "status"], rows8)
# ---- sign conventions
W("Account_Sign_Conventions.csv", ["account", "positive_means", "resident_view", "model_counterpart", "note"], [
    ["current account", "net receipt from abroad (credit - debit)", "surplus = net lending to ROW", "export/import invoices + primary income (accrual)", "model has no separate CA/KA split; KA unidentified"],
    ["capital account", "net receipt", "unidentified", "none", "gov transfer mixed label in prior BOP table; not separable"],
    ["financial account", "net acquisition of foreign assets minus net incurrence of liabilities (net lending)", "asset txn - liability txn", "NONE in native model (export receivable accumulates instead)", "residual not used to fill funds; BOP auto funding = 0"],
    ["valuation/other", "change in stock not a transaction", "FX, price, other volume", "none", "never cash; recorded separately"]])
# ---- candidates
cand = [["C1 non-bank domestic holders buy export claims with existing deposits", "OBSERVED holders exist (other financial/others); buyer funds UNID", "buyer deposit decline; no bank liquidity change; BOP/NEA unchanged", "STOP: buyer funds, price, discount, contract unidentified; limited ON only with Owner-approved buyer fund source and pre-fixed price (par)"],
        ["C2 domestic bank buys/finances claims by credit-created deposit", "bank holder share OBSERVED in currency table scope; capacity from fixed Work liquidity", "bank claim+deposit gross-up; liquidity use 0.18159/unit; capacity ~0 in 2040-41 except N3置換", "limited ON admissible only inside existing liquidity capacity; no loosening of underwriting frame"],
        ["C3 foreign bank / ROW funding of the purchase", "NO evidence in fixed inputs", "would need ROW funds; ROW pays only from own pool (zero residual)", "STOP: unlimited foreign bank funding forbidden"],
        ["C4 official sector (MOF/BOJ reserve assets)", "reserve assets 213.672 observed (definition)", "no automatic underwriting; reserve addition forbidden", "STOP"],
        ["C5 ROW pays via own liabilities (securities/loans sold to residents)", "observed IIP liabilities exist; model ROW has none beyond deposit", "converts receivable into other resident claim; BOP financial account entries; accumulation scale remains", "STOP until ROW liability issuance contract is identified"],
        ["C6 FX denominated claims", "currency tag absent in model invoices", "valuation only (non-cash)", "STOP: currency tag UNID"]]
W("Candidate_Evaluation.csv", ["candidate", "evidence", "ledger_effect", "limited_ON_pre_judgement"], cand)
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
    ["instrument-level transactions/valuation/other in IIP", "fixed inputs hold only aggregate roll", "MOF IIP/BOP instrument tables (cell-recorded)"],
    ["domestic holder by instrument", "currency x sector table only; scope partial", "BOJ/MOF holder x instrument data"],
    ["buyer deposit availability and price of export claims", "none", "contract/observation"],
    ["foreign bank / ROW funding lines", "none", "observed contract series"],
    ["currency tag of model export invoices", "none", "Owner-approved model split"],
    ["current/capital account totals in this delivery", "not in USED inputs", "BOP CA/KA (cell-recorded)"],
    ["bank liquidity capacity outside 2039-43", "fixed Work shadow only in window", "Work run extension"],
    ["liquidity release on bank-held claim recovery", "mechanism not specified", "Work rule"]])
srcs = [["Opening_IIP.csv", "MOF IIP, 2025 end & 2026Q1 prelim, trn JPY, national, via fixed Work 74329442"], ["Observed_IIP_2025_Changes.csv", "MOF IIP 2024->2025 roll (transactions/FX/other), trn JPY"], ["Currency_Sector_Maturity.csv", "MOF IIP currency x sector x maturity (cells C13..K16), trn JPY, scope partial"],
        ["BOJ_Residency_Cells.csv", "BOJ flow of funds sheets 37/41 cells, 100 million JPY, 2025CY"], ["BOP_Primary_FY.csv", "MOF BOP primary income FY2025/FY2024"], ["Native_ROW_NFC.csv", "Work 4401e173 native ROW/NFC, 4 policies x 2026-2055"],
        ["Trade_Finance_Window.csv", "Claude 2f8a2f81 capacity from Work opening free liquidity, 2039-43 (artificial advance rate flagged)"], ["Summary_2041.csv", "Claude b9510a66 three-branch 2041 summary"], ["extra primary fetch", "NONE performed (shell cannot reach gov hosts; fixed-input tables sufficient for scale/holders)"]]
W("Sources.csv", ["source", "table_cell_period_unit_scope"], srcs)
cn = R("pc", "Results/Correction_Notice.csv")
W("Correction_Notice.csv", ["item", "previous_statement", "corrected_value", "where_to_check"], [[r["item"], r["previous_statement"], r["corrected_value"], r["where_to_check"]] for r in cn] + [["maintained in this delivery", "", "ROW export cash is 1.93e-14 (numerically zero), not 1.93; recomputed here: max current export cash over 120 rows is reported in Checks C09", "Model_ROW_NFC_Trace.csv current_export_cash"]])
