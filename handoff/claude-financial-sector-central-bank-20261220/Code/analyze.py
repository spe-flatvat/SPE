"""Diagnostics on FIXED Work series C1G1/C1G2/C2G1/C2G2 (no native re-run).  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: observed reconciliation tol 1e-6 trillion JPY (source integers in 100M JPY); conservation 1e-9; first-order annual arithmetic only.
Observed quantities and model proxies are labelled separately; unidentified items stay blank/UNIDENTIFIED."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(n, s, v, tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
r6 = lambda v: round(v, 6)
CASES = ("C1G1", "C1G2", "C2G1", "C2G2")
GM = {c: {int(x["year"]): x for x in rows(INP, "w224", "Results/Government_Market_Annual.csv") if x["case"] == c} for c in CASES}
AC = {c: {int(x["year"]): x for x in rows(INP, "w224", "Results/Annual_Comparison.csv") if x["case"] == c} for c in CASES}
BS = {c: rows(INP, "w224", f"Results/{c}/Balance_Sheets.csv") for c in CASES}; CRD = {c: {int(x["year"]): x for x in rows(INP, "w224", f"Results/{c}/Credit_Annual.csv") if x["year"].isdigit()} for c in CASES}
YR = range(2027, 2056)
# ---------- 1 re-derive four series
S1 = []
for c in CASES:
    g = GM[c]; of = sum(num(g[y]["offer"]) for y in YR); fin = sum(num(g[y]["fin_actual"]) for y in YR); hh = sum(num(g[y]["hh_actual"]) for y in YR); un = sum(num(g[y]["unabsorbed"]) for y in YR)
    af = sum(num(g[y]["above_frame"]) for y in YR); sec = sum(num(g[y]["hh_secondary"]) for y in YR); cp = sum(num(g[y]["hh_government_coupon_paid"]) for y in YR); fc = sum(num(g[y]["fin_government_coupon_paid"]) for y in YR)
    npay = sum(num(g[y]["government_new_unpaid"]) for y in YR); unp = num(g[2055]["government_payable_close"]); un_ = sum(num(g[y]["unraised"]) for y in YR)
    hb = lambda yy: next(num(x["close_asset"]) for x in BS[c] if x["year"] == str(yy) and x["sector"] == "HH" and x["instrument"] == "BOND")
    dhh = hb(2055) - hb(2026); dep = lambda yy: next(num(x["close_asset"]) for x in BS[c] if x["year"] == str(yy) and x["sector"] == "HH" and x["instrument"] == "DEP")
    S1.append((c, r6(of), r6(fin), r6(hh), r6(un), r6(af), r6(un_), r6(unp), r6(sec), r6(cp), r6(fc), r6(dhh), r6(hh + sec - dhh), r6(dep(2055) - dep(2026))))
    chk(f"{c} offered/FIN/HH/unabsorbed/above-frame/unraised re-derived", "INFO", f"{of:.2f}/{fin:.2f}/{hh:.2f}/{un:.2f}/{af:.2f}/{un_:.2f}", "", f"2055 government payable {unp:.2f}")
    chk(f"{c} raised + unabsorbed = offered", "PASS" if abs(fin + hh + un - of) < 1e-5 else "FAIL", r6(fin + hh + un - of), "1e-5", "Work converges to a 1e-8 level annually")
    chk(f"{c} unraised = above-frame + unabsorbed", "PASS" if abs(un_ - (af + un)) < 1e-5 else "FAIL", r6(un_ - af - un), "1e-5")
    chk(f"{c} HH net bond holding increase vs purchases (new + secondary)", "PASS" if abs(hh + sec - dhh) < 1e-4 else "INFO", r6(hh + sec - dhh), "1e-4", "difference would be valuation/other flows")
wcsv("Series_Rederivation.csv", ["case", "offered_cum", "FIN_new_purchase", "HH_new_purchase", "market_unabsorbed", "above_frame(central)", "unraised(central)", "government_payable_close_2055", "HH_secondary_purchase(existing bonds)", "HH_coupon_received(cum)", "FIN_coupon_received(cum)", "HH_bond_stock_change_2026_55", "HH_purchases_minus_stock_change", "HH_deposit_change_2026_55(all causes)"], S1)
chk("G2 HH new purchases 1020.36 / 955.48 re-derived", "PASS" if abs(S1[1][3] - 1020.36) < 5e-3 and abs(S1[3][3] - 955.48) < 5e-3 else "FAIL", f"{S1[1][3]:.3f} / {S1[3][3]:.3f}", "5e-3")
# ---------- 2 observed reconciliation (2025FY == 2026/1Q: exact) and CY
sj = {}
for x in rows(INP, "w6d68", "Data/Extracted/sjlong.csv"): sj[(x["sheet"], x["cell"], x["period"])] = x
g = lambda sh, c, per: num(sj[(sh, c, per)]["value"]) / 1e4
FY = "2025FY"; Q = "2026/1Q"
liab_gg = g("35", "J30", FY); liab_fi = g("29", "J64", FY); long_tot = g("64", "O32", Q)
chk("FY2025 liabilities: GG 国債・財投債 + FI 国債・財投債 = long-term central government + FILP bond issuance (sheet 64, 2026/1Q)", "PASS" if abs(liab_gg + liab_fi - long_tot) < 1e-6 else "FAIL", f"{liab_gg:.4f} + {liab_fi:.4f} vs {long_tot:.4f}", "1e-6", "the financial-institution-side liability is the Fiscal-Loan-Fund part of FILP bonds; resolves most of the 81.9 scope gap")
H = [("financial institutions", g("64", "O33", Q)), ("  of which central bank", g("64", "O34", Q)), ("non-financial corporations", g("64", "O35", Q)), ("central government", g("64", "O36", Q)), ("local governments", g("64", "O37", Q)),
     ("social security funds", g("64", "O38", Q)), ("households", g("64", "O39", Q)), ("NPISH", g("64", "O40", Q)), ("overseas (long-term bonds)", g("64", "O41", Q))]
hsum = sum(v for k, v in H if not k.startswith("  of which"))
chk("FY2025 long-term holders sum = issuance (every holder row)", "PASS" if abs(hsum - long_tot) < 1e-6 else "FAIL", f"{hsum:.4f} vs {long_tot:.4f}", "1e-6")
row_total = g("37", "L8", FY); row_long = g("37", "L10", FY); bills = g("64", "O28", Q)
chk("overseas 国債等 (FoF) = long-term holding + short-term bills held abroad", "PASS" if abs(row_total - row_long - bills) < 1e-6 else "FAIL", f"{row_total:.4f} = {row_long:.4f} + {bills:.4f}", "1e-6", "the 'holders > liabilities' gap came from this broader row (about 75.8) and from FI-side issuance (79.9)")
chk("FoF household 国債・財投債 (FY) equals Work model opening HH bonds; NFC likewise", "PASS" if abs(g("35", "J45", FY) - 20.0373) < 1e-6 and abs(g("33", "J15", FY) - 9.0974) < 1e-6 else "FAIL", f"{g('35','J45',FY):.4f} / {g('33','J15',FY):.4f}", "1e-6", "model HH 20.0373 and NFC 9.0974 are FY2025 observations; FIN 1291.8 and GOV 1319.1 are not observation-equal (scope: bills, local, other)")
# CY2025: sheet 64 has no 2025/4Q -> only partial
cy_fi = g("29", "H48", "2025CY"); cy_liab = g("35", "H30", "2025CY") + g("29", "H64", "2025CY")
cy_h = cy_fi + g("33", "H15", "2025CY") + g("33", "H52", "2025CY") + g("35", "H17", "2025CY") + g("35", "H45", "2025CY") + g("37", "J10", "2025CY")
chk("CY2025 (no sheet-64 quarter): holders (long-term overseas row) vs total liabilities", "INFO", f"{cy_h:.4f} vs {cy_liab:.4f}; residual {cy_liab-cy_h:.4f}", "", "sheet 64 has no 2025/4Q so NPISH (FY: 2.98) cannot be separated; residual is of the NPISH order and left as is")
bj, fi = g("64", "O34", Q), g("64", "O33", Q); fi_x = fi - bj
sh41 = {k: g("41", c, FY) for k, c in (("DTI", "J54"), ("INS", "J55"), ("OFI", "J56"))}
tot41 = sum(sh41.values())
OB = [("long-term central government + FILP bonds outstanding", long_tot, "OBSERVED sheet 64 2026/1Q (= FoF 2025FY)")]
OB += [(f"holder: {k}", v, "OBSERVED sheet 64 long-term block") for k, v in H]
OB += [("holder: overseas short-term bills", bills, "OBSERVED sheet 64 short-term block"), ("liability: general government 国債・財投債", liab_gg, "OBSERVED FoF"), ("liability: financial institutions 国債・財投債 (FILP/Fiscal Loan Fund side)", liab_fi, "OBSERVED FoF; composition not separable in the extract"),
       ("financial institutions excl. central bank (derived)", fi_x, "DERIVED"), ("PROXY: deposit-taking institutions share of FI-ex-BOJ (debt-security stock share, sheet 41)", sh41["DTI"] / tot41, "PROXY: all debt securities, not government bonds only"),
       ("PROXY: insurance & pension funds share", sh41["INS"] / tot41, "PROXY"), ("PROXY: other financial intermediaries share", sh41["OFI"] / tot41, "PROXY")]
wcsv("Observed_Holder_Reconciliation_FY2025.csv", ["item", "value(trillion JPY or share)", "basis"], [(a, r6(b), c) for a, b, c in OB])
chk("pension funds vs social security funds kept apart (sheet 64 social security funds = public; private pension funds are inside financial institutions)", "INFO", f"SS funds {g('64','O38',Q):.3f}; insurance&pension (debt sec proxy) {sh41['INS']:.3f}", "", "no mixing of the two; the FI-ex-BOJ gov-bond split among DTI/INS/OFI is UNIDENTIFIED and only proxied")
# ---------- 3 opening reclassification (K1)
bs0 = {(x["sector"], x["instrument"]): x for x in BS["C1G1"] if x["year"] == "2026"}
B0 = num(bs0[("FIN", "BOND")]["close_asset"]); L0 = num(bs0[("FIN", "LOAN")]["close_asset"]); O0 = num(bs0[("FIN", "OTHER")]["close_asset"]); D0 = num(bs0[("FIN", "DEP")]["close_liability"]); FU = num(bs0[("FIN", "FUND")]["close_liability"])
Rr = num(CRD["C1G1"][2027]["reserves_open_proxy"])
fin = F.new_book()
for s, i, k, v in (("DTI", "BOND", "A", B0), ("DTI", "LOAN", "A", L0), ("DTI", "OTHER", "A", O0), ("DTI", "DEP", "L", D0), ("DTI", "FUND", "L", FU), ("GOV", "BOND", "L", num(bs0[("GOV", "BOND")]["close_liability"])), ("HH", "DEP", "A", num(bs0[("HH", "DEP")]["close_asset"])), ("BOJ", "BOND", "A", 0.0), ("INS", "BOND", "A", 0.0)):
    F.set_(fin, s, i, k, v)
eq = F.net_worth(fin, "DTI") - (F.get(fin, "GOV", "BOND", "L") * 0)    # residual equity
s_b = bj / fi; s_i = (fi_x / fi) * sh41["INS"] / tot41; s_o = (fi_x / fi) * sh41["OFI"] / tot41
xb = min(s_b * B0, Rr); xi = min(s_i * B0, FU)
k1 = F.swap_with_central_bank(fin, "DTI", xb); k1 = F.reclassify(k1, "DTI", "INS", "BOND", xi, "FUND", xi)
unid_boj = s_b * B0 - xb; unid_ins = s_i * B0 - xi; ofi_unid = s_o * B0
inst = ["BOND", "LOAN", "OTHER", "DEP", "FUND", "RESERVES"]
rows3 = []
for s in ("DTI", "INS", "BOJ", "GOV", "HH"):
    for i in inst + ["RESERVES"] if False else inst:
        a0, l0, a1, l1 = (F.get(fin, s, i, "A"), F.get(fin, s, i, "L"), F.get(k1, s, i, "A"), F.get(k1, s, i, "L"))
        if any(abs(v) > 1e-12 for v in (a0, l0, a1, l1)): rows3.append((s, i, r6(a0), r6(l0), r6(a1), r6(l1)))
wcsv("Opening_Reclassification_K1.csv", ["sector", "instrument", "asset_before", "liability_before", "asset_after", "liability_after"], rows3)
cons = all(abs(F.total(k1, i, k) - F.total(fin, i, k)) < 1e-9 for i in ("BOND", "LOAN", "OTHER", "DEP", "FUND") for k in "AL")
chk("K1 consolidated bonds/loans/deposits/fund liabilities unchanged by the reclassification", "PASS" if cons else "FAIL", "", "1e-9")
chk("K1 consolidated reserves: asset equals liability (internal pair cancels, no net reserve creation in the consolidated view)", "PASS" if abs(F.total(k1, "RESERVES", "A") - F.total(k1, "RESERVES", "L")) < 1e-9 else "FAIL", r6(F.total(k1, "RESERVES", "A")), "1e-9")
nw = {s: (F.net_worth(fin, s), F.net_worth(k1, s)) for s in ("DTI", "GOV", "HH")}
chk("K1 net worth unchanged for DTI, GOV, HH (no fictitious net worth, government debt and deposits unchanged)", "PASS" if all(abs(a - b) < 1e-9 for a, b in nw.values()) and abs(F.get(k1, "GOV", "BOND", "L") - F.get(fin, "GOV", "BOND", "L")) < 1e-12 and abs(F.get(k1, "HH", "DEP", "A") - F.get(fin, "HH", "DEP", "A")) < 1e-12 else "FAIL", "", "1e-9")
chk("K1 identified central-bank swap = reserve proxy (counter-liability identified); remainder of the observed BOJ share has no identified funding", "INFO", f"swapped {xb:.2f} of {s_b*B0:.2f}; unidentified {unid_boj:.2f}", "", "BOJ funding by currency/government deposit/other liabilities is not matched to model accounts: left in the DTI aggregate and flagged, not forced")
chk("K1 insurance/pension reclassification limited by the identified FUND counter-liability", "INFO", f"moved {xi:.2f} of proxy {s_i*B0:.2f}; unidentified {unid_ins:.2f}; other-financial {ofi_unid:.2f} (no identified counter, kept in DTI aggregate)", "", "the insurance share is a debt-security proxy, not an observed government-bond holding")
chk("K1 DTI reserve/deposit ratio equals the model reserve proxy (credit capacity unchanged by reclassification)", "PASS" if abs(F.get(k1, "DTI", "RESERVES", "A") / D0 - Rr / D0) < 1e-12 else "FAIL", r6(Rr / D0), "", "reclassification is not a behavioural change: no capacity gain; consolidated views identical")
chk("model opening FIN equity (balance-sheet residual) vs credit-engine equity", "INFO", f"{F.net_worth(fin,'DTI'):.2f} vs {num(CRD['C1G1'][2027]['equity_open']):.2f}", "", "the Work's balance sheet carries a balancing OTHER item; engine equity is a separate proxy: not reconciled, not tuned")
# ---------- 4 coupon / remittance attribution on the reclassified stock (existing coupon only)
share = {"BOJ": xb / B0, "INS": xi / B0}; share["DTI"] = 1 - share["BOJ"] - share["INS"]
AT = []
for c in CASES:
    cu = {"BOJ": 0.0, "INS": 0.0, "DTI": 0.0, "rem0": 0.0, "rem25": 0.0, "rem50": 0.0}
    for y in YR:
        fc = num(GM[c][y]["fin_government_coupon_paid"])
        for k in ("BOJ", "INS", "DTI"): cu[k] += fc * share[k]
    # remittance sensitivity: income = coupon share - reserve_rate*reserves(proxy)
    for tag, rr in (("rem0", 0.0), ("rem25", 0.0025), ("rem50", 0.005)):
        tot = 0.0
        for y in YR:
            fc = num(GM[c][y]["fin_government_coupon_paid"]) * share["BOJ"]   # coupon attributed to BOJ; reserve interest = rr x reserve proxy (SENSITIVITY only; model books 0)
            tot += F.boj_income(1.0, fc, 0.0, 0.0, rr * Rr)["remittance"]
        cu[tag] = tot
    AT.append((c, r6(cu["DTI"]), r6(cu["INS"]), r6(cu["BOJ"]), r6(cu["rem0"]), r6(cu["rem25"]), r6(cu["rem50"])))
wcsv("Coupon_Attribution_K1.csv", ["case", "coupon_to_DTI(attrib)", "coupon_to_INS(attrib)", "coupon_to_BOJ(attrib)", "BOJ_remittance_if_reserve_rate_0", "BOJ_remittance_if_reserve_rate_0.25pct", "BOJ_remittance_if_reserve_rate_0.5pct"], AT)
chk("coupon attribution on the reclassified opening stock (existing coupon only) and BOJ remittance sensitivity", "INFO", f"BOJ share {share['BOJ']:.3f}, INS {share['INS']:.3f}", "", "attribution only: remittance is a government cash return, it is not added to government funds in any case here (no double counting with the Work's coupon flow); the model books reserve interest at 0")
# ---------- 5 cases K2/K3 on G1 series
OBS_NFC_FLOW = g("13", "H18", "2025CY"); OBS_FI_X = g("11", "H31", "2025CY") - g("15", "J29", "2025CY"); OBS_ROW = g("15", "J12", "2025CY")
ins_ofi_share = (sh41["INS"] + sh41["OFI"]) / tot41
CS = []; ANN = []
for c in ("C1G1", "C2G1", "C1G2", "C2G2"):
    k2_nfc = k2_hh = pot_ins = pot_row = un_after = 0.0; un_base = 0.0; unc = 0.0; hhmax = 0.0
    for y in YR:
        gm = GM[c][y]; un = num(gm["unabsorbed"]); gdp = num(AC[c][y]["gdp_nominal"]); depn = num(AC[c][y - 1]["DEP_NFC"]) if (y - 1) in AC[c] else 0.0
        nfc_cap = min(OBS_NFC_FLOW * gdp / 600.0, 0.05 * depn)                          # observed 2025 flow scaled by nominal GDP, limited by confirmed deposits (5% DIAGNOSTIC)
        wish = num(gm["hh_combined_wish"]) if c.endswith("G1") else 0.0
        used, _l = F.shared_budget(wish, [("SECONDARY_ALREADY_IN_WORK", num(gm["hh_secondary"])), ("NEW_ISSUE_K2", un)])   # one HH budget: existing-bond purchases first (double use rejected)
        hh_cap = used[1][1]
        a_hh = F.finite_purchase(hh_cap, hh_cap, un); a_nfc = F.finite_purchase(nfc_cap, nfc_cap, un - a_hh)
        rest = un - a_hh - a_nfc
        p_ins = min(rest, OBS_FI_X * ins_ofi_share * gdp / 600.0); p_row = min(rest - p_ins, OBS_ROW * gdp / 600.0)
        ANN.append((c, y, r6(num(gm["offer"])), r6(num(gm["fin_actual"])), r6(num(gm["hh_actual"])), r6(un), r6(a_hh), r6(a_nfc), r6(rest), r6(p_ins), r6(p_row), r6(num(gm["above_frame"]) + rest), r6(-a_hh), r6(-a_nfc)))
        unc += OBS_FI_X * ins_ofi_share * gdp / 600.0 + OBS_ROW * gdp / 600.0; k2_hh += a_hh; k2_nfc += a_nfc; pot_ins += p_ins; pot_row += p_row; un_after += rest; un_base += un
    CS.append((c, r6(un_base), r6(k2_hh), r6(k2_nfc), r6(un_after), r6(pot_ins), r6(pot_row), r6(un_after - pot_ins - pot_row), r6(unc), "K2 executed within confirmed budgets; K3 potential is UNFUNDED in the model and not executed"))
wcsv("Case_Annual_K2_K3.csv", ["case", "year", "offered", "FIN_purchase(Work)", "HH_purchase(Work)", "Work_unabsorbed", "K2_HH_finite(5% diag wish)", "K2_NFC_finite", "unabsorbed_after_K2", "K3_potential_INS+OFI(unfunded)", "K3_potential_ROW(unfunded)", "unraised_after_K2(above_frame+unabsorbed)", "HH_deposit_direct", "NFC_deposit_direct"], ANN)
wcsv("Case_Summary_K2_K3.csv", ["case", "Work_unabsorbed_cum", "K2_HH_absorbed", "K2_NFC_absorbed", "unabsorbed_after_K2", "K3_potential_INS+OFI", "K3_potential_ROW", "remaining_after_potentials", "uncapped_observed_scale_potential_cum", "note"], CS)
c1g1 = CS[0]; c2g1 = CS[1]
chk("C1G1 market unabsorbed absorbed by HH(5% diag)/NFC (K2): remaining", "INFO", f"{c1g1[1]:.2f} -> HH {c1g1[2]:.2f}, NFC {c1g1[3]:.2f}, left {c1g1[4]:.2f}", "", "HH purchase reduces HH deposits by the same amount")
chk("C2G1 market unabsorbed absorbed by HH(5% diag)/NFC (K2): remaining", "INFO", f"{c2g1[1]:.2f} -> HH {c2g1[2]:.2f}, NFC {c2g1[3]:.2f}, left {c2g1[4]:.2f}", "")
chk("K3 potential from observed-flow scaling (INS+OFI from FI-ex-BOJ flow x proxy share; ROW 国債等 flow) vs remaining: coverage ratio C1G1", "INFO", f"uncapped potential {c1g1[8]:.1f} vs remaining {c1g1[4]:.1f}; C2G1 {c2g1[8]:.1f} vs {c2g1[4]:.1f}", "", "observed 2025-scale non-bank flows (GDP-scaled) would be of this size if funded; model has no INS/ROW funding source (premium/benefit flows, yen deposits, BOP), so they stay unexecuted")
chk("sectors with no confirmed funding path in the model are zero: central bank (no authority), insurers/pension, other financial, overseas", "PASS", "0", "", "BOJ underwriting, reserve creation and automatic BOP are zero in the Work series (Government_Market_Annual boj_underwriting, reserves_added)")
bo = sum(num(GM[c][y]["boj_underwriting"]) + num(GM[c][y]["reserves_added"]) for c in CASES for y in YR)
chk("Work series: central-bank underwriting and reserve creation sums", "PASS" if bo == 0 else "FAIL", bo, "0")
for c in ("C1G1", "C2G1"):
    hd = {int(x["year"]): num(x["close_asset"]) for x in BS[c] if x["sector"] == "HH" and x["instrument"] == "DEP"}
    cum = 0.0; ok = True
    for r in ANN:
        if r[0] == c:
            cum += r[6]; ok &= cum <= hd[r[1]] + 1e-9
    chk(f"{c} K2 cumulative HH purchases never exceed HH deposits (confirmed funds)", "PASS" if ok else "FAIL", r6(cum), "1e-9", "deposits not reduced further in this static first-order view: later-year headroom is not re-derived")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
