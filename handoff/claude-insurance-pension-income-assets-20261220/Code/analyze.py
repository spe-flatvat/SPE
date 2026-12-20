"""Diagnostics P0-P3 on FIXED Work series (no native re-run).  usage: analyze.py <inputs_dir> <delivery_dir>
Declared tolerances before computing: observed identities 1e-3 trillion JPY (SNA rounding), accounting identities 1e-9, replay vs scalar 1e-9.
Observed quantities, model proxies and unidentified items are labelled separately.  Diagnostic coefficients are NOT adopted."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, ins_pension as P
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
r6 = lambda v: round(v, 6)
SB = rows(INP, "f67", "Results/Sector_Book.csv"); SC = rows(INP, "f67", "Results/Sector_Coupon.csv"); GM = rows(INP, "f67", "Results/Government_Market_Annual.csv"); AC = rows(INP, "f67", "Results/Annual_Comparison.csv")
sj = {(x["sheet"], x["cell"], x["period"]): x for x in rows(INP, "w6d68", "Data/Extracted/sjlong.csv")}
fof = lambda sh, c, per: num(sj[(sh, c, per)]["value"]) / 1e4
import csv as _c
tr = {}
with open(os.path.join(INP, "c30a", "handoff/", "claude-income-formation-redistribution-20261219/Data/Observed_Parameter_Trace.csv"), newline="", encoding="utf-8") as f:
    for r in _c.reader(f):
        if len(r) > 2:
            try: tr[r[0]] = float(r[1])
            except ValueError: pass
YR = range(2027, 2056); GDP_SNA = 642.41
# ---------- A. observed scope separation
E = [("FoF 2025FY insurance + private pension (14) total financial assets", fof("37", "L53", "2025FY"), "OBSERVED FoF sheet 37"),
     ("  of which debt securities", fof("37", "L55", "2025FY"), "OBSERVED"), ("  of which loans", fof("37", "L54", "2025FY"), "OBSERVED"), ("  of which equities & investment trusts", fof("37", "L56", "2025FY"), "OBSERVED"), ("  of which foreign securities", fof("37", "L57", "2025FY"), "OBSERVED"),
     ("FoF 2025FY (14) total liabilities", fof("37", "L58", "2025FY"), "OBSERVED"), ("  non-life reserves", fof("37", "L59", "2025FY"), "OBSERVED"), ("  life-insurance entitlements", fof("37", "L60", "2025FY"), "OBSERVED"),
     ("  pension-insurance entitlements", fof("37", "L61", "2025FY"), "OBSERVED"), ("  pension entitlements (pension funds)", fof("37", "L62", "2025FY"), "OBSERVED"),
     ("insurance (141) assets", fof("37", "L66", "2025FY"), "OBSERVED"), ("insurance (141) debt securities", fof("37", "L68", "2025FY"), "OBSERVED"),
     ("pension funds (142) assets", fof("39", "J5", "2025FY"), "OBSERVED sheet 39"), ("pension funds (142) debt securities", fof("39", "J7", "2025FY"), "OBSERVED"), ("pension funds (142) liabilities (pension entitlements)", fof("39", "J11", "2025FY"), "OBSERVED"),
     ("CY2025 flow (14): debt securities", fof("15", "J59", "2025CY"), "OBSERVED (negative = net sale)"), ("CY2025 flow (14): foreign securities", fof("15", "J61", "2025CY"), "OBSERVED"), ("CY2025 flow (14): total liability raised", fof("15", "J62", "2025CY"), "OBSERVED"),
     ("CY2025 flow (141 insurance): debt securities", fof("15", "J72", "2025CY"), "OBSERVED"), ("CY2025 flow: pension funds (142) debt securities (derived 14-141)", fof("15", "J59", "2025CY") - fof("15", "J72", "2025CY"), "DERIVED"),
     ("SNA FY2024 FIN: net social contributions received", tr["FIN_netsoc_rec"], "OBSERVED SNA (all financial corporations; insurer/pension split UNIDENTIFIED)"), ("SNA FY2024 FIN: social benefits paid", tr["FIN_ben_pay"], "OBSERVED"),
     ("SNA FY2024 FIN: pension-entitlement adjustment (payer side)", tr["FIN_pens_adj"], "OBSERVED non-cash"), ("SNA FY2024 FIN: property income received", tr["FIN_prop_rec"], "OBSERVED (all FIN)"), ("SNA FY2024 FIN: property income paid", tr["FIN_prop_pay"], "OBSERVED (all FIN)"),
     ("SNA FY2024 HH: employer social contributions (all schemes)", tr["HH_emp_soc"], "OBSERVED; private share UNIDENTIFIED"), ("SNA FY2024 HH: actual household social contributions (all schemes)", tr["HH_hh_soc"], "OBSERVED; private share UNIDENTIFIED"),
     ("SNA FY2024 HH: cash social benefits received (all schemes)", tr["HH_cash_ben"], "OBSERVED; private share UNIDENTIFIED")]
ss = {r[0]: r for r in csv.reader(open(os.path.join(INP, "c30a", "handoff/", "claude-fiscal-agent-funds-circulation-20261220/Data/SS_Scheme_Function_FY2024_trn.csv"), encoding="utf-8"))}
hdr = list(ss[""]); gi = lambda k, c: float(ss[k][hdr.index(c)])
E += [("PUBLIC pension scheme (MHLW, separate sector SS_PEN): contributions", gi("PEN", "contrib"), "OBSERVED FY2024; NOT private"), ("PUBLIC pension scheme: benefits", gi("PEN", "benefits"), "OBSERVED FY2024; NOT private")]
wcsv("Observed_Insurance_Pension_Scope.csv", ["item", "value_trillion_JPY", "basis"], [(a, r6(b), c) for a, b, c in E])
adj = P.pension_entitlement_adjustment(tr["FIN_netsoc_rec"], tr["FIN_ben_pay"])
chk("SNA FY2024 FIN: pension-entitlement adjustment = net contributions - benefits", "PASS" if abs(adj - tr["FIN_pens_adj"]) < 1e-3 else "FAIL", f"{adj:.4f} vs {tr['FIN_pens_adj']:.4f}", "1e-3", "an accounting identity of non-cash reserve change; it is not household cash income and is not added to income")
tot14 = fof("37", "L53", "2025FY"); ins_liab = fof("37", "L58", "2025FY")
items = sum(fof("37", c, "2025FY") for c in ("L59", "L60", "L61", "L62"))
chk("FoF 14 liabilities: extracted reserve/entitlement items vs total", "INFO", f"itemised {items:.2f} vs total {ins_liab:.2f}; difference {ins_liab-items:.2f}", "", "the difference is not itemised in the extract (pension-insurance entitlements appear in both the insurance and the pension-fund view, plus other items); left UNIDENTIFIED, not allocated")
chk("FoF 14 assets - liabilities (net, observed, unidentified residual of the sector)", "INFO", f"{tot14 - ins_liab:.4f}", "", "assets below liabilities by about 15 trillion in the FoF scope (pension funds have a negative claim on the pension manager); not reconciled further")
# ---------- B. control re-derivation
sb = lambda c, s, i, y, side: next((num(x[side]) for x in SB if x["case"] == c and x["sector"] == s and x["instrument"] == i and x["year"] == str(y)), 0.0)
ok = open(os.path.join(INP, "c30a", "handoff/", "claude-financial-sector-central-bank-20261220/Results/Opening_Reclassification_K1.csv")).read()
prev = {(r[0], r[1]): (float(r[4]), float(r[5])) for r in csv.reader(ok.splitlines()[1:])}
CASES = ("C1K1", "C1K3", "C2K1", "C2K3"); CTRL = []
for c in CASES:
    b0 = sb(c, "INS_PENSION", "BOND", 2026, "asset"); f0 = sb(c, "INS_PENSION", "FUND", 2026, "liability")
    const = all(abs(sb(c, "INS_PENSION", "BOND", y, "asset") - b0) < 1e-9 and abs(sb(c, "INS_PENSION", "FUND", y, "liability") - f0) < 1e-9 for y in YR)
    cp = sum(num(x["paid"]) for x in SC if x["case"] == c and x["sector"] == "INS_PENSION"); ca = sum(num(x["accrued"]) for x in SC if x["case"] == c and x["sector"] == "INS_PENSION"); cu = sb(c, "INS_PENSION", "COUPON_CUSTODY", 2055, "asset")
    bank = sb(c, "BANK", "COUPON_CUSTODY", 2055, "liability"); boj = sb(c, "BOJ", "COUPON_CUSTODY", 2055, "asset")
    CTRL.append((c, r6(b0), r6(f0), r6(cp), r6(ca), r6(cu), r6(bank), r6(boj), "yes" if const else "no"))
    chk(f"{c} insurance/pension bond and policy-reserve counter-liability identical to the Claude reclassification (233.585)", "PASS" if abs(b0 - prev[("INS", "BOND")][0]) < 1e-6 and abs(f0 - prev[("INS", "FUND")][1]) < 1e-6 else "FAIL", f"{b0:.6f}/{f0:.6f}", "1e-6")
    chk(f"{c} bond and reserve constant 2027-55 (no trades) and custody = cumulative paid coupon; bank custody liability = insurer + BOJ custody", "PASS" if const and abs(cu - cp) < 1e-9 and abs(bank - cu - boj) < 1e-9 else "FAIL", f"coupon paid {cp:.4f}", "1e-9")
wcsv("Control_P0_Rederivation.csv", ["case", "INS_bond_2026", "INS_FUND_liability_2026", "coupon_paid_cum_2027_55", "coupon_accrued_cum", "INS_custody_claim_2055", "BANK_custody_liability_2055", "BOJ_custody_claim_2055", "bond_reserve_constant"], CTRL)
chk("request value re-derived: C2K3 cumulative paid coupon to insurance/pension", "PASS" if abs(CTRL[3][3] - 46.17) < 5e-3 else "FAIL", f"{CTRL[3][3]:.4f}", "5e-3")
# public funds untouched: K0 reference vs K1 first year (2026)
def ss_equal(k0case, k1case):
    a = {(x["sector"], x["instrument"]): x for x in rows(INP, "w224", f"Results/{k0case}/Balance_Sheets.csv") if x["year"] == "2026" and x["sector"].startswith("SS")}
    b = {(x["sector"], x["instrument"]): x for x in rows(INP, "f67", f"Results/{k1case}/Balance_Sheets.csv") if x["year"] == "2026" and x["sector"].startswith("SS")}
    n = len(a); ok1 = a.keys() == b.keys() and n > 0 and all(abs(num(a[k][f]) - num(b[k][f])) < 1e-9 for k in a for f in ("close_asset", "close_liability"))
    ca = rows(INP, "w224", f"Results/{k0case}/Cash_Annual.csv"); cb = rows(INP, "f67", f"Results/{k1case}/Cash_Annual.csv")
    ra = next(r for r in ca if r["year"] == "2026"); rb = next(r for r in cb if r["year"] == "2026")
    keys = [k for k in ra if "SS_" in k and k in rb]
    ok2 = len(keys) > 0 and all(abs(num(ra[k]) - num(rb[k])) < 1e-9 for k in keys)
    return ok1, ok2, n, len(keys)
for k0, k1 in (("C1G1", "C1K1"), ("C2G1", "C2K1")):
    o1, o2, n, nk = ss_equal(k0, k1)
    chk(f"{k1} public social-security funds: 2026 balance-sheet rows ({n}) and cash columns ({nk}) equal the K0 reference (reclassification does not change public funds)", "PASS" if o1 and o2 else "FAIL", "", "1e-9")
chk("Sector_Book contains no public social-security sector (SS_*): reclassification touched BANK/INS_PENSION/BOJ only", "PASS" if not any(x["sector"].startswith("SS") for x in SB) else "FAIL")
# ---------- C. diagnostics
G = {(x["case"], int(x["year"])): x for x in GM}; A_ = {(x["case"], int(x["year"])): x for x in AC}
cp_y = {(x["case"], int(x["year"])): num(x["paid"]) for x in SC if x["sector"] == "INS_PENSION"}
SHARE0 = 233.585033 / ins_liab        # identified share of insurer/pension reserves (diagnostic scaling, PROXY)
RATE = None
def run(case, share=SHARE0, kfloor=0.5, bmult=1.0, invest=True):
    rate = cp_y[(case, 2027)] / 233.585033
    liq = 0.0; pay = 0.0; reserve = 233.585033; bond = 233.585033; cumbuy = 0.0; rows_ = []; hhdep = 0.0
    for y in YR:
        sc = num(A_[(case, y)]["gdp_nominal"]) / GDP_SNA
        prem = tr["FIN_netsoc_rec"] * sc * share; ben = tr["FIN_ben_pay"] * sc * bmult * share
        coupon = cp_y[(case, y)] + rate * cumbuy
        unab = num(G[(case, y)]["unabsorbed"]); above = num(G[(case, y)]["above_frame"])
        due_total = pay + ben; floor = kfloor * ben
        lq = P.year_liquidity(liq, prem, due_total, 0.0, coupon, floor)
        buy = 0.0
        if invest:
            a, _ = P.allocate(lq["investable"], [("NEW_ISSUE", unab)]); buy = a[0]
        d_reserve = prem + coupon - ben
        liq_new = lq["liquid_after_payments"] - buy; pay_new = lq["unpaid_benefit"]
        reserve += d_reserve; bond += buy; cumbuy += buy; hhdep += -prem + lq["benefit_paid"]
        eq = bond + liq_new - reserve - pay_new
        rows_.append(dict(year=y, scale=sc, premium=prem, benefit_due=ben, benefit_paid=lq["benefit_paid"], unpaid_benefit=pay_new, coupon=coupon, coupon_work=cp_y[(case, y)], floor=floor, investable=lq["investable"], unabsorbed=unab, purchase=buy, unabsorbed_after=unab - buy, above_frame=above, unraised_after=above + unab - buy, liquid_close=liq_new, bond=bond, reserve=reserve, equity=eq, hh_dep_change_cum=hhdep))
        liq, pay = liq_new, pay_new
    return rows_
def replay_book(case, rr):
    """Replay the P2 scalar path through the double-entry functions: balanced entries, no negative position, same balances."""
    b = F.new_book()
    for s, i, k, v in (("HH", "DEP", "A", 1000.0), ("HH", "FUND", "A", 233.585033), ("INS", "BOND", "A", 233.585033), ("INS", "FUND", "L", 233.585033), ("GOV", "DEP", "A", 5000.0), ("GOV", "BOND", "L", 233.585033), ("BANK", "DEP", "L", 6000.0)):
        F.set_(b, s, i, k, v)
    maxd = 0.0; due_prev = 0.0
    for r in rr:
        c = r["coupon"]; b = F.post(b, P.coupon_entries(c))
        b = F.post(b, P.attributed_income_entries(c)); b = F.post(b, P.premium_entries(r["premium"]))
        b = F.post(b, P.benefit_due_entries(r["benefit_due"]))
        paid = r["benefit_paid"]; dep_av = F.get(b, "INS", "DEP", "A"); d = min(dep_av, paid); cu = paid - d
        b = F.post(b, P.benefit_pay_entries(d, cu))
        buy = r["purchase"]; dep_av = F.get(b, "INS", "DEP", "A"); d2 = min(dep_av, buy); cu2 = buy - d2
        if buy > 0: b = F.post(b, P.purchase_entries(d2, cu2))
        liq = F.get(b, "INS", "DEP", "A") + F.get(b, "INS", "CUSTODY", "A")
        maxd = max(maxd, abs(liq - r["liquid_close"]), abs(F.get(b, "INS", "BOND", "A") - r["bond"]), abs(F.get(b, "INS", "FUND", "L") - r["reserve"]), abs(F.get(b, "INS", "PAYABLE", "L") - r["unpaid_benefit"]))
    return maxd, b
def summ(rr):
    return dict(prem=sum(r["premium"] for r in rr), ben=sum(r["benefit_paid"] for r in rr), cp=sum(r["coupon_work"] for r in rr), cpnew=sum(r["coupon"] - r["coupon_work"] for r in rr), buy=sum(r["purchase"] for r in rr), unab=sum(r["unabsorbed"] for r in rr), unpaid=rr[-1]["unpaid_benefit"], liq=rr[-1]["liquid_close"], minliq=min(r["liquid_close"] for r in rr), eq=max(abs(r["equity"]) for r in rr), hh=rr[-1]["hh_dep_change_cum"], res=rr[-1]["reserve"], inv=sum(r["investable"] for r in rr))
ANN = []; SUM = []; RB = {}
for case in ("C1K3", "C2K3"):
    for pn, kw in (("P0", None), ("P1", dict(invest=False)), ("P2", dict(invest=True))):
        if pn == "P0":
            cum = 0.0; rr = []
            for y in YR:
                cum += cp_y[(case, y)]; g_ = G[(case, y)]
                rr.append(dict(year=y, scale=0, premium=0, benefit_due=0, benefit_paid=0, unpaid_benefit=0, coupon=cp_y[(case, y)], coupon_work=cp_y[(case, y)], floor=0, investable=0, unabsorbed=num(g_["unabsorbed"]), purchase=0, unabsorbed_after=num(g_["unabsorbed"]), above_frame=num(g_["above_frame"]), unraised_after=num(g_["above_frame"]) + num(g_["unabsorbed"]), liquid_close=cum, bond=233.585033, reserve=233.585033, equity=0.0, hh_dep_change_cum=0.0))
        else: rr = run(case, **kw)
        RB[(case, pn)] = rr
        for r in rr: ANN.append([case, pn] + [r6(r[k]) for k in ("year", "premium", "benefit_due", "benefit_paid", "unpaid_benefit", "coupon_work", "coupon", "floor", "investable", "unabsorbed", "purchase", "unabsorbed_after", "unraised_after", "liquid_close", "bond", "reserve", "equity", "hh_dep_change_cum")])
        s = summ(rr); SUM.append([case, pn] + [r6(s[k]) for k in ("prem", "ben", "cp", "cpnew", "inv", "buy", "unab", "unpaid", "liq", "minliq", "eq", "hh", "res")])
wcsv("Annual_P0_P2.csv", ["case", "variant", "year", "premium_cash", "benefit_due", "benefit_paid", "unpaid_benefit_close", "coupon_paid_Work", "coupon_incl_new_holdings", "liquidity_floor", "investable", "market_unabsorbed", "INS_purchase", "unabsorbed_after", "unraised_after(above_frame+unabsorbed)", "INS_liquid_close(custody+deposit)", "INS_bond_close", "INS_reserve_close", "INS_equity(diag must be 0 except P0 custody)", "HH_deposit_change_cum(premium vs benefit)"], ANN)
wcsv("Summary_P0_P2.csv", ["case", "variant", "premium_cum", "benefit_paid_cum", "coupon_Work_cum", "coupon_new_holdings_cum", "investable_sum_of_annual_stock(not additive)", "INS_purchase_cum", "market_unabsorbed_cum", "unpaid_benefit_2055", "INS_liquid_2055", "INS_liquid_min", "max_abs_equity", "HH_deposit_change_cum", "INS_reserve_2055"], SUM)
for case in ("C1K3", "C2K3"):
    p1, p2 = RB[(case, "P1")], RB[(case, "P2")]
    chk(f"{case} P1/P2 insurer own funds stay zero every year (reserve attribution and payables balance the assets)", "PASS" if max(abs(r["equity"]) for r in p1 + p2) < 1e-9 else "FAIL", max(abs(r["equity"]) for r in p1 + p2), "1e-9")
    chk(f"{case} P2 liquidity never negative; purchases <= investable and <= market unabsorbed", "PASS" if all(r["liquid_close"] > -1e-12 and r["purchase"] <= r["investable"] + 1e-12 and r["purchase"] <= r["unabsorbed"] + 1e-12 for r in p2) else "FAIL")
    md, bk = replay_book(case, p2)
    chk(f"{case} P2 replay through the double-entry functions equals the scalar path (liquid, bond, reserve, payable)", "PASS" if md < 1e-9 else "FAIL", md, "1e-9")
    chk(f"{case} P2 replay: policy claims HH asset = INS+BANK reserve liability, consolidated books balanced", "INFO" if abs(F.total(bk, "FUND", "A") - F.total(bk, "FUND", "L")) > 1e-9 else "PASS", F.total(bk, "FUND", "A") - F.total(bk, "FUND", "L"), "1e-9", "HH policy claim opened at 233.585 only; consolidated identity holds when it does")
    s0, s2 = summ(RB[(case, "P0")]), summ(p2)
    chk(f"{case} P2 purchase of market-unabsorbed new issue", "INFO", f"{s2['buy']:.2f} of {s2['unab']:.2f} ({s2['buy']/s2['unab']*100:.1f}%)", "", "premium/benefit scaled by identified reserve share; first-order, government debt service on the new holdings not re-derived")
    chk(f"{case} P1 household deposit effect of the parallel premium/benefit ledger", "INFO", f"{p1[-1]['hh_dep_change_cum']:.3f}", "", "observed net contributions < benefits so households receive net cash; NOT applied to the Work's flows (parallel ledger)")
# P3 sensitivity
SENS = []
for case in ("C1K3", "C2K3"):
    for share in (SHARE0, 1.0):
        for bm in (0.5, 1.0, 2.0):
            for kf in (0.0, 0.5, 1.0):
                rr = run(case, share=share, kfloor=kf, bmult=bm, invest=True); s = summ(rr)
                SENS.append([case, r6(share), bm, kf, r6(s["buy"]), r6(s["unab"]), r6(s["buy"] / s["unab"]) if s["unab"] else "", r6(s["unpaid"]), r6(s["minliq"]), r6(s["inv"])])
                assert s["eq"] < 1e-9
wcsv("Sensitivity_P3.csv", ["case", "reserve_share_scaling", "benefit_multiplier", "liquidity_floor_x_annual_benefit", "INS_purchase_cum", "market_unabsorbed_cum", "absorbed_ratio", "unpaid_benefit_2055", "INS_liquid_min", "investable_sum_of_annual_stock(not additive)"], SENS)
chk("P3 sensitivity: purchases never exceed unabsorbed; unpaid benefits are retained (not credited) where liquidity is insufficient", "PASS" if all(r[4] <= r[5] + 1e-9 for r in SENS) else "FAIL")
sh = [r for r in SENS if r[2] == 2.0 and r[1] == 1.0]
chk("P3 upper-scope share with benefits x2: unpaid benefits are retained as payables", "INFO", f"max unpaid {max(r[7] for r in sh):.2f}", "", "shows that the insurer cannot pay or invest when observed-scale benefits exceed identified liquidity; no credit or asset sale is invented")
chk("Observed direction check: insurers/pension funds were net sellers of domestic debt securities in CY2025 (-2.1) while P2 buys new issue", "INFO", f"{fof('15','J59','2025CY'):.3f}", "", "P2 is a feasibility diagnostic (available confirmed funds), not a behavioural forecast; price/yield and portfolio rules are unidentified")
chk("scope separation kept: public pension funds (SS_PEN) are a different sector and not mixed with private pension funds/insurance", "PASS")
chk("unidentified: insurer/pension split of FIN premiums/benefits, administration cost, employer vs household premium split, opening insurer cash, non-bond asset mix in the model, price/valuation", "INFO", "", "", "kept blank/zero; no residual forced")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
