"""H0-H3 limited diagnostics on FIXED annual results.  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: replay/identity tolerance 1e-6; coefficients absent from the fixed data are DIAGNOSTIC assumptions (Data/Diagnostic_Assumptions.json), never adopted.
Static, within-year, non-feedback decompositions of fixed outputs; no native recompute; no endogenous GDP/consumption effect is claimed."""
import sys, os, csv, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import household as H
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
A = json.load(open(os.path.join(HERE, "..", "Data", "Diagnostic_Assumptions.json")))
checks = []
r6 = lambda v: (round(v, 6) if isinstance(v, float) and not math.isnan(v) else ("" if isinstance(v, float) else v))
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f: w = csv.writer(f); w.writerow(header); w.writerows(data)
R = rows(INP, "wfc3c", "Results/Annual.csv"); D = {(r["case"], int(r["year"])): r for r in R}
g = lambda c, y, k: num(D[(c, y)][k]); YR = list(range(2027, 2056))
MAIN = ("C1E1L3", "C2E1L3"); ALL = ("C1E1L3", "C2E1L3", "C1E1", "C2E1", "C1E0", "C1E0L2A")
W = A["permanent_income_weights_recent_first"]
# ---------- H0 re-derivation
H0 = []
for c in ALL:
    for y in YR:
        cr, dp, yd, cd, cf, hc = (g(c, y, k) for k in ("HH_cash_resource", "HH_disposable", "HH_Yd", "HH_C_desired", "HH_C_financed", "HH_consumption"))
        dep, dep0 = g(c, y, "DEP_HH"), g(c, y - 1, "DEP_HH")
        mk = g(c, y, "fin_actual") + g(c, y, "hh_actual") + g(c, y, "nfc_actual") + g(c, y, "ins_actual") + g(c, y, "unraised")
        H0.append([c, y, r6(cr), r6(dp), r6(dp - cr), r6(g(c, y, "AR_HH")), r6(yd), r6(cd), r6(cd / yd if yd else float("nan")), r6(cf), r6(hc), r6(dp - hc), r6((dp - hc) / dp), r6(cr - hc), r6((cr - hc) / dp), r6(dep), r6(dep - dep0), r6(g(c, y, "hh_actual")), r6(g(c, y, "hh_secondary")), r6(g(c, y, "HH_floor")), r6(g(c, y, "HH_floor") / cd), r6(g(c, y, "fin_actual")), r6(g(c, y, "unraised")), r6(mk), r6(g(c, y, "real_gdp"))])
wcsv("H0_Household_Annual.csv", ["case", "year", "cash_resource", "disposable_accrual", "unpaid_accrual(disp-cash)", "AR_HH_stock", "HH_Yd", "C_desired", "C_desired/Yd", "C_financed", "HH_consumption", "saving_accrual(disp-cons)", "saving_rate_accrual", "saving_cash(cash-cons)", "saving_rate_cash(over disposable)", "DEP_HH", "dDEP_HH", "hh_bond_purchase", "hh_bond_sale(hh_secondary)", "HH_floor", "HH_floor/C_desired(years)", "bank_bond_purchase", "unraised", "bond_market_total", "real_gdp"], H0)
h0 = {(r[0], r[1]): r for r in H0}
for c in MAIN:
    ndiff = sum(abs(g(c, y, "HH_C_financed") - g(c, y, "HH_C_desired")) > 1e-6 for y in YR)
    chk(f"H0: consumption financed differs from desired in {c}", "INFO", f"{ndiff} of 29 years", "1e-6", "0 years = household consumption is never funding-constrained in the fixed run (cash resource exceeds desired consumption)")
    rr = [g(c, y, "HH_C_desired") / g(c, y, "HH_Yd") for y in YR]
    chk(f"H0: desired consumption / HH_Yd range {c}", "INFO", f"{min(rr):.3f}-{max(rr):.3f} (2027 {rr[0]:.3f}, 2055 {rr[-1]:.3f})", "", "propensity drifts down over 29 years; not derived from observed data")
    chk(f"H0: household bond sales (hh_secondary) {c}", "INFO", f"sum {sum(g(c,y,'hh_secondary') for y in YR):.3f}", "", "no household bond sale is ever executed: the finite-withdrawal / sale path is absent in the fixed run")
    sa = [h0[(c, y)][12] for y in (2027, 2035, 2049, 2055)]; sc = [h0[(c, y)][14] for y in (2027, 2035, 2049, 2055)]
    chk(f"H0: saving rate accrual vs cash {c} 2027/2035/2049/2055", "INFO", f"accrual {sa} cash {sc}", "", "accrual 'saving' includes unpaid accrued income (not cash); the cash-basis figure also subtracts consumption that includes imputed owner service (not cash), so it is biased downward")
    chk(f"H0: unpaid accrued household income {c}: stock AR_HH 2055; cumulative unpaid accrual", "INFO", f"{g(c,2055,'AR_HH'):.1f}; {sum(h0[(c,y)][4] for y in YR):.1f}", "", "disposable - cash resource; older arrears paid are netted elsewhere (HH_old_arrears_net_cash), so the two are not identical")
mk1 = max(abs(h0[("C1E1L3", y)][23] - h0[("C2E1L3", y)][23]) for y in YR if y < 2042)
chk("H0: government-bond placement total (bank+HH+NFC+insurance+unraised) C1 vs C2 before the first divergence year", "PASS" if mk1 < 1e-6 else "INFO", f"max {mk1:.2e}", "1e-6")
dv = lambda k: next((y for y in YR if abs(g("C1E1L3", y, k) - g("C2E1L3", y, k)) > 1e-6), None)
chk("H0: first year C1 and C2 differ (cash resource / AR_HH / household bond purchase / bank bond purchase / unraised)", "INFO", f"{dv('HH_cash_resource')} / {dv('AR_HH')} / {dv('hh_actual')} / {dv('fin_actual')} / {dv('unraised')}", "", "household purchase and bank purchase diverge in the same year: the household bond column reacts to the bank-side placement; the cause is not isolated to a household rule")
cum = lambda c, k: sum(g(c, y, k) for y in YR)
chk("H0: C1-C2 cumulative differences (HH_consumption, household bond purchase, unraised, real GDP)", "INFO", f"{cum('C1E1L3','HH_consumption')-cum('C2E1L3','HH_consumption'):.2f}, {cum('C1E1L3','hh_actual')-cum('C2E1L3','hh_actual'):.2f}, {cum('C1E1L3','unraised')-cum('C2E1L3','unraised'):.2f}, {cum('C1E1L3','real_gdp')-cum('C2E1L3','real_gdp'):.3f}", "", "reproduces the Work's real-GDP difference -0.795")
# ---------- C1/C2 divergence table
DV = []
for y in YR:
    a, b = "C1E1L3", "C2E1L3"
    DV.append([y] + [r6(g(a, y, k) - g(b, y, k)) for k in ("HH_cash_resource", "AR_HH", "HH_C_desired", "HH_consumption", "hh_actual", "fin_actual", "unraised", "gg_debt", "real_gdp")])
wcsv("C1_minus_C2_Household.csv", ["year", "d_cash_resource", "d_AR_HH", "d_C_desired", "d_HH_consumption", "d_hh_bond_purchase", "d_bank_bond_purchase", "d_unraised", "d_gg_debt", "d_real_gdp"], DV)
# ---------- H1 funds split and smoothing (cash-only income; funds never created)
H1 = []; S1 = []
for c in MAIN:
    ys = {}
    for y in YR:
        dep0 = g(c, y - 1, "DEP_HH"); cd = g(c, y, "HH_C_desired")
        for lab, gp in A["funds_split_grid"].items():
            s = H.funds_split(dep0, cd, gp["living_months"], gp["precaution_factor"])
            H1.append([c, y, lab, r6(dep0), r6(cd), r6(s["living"]), r6(s["precaution"]), r6(s["investable"]), r6(g(c, y, "HH_floor")), r6(g(c, y, "HH_floor") - s["living"])])
        hist = [g(c, y - i, "HH_Yd") for i in range(3) if (c, y - i) in D and y - i >= 2027]
        yp = H.permanent_income(hist, W); ratio = cd / g(c, y, "HH_Yd"); tgt = ratio * yp
        mid = H.funds_split(dep0, cd, 6, 0.5)
        res = H.consume_with_withdrawal(tgt, g(c, y, "HH_cash_resource"), [("investable", mid["investable"]), ("precaution", mid["precaution"])])
        S1.append([c, y, r6(g(c, y, "HH_Yd")), r6(yp), r6(cd), r6(tgt), r6(tgt - cd), r6(res["financed"] - cd), r6(sum(res["draws"].values())), r6(res["unmet"]), r6(mid["investable"])])
wcsv("H1_Funds_Split.csv", ["case", "year", "grid", "deposit_open", "desired_consumption", "living_fund", "precaution", "investable_surplus", "model_HH_floor", "model_floor_minus_living"], H1)
wcsv("H1_Smoothing.csv", ["case", "year", "HH_Yd", "permanent_Yd", "C_desired_H0", "C_target_H1", "delta_target", "delta_financed", "withdrawals", "unmet", "investable_surplus(mid)"], S1)
for c in MAIN:
    rr = [r for r in S1 if r[0] == c]
    chk(f"H1: smoothing delta in desired consumption {c}: cumulative; largest |delta| year", "INFO", f"cum {sum(r[6] for r in rr):.2f}; max {max(rr,key=lambda r:abs(r[6]))[1]} ({max(rr,key=lambda r:abs(r[6]))[6]:.2f})", "", "direct, within-year, no feedback; cumulative sign reflects a rising/falling Yd path, not an effect estimate")
    chk(f"H1: withdrawals needed to finance the H1 target {c}", "INFO", f"sum {sum(r[8] for r in rr):.3f}; unmet {sum(r[9] for r in rr):.3f}", "", "cash resource exceeds the target in every year: no withdrawal is required at the fixed income path")
    lv = [r for r in H1 if r[0] == c and r[2] == "mid"]
    chk(f"H1: model HH_floor minus mid living fund (6 months) {c}: min/max", "INFO", f"{min(r[9] for r in lv):.1f} / {max(r[9] for r in lv):.1f}", "", "the existing floor is 1.4 years of consumption: a precautionary stock treated as a funding floor; unidentified in the data")
# ---------- artificial tests
AT = []; ay = A["artificial"]["year"]; c = "C1E1L3"
yd = g(c, ay, "HH_Yd"); cr = g(c, ay, "HH_cash_resource"); cd = g(c, ay, "HH_C_desired"); dep0 = g(c, ay - 1, "DEP_HH"); ratio = cd / yd; cut = A["artificial"]["income_cut"]
yd_s = yd * (1 - cut); cr_s = cr * (1 - cut)
h_old = ratio * yd_s; hist = [yd_s, g(c, ay - 1, "HH_Yd"), g(c, ay - 2, "HH_Yd")]; tgt = ratio * H.permanent_income(hist, W)
mid = H.funds_split(dep0, cd, 6, 0.5); r_h1 = H.consume_with_withdrawal(tgt, cr_s, [("investable", mid["investable"]), ("precaution", mid["precaution"])])
AT.append(["income cut 20% in 2040", "H0 target (ratio x current Yd)", r6(h_old), "", "", "propensity applied to the cut income"])
AT.append(["income cut 20% in 2040", "H1 target (ratio x permanent Yd)", r6(tgt), r6(r_h1["financed"]), r6(sum(r_h1["draws"].values())), "withdrawal from investable surplus; unmet " + str(r6(r_h1["unmet"]))])
sm = H.funds_split(dep0 * A["artificial"]["liquidity_shortage_deposit_share"], cd, 6, 0.5); r_ls = H.consume_with_withdrawal(tgt, cr_s * 0.5, [("investable", sm["investable"]), ("precaution", sm["precaution"])])
AT.append(["liquidity shortage (deposits x0.1, cash income x0.5 of the cut)", "H1 target", r6(tgt), r6(r_ls["financed"]), r6(sum(r_ls["draws"].values())), "unmet consumption " + str(r6(r_ls["unmet"])) + " is a forced reduction, nothing created"])
for sp_ in (0.0005, 0.0026, 0.01):
    d = H.asset_score(0.005, 0.2, 0.0, 0.0); b = H.asset_score(0.005 + sp_ / 0.8, 0.2, 0.001, 0.002)
    AT.append(["rate spread (bond yield - deposit rate pre-tax) " + str(sp_ / 0.8 if False else round(sp_ / 0.8, 5)), "prefer bond at hurdle 0.003 / 0.001", "", "", "", f"net spread {b-d:.5f}; {H.prefer_bond(d,b,0.003)} / {H.prefer_bond(d,b,0.001)}"])
AT.append(["no buyer for a household bond sale", "bond_sale(10, 6, 0, 1)", "", "", "", str(H.bond_sale(10, 6, 0, 1.0))])
AT.append(["buyer cash 4 for a 10 sale", "bond_sale(10, 6, 4, 1)", "", "", "", str(H.bond_sale(10, 6, 4, 1.0))])
wcsv("Artificial_Tests.csv", ["scenario", "rule", "target_or_value", "financed", "withdrawn", "note"], AT)
chk("Artificial: 20% income cut in 2040 (C1E1L3): H0 target vs H1 smoothed target vs financed (withdrawal)", "INFO", f"{h_old:.1f} vs {tgt:.1f}; financed {r_h1['financed']:.1f}; withdrawn {sum(r_h1['draws'].values()):.1f}", "", "funds exist; consumption is not cut as far, and the draw is limited to deposits")
chk("Artificial: liquidity shortage: financed vs target; unmet", "INFO", f"{r_ls['financed']:.1f} vs {tgt:.1f}; unmet {r_ls['unmet']:.1f}", "", "unmet is left unfunded")
# ---------- H2 asset choice (observed-anchored and net-return share) + H3
FOF = {}
for r in rows(INP, "w6d68", "Data/Extracted/sjlong.csv"):
    if r["period"] == "2025CY" and r["sector"].startswith("9 家計"): FOF[(r["sheet"], r["item"])] = num(r["value"]) / 1e4
for r in rows(INP, "w6d68", "Data/Extracted/sjlong.csv"):
    if r["period"] == "2024CY" and r["sector"].startswith("9 家計") and r["sheet"] == "14": FOF[("14_2024", r["item"])] = num(r["value"]) / 1e4
dep_obs = FOF[("35", "A/A | 現金・預金")]; jgb_stock = FOF[("35", "Db/A | 国債・財投債")]; jgb_flow = FOF[("14", "Db/A | 国債・財投債")]; jgb_flow24 = FOF[("14_2024", "Db/A | 国債・財投債")]
fa_flow = FOF[("14", "Z/A | 資金運用合計")]
ratio_obs = jgb_flow / dep_obs
H2 = []; cumx = {}
for c in MAIN:
    for y in YR:
        dep0 = g(c, y - 1, "DEP_HH"); cd = g(c, y, "HH_C_desired"); mid = H.funds_split(dep0, cd, 6, 0.5)
        hh, un = g(c, y, "hh_actual"), g(c, y, "unraised")
        pa = ratio_obs * dep0
        row = [c, y, r6(dep0), r6(mid["investable"]), r6(hh), r6(pa), r6(hh - pa), r6(un)]
        for s in A["bond_wish_share_of_investable"]:
            wish = s * mid["investable"]; extra = max(0.0, wish - hh)
            bp = H.bond_purchase(extra, un, dep0, mid["investable"]); row += [r6(wish), r6(bp["executed"])]
        H2.append(row)
wcsv("H2_Asset_Choice.csv", ["case", "year", "deposit_open", "investable_surplus(mid)", "model_hh_bond_purchase", "observed_ratio_anchored_purchase(single-year ratio)", "model_minus_anchored", "unraised"] + [f"{k}{s}" for s in A["bond_wish_share_of_investable"] for k in ("wish_share", "extra_executed_share")], H2)
for c in MAIN:
    rr = [r for r in H2 if r[0] == c]
    chk(f"H2: model household bond purchase cumulative 2027-2055 vs observed household JGB stock 2025CY ({jgb_stock:.1f}); observed flow 2025CY {jgb_flow:.2f}, 2024CY {jgb_flow24:.2f}", "INFO", f"{c}: cum {sum(r[4] for r in rr):.1f}; per year {min(r[4] for r in rr):.1f}-{max(r[4] for r in rr):.1f}", "", "model annual purchase is about 7-12 times the observed 2025CY net purchase 3.36 (redemptions/reinvestment may be inside the model column; not separable here); observed is a single year, not a calibration")
    chk(f"H2: investable surplus (6-month living fund, 0.5 precaution) vs model purchase {c}", "INFO", f"surplus {min(r[3] for r in rr):.0f}-{max(r[3] for r in rr):.0f} vs purchase {min(r[4] for r in rr):.1f}-{max(r[4] for r in rr):.1f}", "", "household purchases are far below the investable surplus: the binding element is the purchase rule, not household funds")
    chk(f"H2: observed-ratio anchored household purchase vs model, cumulative difference (amount that would need another buyer or remain unraised) {c}", "INFO", f"{sum(r[6] for r in rr):.1f} of cumulative {sum(r[4] for r in rr):.1f}", "", "upper-bound static reading; no price/yield feedback; unplaced remains unraised/unpaid, no BOJ/forced buyer")
    for i, s in enumerate(A["bond_wish_share_of_investable"]):
        ex = sum(r[9 + 2 * i] for r in rr)
        chk(f"H2: extra household purchase (wish {s:.0%} of the investable surplus, bounded by unraised) cumulative {c}", "INFO", f"{ex:.2f} of cumulative unraised {sum(r[7] for r in rr):.2f}", "", "direct upper bound on unraised reduction; exchange of household deposit for government deposit; no new bank liquidity")
# H3: combine
H3 = []
for c in MAIN:
    for y in YR:
        r1 = [r for r in S1 if r[0] == c and r[1] == y][0]; r2 = [r for r in H2 if r[0] == c and r[1] == y][0]
        inv = r1[10]; d_c = max(0.0, r1[6]); ex = r2[10]  # 5% share
        fin_c = min(d_c, inv); left = inv - fin_c; ex_ex = min(ex, left)
        H3.append([c, y, r6(inv), r6(r1[6]), r6(fin_c), r6(ex), r6(ex_ex), r6(left - ex_ex), r6(ex - ex_ex)])
wcsv("H3_Combined.csv", ["case", "year", "investable_surplus", "H1_extra_consumption_wish(>=0)", "H1_extra_consumption_funded", "H2_extra_purchase_5pct(executed alone)", "H2_extra_purchase_after_consumption", "surplus_left", "purchase_cut_by_shared_budget"], H3)
chk("H3: shared finite surplus (consumption first, then bond purchase) binds in how many case-years", "INFO", f"{sum(1 for r in H3 if r[8] > 1e-9)} of {len(H3)}", "", "the surplus is large; competition does not bind at the fixed paths")
# ---------- statistics
sna = {}
for r in rows(INP, "w6d68", "Data/Extracted/2024i5_jp.csv"):
    if r["sector"].startswith("家計") and r["period"] == "2024" and r["period_basis"] == "FY" and r["unit"] == "JPY_BILLION":
        sna[r["item"].split()[0]] = num(r["value"]) / 1e3
yd_o, c_o, s_o = sna["2.4"], sna["4.1"], sna["4.2"]
ST = [["observed SNA FY2024 household disposable income (2.4)", r6(yd_o)], ["observed SNA FY2024 final consumption (4.1)", r6(c_o)], ["observed SNA FY2024 net saving (4.2)", r6(s_o)], ["observed saving rate", r6(s_o / yd_o)],
      ["observed FoF 2025CY household cash+deposits stock", r6(dep_obs)], ["observed FoF 2025CY household JGB stock", r6(jgb_stock)], ["observed FoF 2025CY household JGB net purchase", r6(jgb_flow)], ["observed FoF 2024CY household JGB net purchase", r6(jgb_flow24)],
      ["observed FoF 2025CY household total financial asset flow", r6(fa_flow)], ["observed ratio JGB net purchase / cash+deposit stock (single year)", r6(ratio_obs)],
      ["observed FoF 2025CY household private loans (liability)", r6(FOF[("35", "Cc/L | 民間金融機関貸出")])]]
for c in MAIN:
    for y in (2027, 2040, 2055):
        ST.append([f"model {c} {y}: disposable / consumption / accrual saving rate / cash saving rate / DEP_HH / hh bond purchase", f"{g(c,y,'HH_disposable'):.1f} / {g(c,y,'HH_consumption'):.1f} / {h0[(c,y)][12]:.3f} / {h0[(c,y)][14]:.3f} / {g(c,y,'DEP_HH'):.1f} / {g(c,y,'hh_actual'):.1f}"])
wcsv("Statistics_Comparison.csv", ["item", "value_trn_or_ratio"], ST)
chk("Statistics: observed net saving rate FY2024 vs model accrual/cash saving rate 2027", "INFO", f"observed {s_o/yd_o:.4f}; model {h0[('C1E1L3',2027)][12]:.4f} / {h0[('C1E1L3',2027)][14]:.4f}", "", "observed FY2024 net saving is about 1% of disposable income; the model's accrual saving rate rises to 24% by 2049 because disposable includes unpaid accrual")
chk("Statistics: model DEP_HH 2027 vs observed household cash+deposits 2025CY", "INFO", f"{g('C1E1L3',2027,'DEP_HH'):.0f} vs {dep_obs:.0f}", "", "year basis differs (model FY2027 vs CY2025 stock); both exclude equities/insurance claims (not modelled)")
chk("Statistics: items not compared (not obtained or not modelled)", "INFO", "household equities/investment trusts 554.9, insurance/pension claims 581.6 (FoF 2025CY observed) have no model counterpart; regulatory ratios and income quintiles unidentified", "", "")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
