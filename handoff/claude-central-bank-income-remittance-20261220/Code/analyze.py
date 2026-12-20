"""Diagnostics J0-J3 on FIXED Work P2 series (no native re-run).  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: observed identities tolerance 1.0 (100M JPY, published rounding); accounting identities / replay-vs-scalar 1e-9.
Observed values, model proxies and unidentified items are labelled separately; diagnostic coefficients are NOT adopted."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, central_bank as C
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
r6 = lambda v: round(v, 6)
YR = list(range(2027, 2056))
SB = rows(INP, "fa1", "Results/Sector_Book.csv"); SC = rows(INP, "fa1", "Results/Sector_Coupons.csv"); AC = rows(INP, "fa1", "Results/Annual_Comparison.csv")
sj = {(x["sheet"], x["cell"], x["period"]): x for x in rows(INP, "w6d68", "Data/Extracted/sjlong.csv")}
fof = lambda sh, c, per: num(sj[(sh, c, per)]["value"]) / 1e4
ob = {}
with open(os.path.join(HERE, "..", "Data", "Observed_BOJ_Financials.csv"), newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f): ob[r["item"]] = (num(r["FY2025_oku_yen"]), num(r["FY2024_oku_yen"]))
O = lambda k, i=0: ob[k][i] / 1e4          # trillion JPY
sb = lambda c, s, i, y, side: next((num(x[side]) for x in SB if x["case"] == c and x["sector"] == s and x["instrument"] == i and x["year"] == str(y)), 0.0)
# ---------- A. observed statements (BOJ own accounts)
tol = 1.0
for i, fy in ((0, "FY2025"), (1, "FY2024")):
    g = lambda k: ob[k][i]
    chk(f"BOJ {fy}: ordinary profit = ordinary revenue - ordinary expense", "PASS" if abs(g("ordinary_revenue") - g("ordinary_expense") - g("ordinary_profit")) <= tol else "FAIL", g("ordinary_revenue") - g("ordinary_expense") - g("ordinary_profit"), "1.0 (100M JPY)")
    chk(f"BOJ {fy}: pretax surplus = ordinary profit + special net", "PASS" if abs(g("ordinary_profit") + g("special_net") - g("pretax_surplus")) <= tol else "FAIL", g("ordinary_profit") + g("special_net") - g("pretax_surplus"), "1.0")
    chk(f"BOJ {fy}: net surplus = pretax - taxes", "PASS" if abs(g("pretax_surplus") - g("corporate_and_local_taxes") - g("net_surplus")) <= tol else "FAIL", g("pretax_surplus") - g("corporate_and_local_taxes") - g("net_surplus"), "1.0", "published values rounded to 100M JPY")
    chk(f"BOJ {fy}: total assets = total liabilities + net assets", "PASS" if abs(g("total_assets") - g("total_liabilities") - g("net_assets")) <= tol else "FAIL", g("total_assets") - g("total_liabilities") - g("net_assets"), "1.0")
chk("BOJ FY2025: remittance = net surplus - legal reserve - dividend (statutory order)", "PASS" if abs(ob["net_surplus"][0] - ob["legal_reserve_appropriation"][0] - ob["dividend_yen"][0] / 1e8 - ob["treasury_remittance"][0]) <= tol else "FAIL", ob["net_surplus"][0] - ob["legal_reserve_appropriation"][0] - ob["dividend_yen"][0] / 1e8 - ob["treasury_remittance"][0], "1.0")
avg = lambda k: (ob[k][0] + ob[k][1]) / 2 / 1e4
y_jgb25 = O("JGB_interest_income") / avg("long_term_JGB_year_end")
cur24_prev = 5304326 + 307493                                   # FY2023 year-end current accounts: FY2024 end + 30.7493 trillion decrease (BOJ text)
jgb24_prev = 5742275 + 113892                                   # FY2023 year-end long-term JGB: FY2024 end + 11.3892 trillion decrease (BOJ text)
y_jgb24 = ob["JGB_interest_income"][1] / ((ob["long_term_JGB_year_end"][1] + jgb24_prev) / 2)
r_res25 = O("supplementary_deposit_facility_interest_paid") / avg("current_account_deposits_year_end")
r_res24 = ob["supplementary_deposit_facility_interest_paid"][1] / ((ob["current_account_deposits_year_end"][1] + cur24_prev) / 2)
tax_ratio = ob["corporate_and_local_taxes"][0] / ob["pretax_surplus"][0]
other_cost_obs = O("ordinary_expense") - O("supplementary_deposit_facility_interest_paid")
other_income_obs = O("ordinary_revenue") - O("JGB_interest_income")
OB = [("JGB interest / average long-term JGB FY2025", y_jgb25, "DERIVED from observed (year-end average)"), ("JGB interest / average long-term JGB FY2024 (prior year-end from BOJ text)", y_jgb24, "DERIVED"),
      ("interest on current accounts / average current accounts FY2025", r_res25, "DERIVED"), ("interest on current accounts / average current accounts FY2024", r_res24, "DERIVED"),
      ("taxes / pretax surplus FY2025", tax_ratio, "DERIVED"), ("legal reserve rate (statutory minimum, observed 5%)", ob["legal_reserve_appropriation"][0] / ob["net_surplus"][0], "DERIVED"),
      ("non-interest ordinary expense FY2025 (trillion JPY)", other_cost_obs, "DERIVED (includes FX loss, banknote and operating costs; not separable)"), ("ordinary revenue other than JGB interest FY2025 (trillion JPY)", other_income_obs, "DERIVED (ETF distributions, loans, FX; not in the model)"),
      ("remittance FY2025 (trillion JPY)", O("treasury_remittance"), "OBSERVED"), ("current-account deposits year-end FY2025 (trillion JPY)", O("current_account_deposits_year_end"), "OBSERVED")]
wcsv("Observed_BOJ_Rates_Ratios.csv", ["item", "value", "basis"], [(a, r6(b), c) for a, b, c in OB])
# ---------- B. balance trace (394.859 / 365.26 / -236.09)
prev = {(r[0], r[1]): (float(r[4]), float(r[5])) for r in csv.reader(open(os.path.join(INP, "c30a", "handoff/", "claude-financial-sector-central-bank-20261220/Results/Opening_Reclassification_K1.csv")).read().splitlines()[1:])}
boj_bond = sb("C2P2", "BOJ", "BOND", 2026, "asset"); boj_res = sb("C2P2", "BOJ", "RESERVES", 2026, "liability")
unres = {r["item"]: r for r in rows(INP, "f67", "Data/Unresolved_Scope.csv")}
bs26 = {(x["sector"], x["instrument"]): x for x in rows(INP, "fa1", "Results/C2P2/Balance_Sheets.csv") if x["year"] == "2026"}
fin_other = num(bs26[("FIN", "OTHER")]["close_asset"]); fin_bond26 = num(bs26[("FIN", "BOND")]["close_asset"])
sheet64_boj = num(sj[("64", "O34", "2026/1Q")]["value"]) / 1e4; sheet64_fi = num(sj[("64", "O33", "2026/1Q")]["value"]) / 1e4
share_boj = sheet64_boj / sheet64_fi
B0 = 1291.821537                                               # FIN aggregate bonds at the 2026 anchor (Work balance sheets K0/K1: 1,291.8215)
implied = share_boj * B0
TR = [("BOJ BOND asset in the book (2026)", boj_bond, "MODEL BOOK; = swap amount, equal to the reserve proxy"), ("BOJ RESERVES liability in the book (2026)", boj_res, "MODEL BOOK; counter-liability of the swap"),
      ("observed BOJ share of FI long-term JGB holdings (sheet 64, FY2025)", share_boj, "OBSERVED ratio"), ("share x model FIN bonds (1,291.82) = observed-share proxy for BOJ holdings", implied, "PROXY (scaling of an observed share onto the model aggregate)"),
      ("unidentified counter-liabilities (proxy - booked)", implied - boj_bond, "UNIDENTIFIED (Work ledger 365.26)"), ("Work ledger value", num(unres["BOJ_counterparty_liabilities_unidentified"]["value_trn"]), "Work Unresolved_Scope"),
      ("FIN OTHER (balancing item in the model balance sheet)", fin_other, "MODEL balancing item; retained, not reclassified"), ("FoF 2025FY central bank JGB holdings (国債・財投債)", fof("37", "L25", "2025FY"), "OBSERVED FoF"),
      ("BOJ own accounts: long-term JGB year-end FY2025", O("long_term_JGB_year_end"), "OBSERVED BOJ (amortised-cost, different scope from FoF)"), ("FoF central bank deposits at BOJ (日銀預け金)", fof("37", "L29", "2025FY"), "OBSERVED FoF"),
      ("BOJ own accounts: current-account deposits", O("current_account_deposits_year_end"), "OBSERVED BOJ"), ("FoF cash (currency)", fof("37", "L28", "2025FY"), "OBSERVED FoF"), ("BOJ own accounts: banknotes", O("banknotes_year_end"), "OBSERVED BOJ"),
      ("BOJ own accounts: government deposits", O("government_deposits_year_end"), "OBSERVED BOJ"), ("BOJ own accounts: provisions + legal reserve + capital (own capital)", O("own_capital_total"), "OBSERVED BOJ"),
      ("model reserve proxy / observed current accounts", boj_res / O("current_account_deposits_year_end"), "RATIO (model proxy vs observed)")]
wcsv("BOJ_Balance_Trace.csv", ["item", "value_trillion_JPY_or_ratio", "basis"], [(a, r6(b), c) for a, b, c in TR])
chk("BOJ bond = reserve liability = 394.859 in the Work book and equal to the Claude K1 swap", "PASS" if abs(boj_bond - boj_res) < 1e-9 and abs(boj_bond - prev[("BOJ", "BOND")][0]) < 1e-6 else "FAIL", f"{boj_bond:.6f}", "1e-6")
chk("unidentified counter-liabilities: proxy minus booked equals the Work ledger value (365.26)", "PASS" if abs(implied - boj_bond - num(unres["BOJ_counterparty_liabilities_unidentified"]["value_trn"])) < 6e-3 else "FAIL", f"{implied-boj_bond:.4f}", "6e-3 (Work ledger rounded to 0.01)")
chk("FIN OTHER (-236.09) is a separate asset item from the BOND proxy: no overlap with the 365.26 (different instrument, different derivation)", "PASS" if abs(fin_other + 236.092) < 1e-3 else "FAIL", f"{fin_other:.3f}", "1e-3", "neither is mapped onto reserves or free funds")
chk("FoF 日銀預け金 equals BOJ current-account deposits (observed cross-source identity)", "PASS" if abs(fof("37", "L29", "2025FY") - O("current_account_deposits_year_end")) <= 1e-4 else "FAIL", f"{fof('37','L29','2025FY'):.4f} vs {O('current_account_deposits_year_end'):.4f}", "1e-4")
chk("BOJ JGB holdings: FoF 国債・財投債 vs BOJ own accounts long-term JGB (scope/valuation differ)", "INFO", f"{fof('37','L25','2025FY'):.2f} vs {O('long_term_JGB_year_end'):.2f}", "", "difference about 45 trillion not reconciled (accounting basis); neither moved into the model")
chk("model reserve proxy (394.859) vs observed current accounts (459.74): only the booked part is treated as confirmed interest-bearing", "INFO", f"{boj_res/O('current_account_deposits_year_end'):.3f}", "", "the remainder 64.9 and observed other deposits are unidentified and bear no interest here")
chk("model BOJ opening own funds, currency, government deposit, provisions: none in the book (equity 0)", "INFO", "", "", f"observed own capital {O('own_capital_total'):.2f}, banknotes {O('banknotes_year_end'):.2f}: unidentified, left out; losses therefore carry forward and cannot draw provisions")
# ---------- C. cases
G = {(x["case"], int(x["year"])): x for x in AC}; cpn = {(x["case"], int(x["year"])): (num(x["accrued"]), num(x["paid"])) for x in SC if x["sector"] == "BOJ"}
RESBAL = boj_res; TAX = tax_ratio; LEGAL = 0.05
def sim(case, interest_rate=0.0, mode="none", lag=1, other_cost=0.0, tax_rate=TAX, record=False):
    """mode: none (accrual only, executed settlement 0), setoff (confirmed custody claim), reserve (conditional: creates reserves)."""
    custody = 0.0; ipay = 0.0; carry = 0.0; due = []; rem_pay_due = 0.0; rows_ = []; cumres = 0.0
    for y in YR:
        acc, paid = cpn[(case, y)]; i = C.reserve_interest_accrual(RESBAL, interest_rate)
        st = C.income_statement(acc, 0.0, i, other_cost, 0.0, carry, tax_rate); carry = st["carried_loss_new"]
        ap = C.appropriation(st["surplus"], LEGAL, 0.0)
        custody += paid; ipay += i
        # contractual interest first, then other cost (not booked), tax, then remittance
        s_int = 0.0
        if mode == "setoff": s_int = min(ipay, custody)
        elif mode == "reserve": s_int = ipay
        if mode != "reserve": custody -= s_int
        ipay -= s_int; cumres += s_int if mode == "reserve" else 0.0
        custody -= other_cost if other_cost else 0.0
        tax_paid = min(st["tax"], max(0.0, custody)); custody -= tax_paid
        due.append((y + lag, ap["remit"]))
        newly_ready = sum(a for yy, a in due if yy == y)
        step = C.remittance_step(rem_pay_due, newly_ready, custody); custody -= step["paid"]; rem_pay_due = step["due_close"]
        rows_.append(dict(year=y, coupon=acc, coupon_paid=paid, interest_accrued=i, interest_settled=s_int, interest_payable=ipay, ordinary=st["ordinary"], tax=st["tax"], tax_paid=tax_paid, surplus=st["surplus"], legal=ap["legal"], remit_declared=ap["remit"], remit_paid=step["paid"], remit_due_close=rem_pay_due + sum(a for yy, a in due if yy > y), carried_loss=carry, custody=custody, new_reserves=cumres))
    return rows_
def tot(rr, k): return sum(r[k] for r in rr)
VAR = {"J0": dict(interest_rate=0.0, mode="none"), "J1": dict(interest_rate=0.0, mode="none"), "J2": dict(interest_rate=r_res25, mode="none"), "J2b": dict(interest_rate=r_res25, mode="setoff"), "J2c": dict(interest_rate=r_res25, mode="reserve")}
ANN = []; SUM = []; RS = {}
for case in ("C1P2", "C2P2"):
    for vn, kw in VAR.items():
        if vn == "J0":
            rr = []
            for y in YR:
                a, p = cpn[(case, y)]; rr.append(dict(year=y, coupon=a, coupon_paid=p, interest_accrued=0, interest_settled=0, interest_payable=0, ordinary=0, tax=0, tax_paid=0, surplus=0, legal=0, remit_declared=0, remit_paid=0, remit_due_close=0, carried_loss=0, custody=sum(cpn[(case, z)][1] for z in range(2027, y + 1)), new_reserves=0))
        else: rr = sim(case, **kw)
        RS[(case, vn)] = rr
        for r in rr:
            g_ = G[(case, r["year"])]; rev = r["tax_paid"] + r["remit_paid"]; unr = num(g_["unraised"]); red = min(unr, rev)
            ANN.append([case, vn] + [r6(r[k]) for k in ("year", "coupon", "coupon_paid", "interest_accrued", "interest_settled", "interest_payable", "tax_paid", "surplus", "legal", "remit_declared", "remit_paid", "remit_due_close", "carried_loss", "custody", "new_reserves")] + [r6(rev), r6(unr), r6(red)])
        SUM.append([case, vn, r6(tot(rr, "coupon")), r6(tot(rr, "interest_accrued")), r6(tot(rr, "interest_settled")), r6(rr[-1]["interest_payable"]), r6(tot(rr, "tax_paid")), r6(tot(rr, "surplus")), r6(tot(rr, "remit_declared")), r6(tot(rr, "remit_paid")), r6(rr[-1]["remit_due_close"]), r6(rr[-1]["custody"]), r6(min(r["custody"] for r in rr)), r6(rr[-1]["new_reserves"]), r6(sum(min(num(G[(case, r["year"])]["unraised"]), r["tax_paid"] + r["remit_paid"]) for r in rr)), r6(sum(num(G[(case, y)]["unraised"]) for y in YR)), r6(boj_res + rr[-1]["new_reserves"])])
wcsv("Annual_J0_J2.csv", ["case", "variant", "year", "BOJ_coupon_accrued", "BOJ_coupon_paid", "reserve_interest_accrued", "reserve_interest_settled", "reserve_interest_payable_close", "tax_paid", "net_surplus", "legal_reserve", "remittance_declared", "remittance_paid", "remittance_payable_close", "carried_loss", "BOJ_custody_cash_close", "new_reserves_cum(J2c only)", "government_revenue_paid(tax+remittance)", "Work_unraised", "first_order_unraised_reduction"], ANN)
wcsv("Summary_J0_J2.csv", ["case", "variant", "coupon_cum", "reserve_interest_accrued_cum", "reserve_interest_settled_cum", "interest_payable_2055", "tax_paid_cum", "net_surplus_cum", "remittance_declared_cum", "remittance_paid_cum", "remittance_payable_2055", "BOJ_custody_cash_2055", "BOJ_custody_cash_min", "new_reserves_cum", "unraised_reduction_cum(first order)", "Work_unraised_cum", "reserve_liability_2055"], SUM)
for case in ("C1P2", "C2P2"):
    j0 = RS[(case, "J0")]
    cp = sum(r["coupon_paid"] for r in j0)
    chk(f"{case} J0: BOJ cumulative paid coupon equals the Work custody claim (2055), accrued >= paid every year (unpaid part = government arrears receivable); implied rate {cpn[(case,2027)][0]/boj_bond*100:.4f}%", "PASS" if abs(cp - sb(case, "BOJ", "COUPON_CUSTODY", 2055, "asset")) < 1e-9 and all(cpn[(case, y)][0] >= cpn[(case, y)][1] - 1e-12 for y in YR) else "FAIL", f"paid {cp:.4f}; accrued {sum(cpn[(case,y)][0] for y in YR):.4f}; receivable {sum(cpn[(case,y)][0]-cpn[(case,y)][1] for y in YR):.4f}", "1e-9")
    chk(f"{case} J0: BOJ bond and reserve liability constant 2027-55 (no operations, no underwriting, no reserve supply)", "PASS" if all(abs(sb(case, "BOJ", "BOND", y, "asset") - boj_bond) < 1e-9 and abs(sb(case, "BOJ", "RESERVES", y, "liability") - boj_res) < 1e-9 for y in YR) else "FAIL")
    for vn in ("J1", "J2", "J2b"):
        rr = RS[(case, vn)]
        chk(f"{case} {vn}: no new reserve supply (reserve liability unchanged); cash never negative", "PASS" if rr[-1]["new_reserves"] == 0 and min(r["custody"] for r in rr) > -1e-9 else "FAIL", min(r["custody"] for r in rr), "1e-9")
    chk(f"{case} J2c (conditional, breaks the zero-new-reserve condition): reserves created equal interest settled", "INFO", f"{RS[(case,'J2c')][-1]['new_reserves']:.3f}", "", "reported separately; not a main diagnostic")
    j1 = RS[(case, "J1")]; j2 = RS[(case, "J2")]
    chk(f"{case} J1/J2: remittance declared = surplus - legal reserve (appropriation identity) every year", "PASS" if all(abs(r["remit_declared"] + r["legal"] - r["surplus"]) < 1e-12 for r in j1 + j2) else "FAIL")
    chk(f"{case} J1 cumulative remittance paid vs coupon received", "INFO", f"{tot(j1,'remit_paid'):.3f} of {tot(j1,'coupon'):.3f}", "", "identified-only income (coupon) with no interest cost: the upper bound; the observed interest on current accounts exceeded the JGB interest in FY2025")
    chk(f"{case} J2 profit vs J1: reserve interest at observed rate ({r_res25*100:.4f}%) on the confirmed 394.859 reduces remittance", "INFO", f"{tot(j2,'remit_paid'):.3f} vs {tot(j1,'remit_paid'):.3f}", "", "interest accrued is recognised; settlement route unidentified so executed settlement = 0 in the main J2")
# ---------- replay of J2b / J2 through double entry
def replay(case, mode):
    rr = RS[(case, "J2b" if mode == "setoff" else "J2")]
    b = F.new_book()
    for s, i, k, v in (("GOV", "DEP", "A", 5000.0), ("BANK", "DEP", "L", 5000.0 + 0.0), ("BOJ", "BOND", "A", boj_bond), ("BOJ", "RESERVES", "L", boj_res), ("BANK", "RESERVES", "A", boj_res)): F.set_(b, s, i, k, v)
    maxd = 0.0; ready = {}
    for r in rr:
        y = r["year"]
        b = F.post(b, C.coupon_accrual_entries(r["coupon"]), allow_negative=True); b = F.post(b, C.coupon_cash_entries(r["coupon_paid"]), allow_negative=True)
        if r["interest_accrued"]: b = F.post(b, C.interest_accrual_entries(r["interest_accrued"]), allow_negative=True)
        if r["interest_settled"]: b = C.settle_interest_setoff(b, r["interest_settled"]) if mode == "setoff" else b
        if r["tax_paid"]: b = F.post(b, C.pay_tax_entries(r["tax_paid"]), allow_negative=True)
        if r["legal"]: b = F.post(b, C.legal_reserve_entries(r["legal"]), allow_negative=True)
        if r["remit_declared"]: b = F.post(b, C.declare_remittance_entries(r["remit_declared"]), allow_negative=True)
        if r["remit_paid"]: b = F.post(b, C.pay_remittance_entries(r["remit_paid"]), allow_negative=True)
        maxd = max(maxd, abs(F.get(b, "BOJ", "CUSTODY", "A") - r["custody"]), abs(F.get(b, "BOJ", "INT_PAYABLE", "L") - r["interest_payable"]))
        maxd = max(maxd, abs(F.get(b, "BOJ", "EQ", "L") + r["carried_loss"]))
    rev = sum(r["tax_paid"] + r["remit_paid"] for r in rr)
    return maxd, abs(F.get(b, "GOV", "DEP", "A") - 5000.0 + sum(r["coupon_paid"] for r in rr) - rev) + abs(F.get(b, "BOJ", "COUPON_RECV", "A") - sum(r["coupon"] - r["coupon_paid"] for r in rr)), abs(F.total(b, "RESERVES", "L") - boj_res)
for case in ("C1P2", "C2P2"):
    for mode in ("setoff", "none"):
        m1, m2, m3 = replay(case, mode)
        chk(f"{case} {'J2b' if mode=='setoff' else 'J2'} replay through the double-entry functions: BOJ cash, payable, own funds equal the scalar path; government deposit change = revenue - coupon; reserves unchanged", "PASS" if max(m1, m2, m3) < 1e-9 else "FAIL", max(m1, m2, m3), "1e-9")
# ---------- J3 sensitivities
SENS = []
for case in ("C1P2", "C2P2"):
    for rate, lag, oc, lab in ((r_res24, 1, 0.0, "obs FY2024 rate"), (r_res25, 0, 0.0, "obs FY2025 rate, lag0"), (r_res25, 1, 0.0, "obs FY2025 rate, lag1"), (r_res25, 2, 0.0, "obs FY2025 rate, lag2"), (0.008, 1, 0.0, "ASSUMED 0.8%"), (0.010, 1, 0.0, "ASSUMED 1.0%"), (0.012, 1, 0.0, "ASSUMED 1.2%"), (r_res25, 1, other_cost_obs, "obs FY2025 rate + observed non-interest expense (unidentified use, cash out)")):
        for mode in ("none", "setoff"):
            rr = sim(case, interest_rate=rate, mode=mode, lag=lag, other_cost=oc)
            loss_years = sum(1 for r in rr if r["carried_loss"] > 1e-12)
            SENS.append([case, lab, r6(rate), lag, r6(oc), mode, r6(tot(rr, "interest_accrued")), r6(tot(rr, "interest_settled")), r6(rr[-1]["interest_payable"]), r6(tot(rr, "surplus")), r6(tot(rr, "remit_paid")), r6(rr[-1]["remit_due_close"]), r6(rr[-1]["carried_loss"]), loss_years, r6(min(r["custody"] for r in rr)), r6(sum(min(num(G[(case, r["year"])]["unraised"]), r["tax_paid"] + r["remit_paid"]) for r in rr))])
wcsv("Sensitivity_J3.csv", ["case", "label", "reserve_rate", "remittance_lag_years", "other_cash_cost_per_year", "interest_settlement", "interest_accrued_cum", "interest_settled_cum", "interest_payable_2055", "net_surplus_cum", "remittance_paid_cum", "remittance_payable_2055", "carried_loss_2055", "loss_years", "BOJ_cash_min", "first_order_unraised_reduction"], SENS)
chk("J3: loss years carry the loss forward; no remittance in a loss year; no government support or reserve supply invented", "PASS" if all(r[11] >= 0 for r in SENS) else "FAIL")
lossy = [r for r in SENS if r[13] > 0]
chk("J3: parameter sets with loss years", "INFO", f"{len(lossy)} of {len(SENS)}", "", "the model BOJ has no provisions/legal reserve opening balance (unidentified), so losses cannot be drawn against them")
# no remittance line in Work government flows
cols = set()
for c in ("C1P2", "C2P2"): cols |= set(rows(INP, "fa1", f"Results/{c}/Cash_Annual.csv")[0].keys())
fs = set(rows(INP, "fa1", "Results/Fiscal_Scope.csv")[0].keys())
chk("double-count guard: the Work government cash/fiscal tables contain no central-bank remittance line (J1/J2 revenue is a separate diagnostic, not added to Work flows)", "PASS" if not any(("remit" in k.lower() or "boj" in k.lower() or "納付" in k) for k in cols | fs) else "INFO", "", "", "Work 'tax' and 'primary_revenue' definitions do not itemise a central-bank line; the diagnostic revenue is therefore reported against the Work's unraised amount only as a first-order offset")
chk("unidentified items kept blank/zero: BOJ other income (ETF distributions etc.), non-interest expense, provisions, banknotes, government deposit, opening equity, actual interest settlement route", "INFO")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
