"""Limited diagnostic from fixed Work outputs only.  Static arithmetic and ledger reconciliation; not causal."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from math import fsum
I, OUT = sys.argv[1], sys.argv[2]
SER = ["SQ_INV", "F_INV", "N3_INV", "N3_BOTH_INV"]; SC = ["CENTRAL", "LOCAL", "SOCIAL_SECURITY"]
WK = "Results/"
S = C.rows(I, "wk", WK + "Fiscal_Scopes.csv"); G = C.rows(I, "wk", WK + "Fiscal_Cash_GOV.csv"); SA = C.rows(I, "wk", WK + "Surplus_Attribution.csv")
f = lambda r, k: C.num(r.get(k, ""))
sd = {(r["series"], int(r["year"]), r["scope"]): r for r in S}; gd = {(r["series"], int(r["year"])): r for r in G if r["year"] and r["gov_deposit_close"] != ""}
YRS = sorted({y for (_, y, _) in sd})
def w(name, hdr, rows_):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        c = csv.writer(fh, lineterminator="\n"); c.writerow(hdr); c.writerows(rows_)
def nz(x): return 0.0 if x != x else x
# 1. annual identity checks per series/scope/year
rows1 = []
for s in SER:
    for y in YRS:
        for sc in SC:
            r = sd.get((s, y, sc))
            if r is None: continue
            bal, pb, ni = f(r, "balance"), f(r, "pb"), f(r, "net_interest")
            nf, un, sp, uc = f(r, "net_financing"), f(r, "unallocated_cash"), f(r, "surplus_unallocated"), f(r, "uncovered_need")
            dd = f(r, "debt_close") - f(r, "debt_open")
            a_open, a_close = f(r, "assets_open"), f(r, "assets_close")
            e_bal = bal - (pb - ni); e_un = un - (bal + nf); e_split = (sp - uc) - un
            e_asset = a_close - a_open - (nz(f(r, "asset_acquisition")) - nz(f(r, "asset_drawdown")))
            e_memo = f(r, "surplus_memo_close") - f(r, "surplus_memo_open") - sp
            rows1.append([s, y, sc, bal, pb, ni, nf, un, sp, uc, dd, f(r, "identity"), e_bal, e_un, e_split, e_asset, e_memo, r["asset_form"]])
w("Scope_Annual_Identity.csv", ["series", "year", "scope", "balance", "pb", "net_interest", "net_financing", "unallocated_cash", "surplus_unallocated", "uncovered_need", "debt_change", "work_identity", "res_balance_eq_pb_minus_netint", "res_unalloc_eq_balance_plus_netfin", "res_surplus_minus_uncovered_eq_unalloc", "res_assets", "res_memo_roll", "asset_form"], rows1)
mx = lambda i: max(abs(r[i]) for r in rows1)
# 2. cumulative per series / scope
rows2 = []
for s in SER:
    for sc in SC:
        rs = [sd[(s, y, sc)] for y in YRS if (s, y, sc) in sd]
        rows2.append([s, sc, len(rs)] + [fsum(f(r, k) for r in rs) for k in ("pb", "balance", "net_interest", "net_financing", "surplus_unallocated", "uncovered_need", "asset_acquisition", "asset_drawdown")] + [f(rs[-1], "surplus_memo_close"), f(rs[-1], "assets_close"), f(rs[-1], "debt_close")])
w("Scope_Cumulative_By_Series.csv", ["series", "scope", "years", "cum_pb", "cum_balance", "cum_net_interest", "cum_net_financing", "cum_surplus_unallocated", "cum_uncovered_need", "cum_asset_acquisition", "cum_asset_drawdown", "memo_close_final", "assets_close_final", "debt_close_final"], rows2)
# 3. pair differences and reproduction of the fixed figures
def diff(a, b, sc, k): return fsum(f(sd[(a, y, sc)], k) - f(sd[(b, y, sc)], k) for y in YRS)
def ddep(s): return fsum(f(gd[(s, y)], "gov_deposit_close") - f(gd[(s, y)], "gov_deposit_open") for y in YRS)
def gsum(s, k): return fsum(f(gd[(s, y)], k) for y in YRS)
rows3 = []; REPRO = []
for a, b, lab in (("N3_BOTH_INV", "N3_INV", "INV"), ("F_INV", "SQ_INV", "F_minus_SQ_INV"), ("N3_INV", "SQ_INV", "N3_minus_SQ_INV"), ("N3_BOTH_INV", "SQ_INV", "BOTH_minus_SQ_INV")):
    loc = diff(a, b, "LOCAL", "surplus_unallocated"); cen = diff(a, b, "CENTRAL", "surplus_unallocated"); ss = diff(a, b, "SOCIAL_SECURITY", "surplus_unallocated")
    dg = ddep(a) - ddep(b); gap = loc + cen - dg
    rows3.append([lab, a, b, cen, loc, ss, dg, gap, gap + ss])
w("Pair_Differences.csv", ["label", "series_a", "series_b", "central_memo", "local_memo", "ss_memo", "gov_deposit_change", "gap_central_local_scope", "gap_all_scope"], rows3)
fx = [r for r in SA if r["series"] == "FIXED_BOTH_MINUS_PERSONAL" and r["year"] == "2055"][0]
iv = rows3[0]
chk = [("local_memo_fixed_496.639", f(fx, "cumulative_local_memo_flow_delta"), 496.639), ("gov_deposit_change_fixed_265.877", f(fx, "cumulative_gov_deposit_change_delta"), 265.877),
       ("gap_fixed_230.763", f(fx, "cumulative_gov_scope_unmatched_flow_delta"), 230.763), ("ss_fixed_0.358", f(fx, "cumulative_ss_memo_flow_delta"), 0.358), ("allscope_gap_fixed_231.121", f(fx, "cumulative_all_scopes_minus_gov_different_boundary"), 231.121),
       ("local_memo_new_492.443", iv[4], 492.443), ("gov_deposit_new_224.473", iv[6], 224.473), ("gap_new_267.969", iv[7], 267.969), ("ss_new_0.350", iv[5], 0.350), ("allscope_gap_new_268.319", iv[8], 268.319)]
w("Reproduction_Of_Fixed_Figures.csv", ["name", "recomputed", "request_or_work_value", "abs_diff", "within_5e-4"], [[n, v, t, abs(v - t), "PASS" if abs(v - t) < 5e-4 else "FAIL"] for n, v, t in chk])
# 4. accrual vs cash decomposition of the N3_BOTH_INV - N3_INV gap (static arithmetic)
a, b = "N3_BOTH_INV", "N3_INV"
cin = gsum(a, "gov_cash_current_in") - gsum(b, "gov_cash_current_in"); cout = gsum(a, "gov_cash_current_out") - gsum(b, "gov_cash_current_out")
fin = gsum(a, "gov_cash_financing_net") - gsum(b, "gov_cash_financing_net"); old = gsum(a, "gov_old_cash_net") - gsum(b, "gov_old_cash_net")
bc, bl = diff(a, b, "CENTRAL", "balance"), diff(a, b, "LOCAL", "balance"); nic = diff(a, b, "CENTRAL", "net_issuance") - diff(a, b, "CENTRAL", "net_redemption")
suc = diff(a, b, "CENTRAL", "uncovered_need"); usc = diff(a, b, "CENTRAL", "unallocated_cash")
dd = ddep(a) - ddep(b)
d_rows = [["A", "GOV cash current in minus out (difference)", cin - cout], ["B", "GOV cash financing net (difference)", fin], ["C", "GOV old-debt cash net (difference)", old], ["D", "GOV deposit change = A+B+C", cin - cout + fin + old], ["D_check", "GOV deposit change from stock", dd],
          ["E", "central balance (accrual, difference)", bc], ["F", "local balance (accrual, difference) = local memo", bl], ["G", "accrual minus cash on central+local current flows = E+F-A", bc + bl - (cin - cout)],
          ["H", "central net issuance (scope ledger, difference)", nic], ["I", "GOV financing minus central net issuance = B-H (period/scope boundary)", fin - nic], ["J", "central uncovered-need reduction in scope ledger = E+H (central unallocated, difference)", usc],
          ["K", "gap = local memo - GOV deposit change", bl - dd], ["K_check", "G - J - (I) - C", (bc + bl - (cin - cout)) - usc - (fin - nic) - old], ["SS", "social-security memo (not in GOV account boundary)", diff(a, b, "SOCIAL_SECURITY", "surplus_unallocated")],
          ["SS_cash", "SS cash receipts minus disbursements (difference, SS rows only)", diff(a, b, "SOCIAL_SECURITY", "cash_receipts") - diff(a, b, "SOCIAL_SECURITY", "cash_disbursements")]]
w("Gap_Decomposition_N3_BOTH_minus_N3.csv", ["id", "item", "value_trn_jpy_cum_2027_2055"], d_rows)
# 5. observed stocks (SNA 2024 CY-end; BOJ flow of funds) vs model
ss3 = C.rows(I, "sna", "Data/Extracted/2024ss3_jp.csv"); sj = C.rows(I, "sna", "Data/Extracted/sjlong.csv")
def cell(cl): 
    m = [r for r in ss3 if r["cell"] == cl]; return m[0] if m else None
obs = []
for sc, cl in (("CENTRAL", "DR16"), ("LOCAL", "DS16"), ("SOCIAL_SECURITY", "DT16"), ("TOTAL", "DU16")):
    r = cell(cl); obs.append([sc, "cash_and_deposits", cl, r["sheet"], r["period"], r["unit"], r["value"], C.num(r["value"]) / 1000.0, r["column_header"], r["item"]])
w("Observed_Deposits_SNA_ss3.csv", ["scope", "item", "cell", "sheet", "period", "unit", "value_raw", "value_trn_jpy", "column_header", "row_item"], obs)
tot = sum(C.num(cell(c)["value"]) for c in ("DR16", "DS16", "DT16")); tt = C.num(cell("DU16")["value"])
bj = [r for r in sj if "一般政府" in r["sector"] and r["item"].endswith("現金・預金") and r["value"] not in ("",)]
w("Observed_Deposits_BOJ_sjlong.csv", ["cell", "sheet", "period", "period_basis", "account_kind", "unit", "sector", "item", "value_raw", "value_trn_jpy"], [[r["cell"], r["sheet"], r["period"], r["period_basis"], r["account_kind"], r["unit"], r["sector"], r["item"], r["value"], C.num(r["value"]) / 10000.0] for r in bj])
cm = []
y0 = YRS[0]
cm += [["model_GOV_account_deposit_open_" + str(y0), gd[("N3_INV", y0)]["gov_deposit_open"], "Work Fiscal_Cash_GOV (N3_INV)"], ["model_GOV_account_deposit_close_2055", gd[("N3_INV", 2055)]["gov_deposit_close"], "Work Fiscal_Cash_GOV"],
       ["model_SS_observed_cash_deposit_open_" + str(y0), sd[("N3_INV", y0, "SOCIAL_SECURITY")]["observed_cash_deposit_open"], "Work Fiscal_Scopes (SS rows only)"],
       ["model_local_surplus_memo_close_2055_N3_INV", sd[("N3_INV", 2055, "LOCAL")]["surplus_memo_close"], "Work memo (not an asset)"], ["model_local_assets_open", sd[("N3_INV", y0, "LOCAL")]["assets_open"], "Work financial assets (SNA financial assets 116.7985)"],
       ["SNA_local_cash_deposit_2024CY", C.num(cell("DS16")["value"]) / 1000, "SNA ss3 DS16"], ["SNA_total_gov_cash_deposit_2024CY", tt / 1000, "SNA ss3 DU16"], ["SNA_sum_of_scopes_minus_total", (tot - tt) / 1000, "conservation of the observed split"],
       ["ratio_cum_local_memo_to_SNA_local_deposit", iv[4] / (C.num(cell("DS16")["value"]) / 1000), "N3_BOTH_INV-N3_INV local memo vs observed local deposit"], ["ratio_model_GOV_deposit_open_to_SNA_total", C.num(gd[("N3_INV", y0)]["gov_deposit_open"]) / (tt / 1000), "boundary not the same"]]
w("Observed_vs_Model.csv", ["item", "value", "note"], cm)
# 6. identified / unidentified
uni = [["scope_split_of_model_GOV_account_deposit", "None", "observed shares exist at 2024CY (SNA) but the model GOV account (2.63) is 2.4% of observed 109.6; no total-conserving reclassification supported"],
       ["counterparty_of_scope_deposit_by_scope", "None", "SNA/BOJ general-government rows give the asset; the financial-sector liability by holder scope is not in the acquired tables"],
       ["asset_form_of_local_surplus_memo", "None", "Work asset_form UNIDENTIFIED_MEMO_ONLY for all scopes; unchanged"], ["central_cash_account_by_year", "None", "Work has cash columns for SS rows only"],
       ["deposit_stock_after_2024CY_by_scope", "None", "BOJ flow of funds gives general-government aggregate only (see Observed_Deposits_BOJ_sjlong.csv); no scope split after 2024CY"]]
w("Unidentified.csv", ["item", "status", "reason"], uni)
res = dict(max_res_balance=mx(12), max_res_unalloc=mx(13), max_res_split=mx(14), max_res_assets=mx(15), max_res_memo=mx(16), max_work_identity=mx(11), n_scope_rows=len(rows1), tot_check=(tot - tt) / 1000)
for k, v in res.items(): print(k, v)
for n, v, t in chk: print(n, round(v, 6), round(abs(v - t), 6))
for r in d_rows: print(r)
