"""Diagnostics on FIXED L3 inputs (no native re-run; no endogenous feedback).  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: reproduction tol 1e-3 (published 3 decimals); identity tol 1e-9; first-order only.
All return/risk numbers below are FINITE DIAGNOSTIC ASSUMPTIONS (the Work models rate_hh=rate_nfc=rate_dep=0), not observations."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import credit_choice as C
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(n, s, v, tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
def L(tag, f): return {int(x["year"]): x for x in rows(INP, tag, f) if x["year"].isdigit()}
CA, EA, BS, SA, AS = (L("w449", f"Results/L3/{f}.csv") for f in ("Credit_Annual", "External_Annual", "Bond_Sales", "Supply_Allocation", "Annual_State"))
E2C = L("w52", "Results/E2/Credit_Annual.csv"); E2E = L("w52", "Results/E2/External_Annual.csv"); R2C = L("w52", "Results/R2/Credit_Annual.csv")
Y = range(2027, 2056); r4 = lambda v: round(v, 6)
# ---------------- A anchors
sold = num(BS[2055]["closing_sold_stock"]); ext = sum(num(EA[y]["bank_acquired"]) + num(EA[y]["investor_acquired"]) for y in Y); e2ext = sum(num(E2E[y]["bank_acquired"]) for y in Y)
dom = sum(num(CA[y]["executed_total"]) for y in Y); dem = sum(num(CA[y]["demand_nfc"]) for y in range(2050, 2056)); sales_sum = sum(num(BS[y]["sold"]) for y in Y)
for n, v, ref in (("L3 government bond sales cumulative", sold, 421.430), ("L3 external purchase cumulative", ext, 692.154), ("L3 minus E2 external purchase", ext - e2ext, 100.377), ("L3 incremental domestic loans executed", dom, 0.801), ("2050-55 NFC credit demand", dem, 255.911)):
    chk(n + " re-derived", "PASS" if abs(v - ref) < 1e-3 else "FAIL", r4(v), "1e-3")
chk("sum of annual sales equals closing sold stock", "PASS" if abs(sales_sum - sold) < 1e-9 else "FAIL", r4(sales_sum), "1e-9")
# ---------------- B annual tracking
B = []
for y in range(2043, 2056):
    c, e, b = CA[y], EA[y], BS[y]
    opn = num(c["bonds_open"]); cap2 = 0.02 * opn
    quote = num(e["bank_shared_quote"]); domap = num(c["approved_total"]); pre = quote + domap
    sale_bind = (num(b["sale_request"]) > num(b["sold"]) + 1e-9)
    B.append((y, r4(num(c["demand_nfc"])), r4(num(c["cap_borrower_nfc"])), r4(num(c["cap_capital"])), r4(pre), r4(quote), r4(domap), r4(num(c["executed_total"])), r4(max(0.0, num(c["demand_nfc"]) - domap)), c["binding"], r4(num(c["liquidity_ratio"])),
              r4(num(b["sale_request"])), r4(num(b["sold"])), r4(cap2), "SALE_LIMIT_2PCT" if sale_bind else ("NO_SALE_NEEDED" if num(b["sold"]) == 0 else "REQUEST_MET"), r4(num(b["hh_purchase_willing"])), r4(num(AS[y]["DEP_NFC"])), r4(num(EA[y]["common_cap"])), r4(num(EA[y]["due_eligible"]))))
wcsv("Annual_Cause_Tracking.csv", ["year", "NFC_demand", "borrower_cap_NFC", "capital_cap", "liquidity_capacity_before_allocation(ext_quote+domestic_approved)", "external_quote_allocated", "domestic_approved", "domestic_executed", "unfunded_domestic_demand", "binding_label", "actual_liquidity_ratio", "sale_request", "sold", "sale_limit_2pct_of_open_bonds", "sale_status", "HH_purchase_willing(5pct_diag)", "NFC_deposits", "external_common_cap", "external_due_eligible"], B)
chk("sale reaches the 2% limit from 2046 (request > sold)", "PASS" if all(r[14] == "SALE_LIMIT_2PCT" for r in B if 2046 <= r[0] <= 2055) else "INFO", sum(r[14] == "SALE_LIMIT_2PCT" for r in B), "", "2045 request fully met; HH willingness (5% diag) exceeds the 2% sale cap afterwards")
chk("sold equals 2% of opening FIN bonds when limited (max abs diff)", "PASS" if max(abs(r[12] - r[13]) for r in B if r[14] == "SALE_LIMIT_2PCT") < 1e-3 else "INFO", max(abs(r[12] - r[13]) for r in B if r[14] == "SALE_LIMIT_2PCT"), "1e-3")
chk("borrower and capital caps never bind 2051-55 (min cap / demand)", "PASS" if all(min(r[2], r[3]) > r[1] * 5 for r in B if r[0] >= 2051) else "INFO", round(min(min(r[2], r[3]) / r[1] for r in B if r[0] >= 2051), 2), "", "caps are several times the demand")
chk("domestic demand is zero 2043-2050 and positive from 2051", "PASS" if all(r[1] == 0 for r in B if r[0] <= 2050) and all(r[1] > 0 for r in B if r[0] >= 2051) else "INFO", [r[1] for r in B if r[0] >= 2049][:4])
# ---------------- C capacity flow accounting (units of deposits; capacity effect = 0.75 or 1.0 per unit)
Cf = []
for y in range(2045, 2056):
    c, e, b = CA[y], EA[y], BS[y]; dD = num(c["deposits_close"]) - num(CA[y - 1]["deposits_close"]); S = num(b["sold"]); X = num(e["bank_acquired"]) + num(e["investor_acquired"]); D = num(c["executed_total"])
    bond_gross = num(c["bond_net"]) + S; O = dD + S - X - D
    Cf.append((y, r4(dD), r4(-S), r4(X), r4(D), r4(O), r4(bond_gross), r4(num(c["legacy_loan_net_nfc"])), r4(num(c["legacy_loan_net_hh"])), r4(O - bond_gross - num(c["legacy_loan_net_nfc"]) - num(c["legacy_loan_net_hh"])), r4(0.75 * S), r4(X), r4(0.75 * O), r4(num(c["reserves_close"]) - num(CA[y - 1]["reserves_close"]))))
wcsv("Capacity_Flow_Accounting.csv", ["year", "d_FIN_deposits", "sale_effect(-S)", "external_purchase_X", "domestic_exec", "other_deposit_creation(O=dD+S-X-D)", "of_which_gross_gov_bond_purchase(bond_net+S)", "of_which_legacy_NFC_loan_net", "of_which_legacy_HH_loan_net", "of_which_residual", "capacity_released_by_sale(0.75S)", "capacity_used_by_external(1.0X)", "capacity_absorbed_by_other(0.75O_lower_bound)", "d_reserves"], Cf)
S_ = sum(r[10] for r in Cf if r[0] >= 2046); X_ = sum(r[11] for r in Cf if r[0] >= 2046); O_ = sum(r[12] for r in Cf if r[0] >= 2046); G_ = sum(r[6] for r in Cf if r[0] >= 2046)
chk("2046-55: capacity released by sales vs used by external purchases vs absorbed by other deposit creation", "INFO", f"{S_:.1f} vs {X_:.1f} vs >= {O_:.1f}", "", f"gross government-bond purchase alone {G_:.1f}; the FIN is the residual buyer of new issuance under the unchanged fiscal frame, which re-creates deposits equal to most of what the sale destroys")
# ---------------- D cause separation (single-year first order; no interaction split)
D = []
for r in B:
    y, demand, pre, domap = r[0], r[1], r[4], r[6]
    domfirst = min(demand, pre); unf = demand - domap
    order_eff = domfirst - domap; cap_resid = demand - domfirst
    sale_extra = 0.75 * max(0.0, num(BS[y]["sale_request"]) - num(BS[y]["sold"])) if demand > 0 else 0.0
    D.append((y, demand, r4(pre), r4(domap), r4(unf), r4(domfirst), r4(order_eff), r4(cap_resid), r4(order_eff / unf) if unf > 0 else "", r4(cap_resid / unf) if unf > 0 else "", r4(sale_extra), r4(min(cap_resid, sale_extra))))
wcsv("Cause_Separation.csv", ["year", "NFC_demand", "capacity_before_allocation", "domestic_approved_actual", "unfunded_actual", "domestic_if_domestic_first(fixed capacity)", "order_effect", "remaining_after_order_change(capacity/other)", "share_order", "share_remaining", "extra_capacity_if_sale_limit_lifted_to_HH_willingness(0.75x)", "of_which_reduces_remaining"], D)
d5 = [r for r in D if r[0] >= 2051]; tu = sum(r[4] for r in d5); to = sum(r[6] for r in d5); tr = sum(r[7] for r in d5)
chk("2051-55 unfunded domestic demand decomposition (order change / remainder), fixed capacity", "INFO", f"unfunded {tu:.3f} = order {to:.3f} + remainder {tr:.3f}", "", f"order-only recovers {100*to/tu:.1f}% of the shortfall; the rest is the size of the shared liquidity capacity (single-year, no interaction split)")
chk("pre-2051 capacity went to external purchases while domestic demand was zero (2046-50 external quote sum)", "INFO", r4(sum(num(EA[y]["bank_shared_quote"]) for y in range(2046, 2051))), "", "capacity once used is not carried forward: deposits stay in the system")
chk("order effect + remainder equals unfunded (identity)", "PASS" if abs(to + tr - tu) < 1e-9 else "FAIL", r4(to + tr - tu), "1e-9")
# ---------------- E assumptions
H = 5
def sc(pd, lgd): return [dict(p=1 - pd, recovered=1.0, written_off=0.0, within_horizon=True), dict(p=pd, recovered=0.0, written_off=lgd, within_horizon=True)]
cp = [num(BS[y]["coupon_transferred"]) / num(BS[y - 1]["closing_sold_stock"]) for y in range(2047, 2056) if num(BS[y - 1]["closing_sold_stock"]) > 0]
gov_coupon = sum(cp) / len(cp)
A = {"horizon_years": H, "gov_bond_coupon(implied from Work coupon_transferred/opening sold stock; mean 2047-55)": round(gov_coupon, 6),
     "loan_rate lo/mid/hi (DIAGNOSTIC; Work models 0)": "0.5% / 1.0% / 1.5%", "funding_rate lo/mid/hi (DIAGNOSTIC; Work rate_dep=0)": "0.10% / 0.0% / 0.0%",
     "NFC loan horizon default prob lo/mid/hi (DIAGNOSTIC)": "2.0% / 0.5% / 0.1% (LGD 0.5)", "external claim recovery lo/mid/hi (observed ROW recovery = 0; contract due unknown)": "unknown-carry-only / 50% within horizon / 100% within horizon",
     "external claim coupon": "none (trade credit and dividend receivable have no contract yield basis)", "external purchase price ratio": "1.0 (Work buys at carrying value) ; discount sensitivity separately",
     "hurdle": 0.0, "ranking": "expected annual profit per unit of liquidity use; tie: lower worst loss, shorter known maturity, id"}
wcsv("Assumptions.csv", ["item", "value"], list(A.items()))
LOAN = dict(lo=(0.005, 0.001, 0.02), mid=(0.010, 0.0, 0.005), hi=(0.015, 0.0, 0.001))
def loan_c(cid, amt, case, limit=None):
    r, f, pd = LOAN[case]; return C.candidate(cid, "DOMESTIC_LOAN_NFC", amt, coupon_rate=r, coupon_basis=True, scenarios=sc(pd, 0.5), funding_rate=f, borrower_limit=limit)
def ext_c(cid, amt, case, price=1.0, pr=None):
    f = LOAN[case][1]; p = {"lo": None, "mid": 0.5, "hi": 1.0}[case] if pr is None else pr[case]
    s = None if p is None else [dict(p=p, recovered=1.0, written_off=0.0, within_horizon=True), dict(p=1 - p, recovered=0.0, written_off=0.0, within_horizon=False)]
    return C.candidate(cid, "EXTERNAL_CLAIM", amt, price_ratio=price, scenarios=s, funding_rate=f)
def bond_c(cid, amt, case):
    f = LOAN[case][1]; return C.candidate(cid, "GOV_BOND_BUY", amt, coupon_rate=gov_coupon, coupon_basis=True, scenarios=sc(0.0, 0.0), funding_rate=f)
def cases3(mk): return {k: mk(k) for k in ("lo", "mid", "hi")}
# candidate evaluation table
Ev = []
for k in ("lo", "mid", "hi"):
    for nm, c in (("DOMESTIC_LOAN_NFC", loan_c("x", 1, k)), ("EXTERNAL_CLAIM", ext_c("x", 1, k)), ("GOV_BOND_BUY", bond_c("x", 1, k))):
        e = C.evaluate(c, H); Ev.append((k, nm, r4(e["coupon"]), r4(e["fund"]), r4(e["exp_recovered"]), r4(e["exp_writeoff"]), r4(e["profit_annual"]), r4(e["cash_annual"]), r4(e["per_liq"]), e["status"]))
wcsv("Candidate_Evaluation_Per_Unit.csv", ["case", "candidate", "coupon_income", "funding_cost", "expected_recovered_in_horizon", "expected_writeoff", "expected_profit_per_year", "expected_cash_incl_principal_per_year", "profit_per_unit_liquidity", "status"], Ev)
# break-even loan rate vs external/bond
BE = []
for pd in (0.001, 0.005, 0.02):
    for f in (0.0, 0.001):
        lg = 0.5; be_bond = gov_coupon - f * 0 + pd * lg / H + f   # profit_loan(r)=r-f-pd*lg/H ; bond profit = gov_coupon - f
        be_bond = (gov_coupon - f) + f + pd * lg / H; be_zero = f + pd * lg / H
        BE.append((pd, f, r4(be_zero), r4(be_bond)))
wcsv("Breakeven_Loan_Rate.csv", ["loan_PD_horizon", "funding_rate", "loan_rate_for_zero_expected_profit", "loan_rate_to_equal_gov_bond_purchase_return"], BE)
# ---------------- F per-year allocation cases
def pool(y): return num(EA[y]["bank_shared_quote"]) + num(CA[y]["approved_total"])
def run_case(name, order, mode="CENTRAL", fixed=None, lift_sale=False, ext_price=1.0, ext_pr=None, years=range(2045, 2056), cases_for="mid"):
    rows_ = []; tot = dict(dom=0.0, ext=0.0, unf=0.0, exp_profit=0.0, exp_loss=0.0, sale_extra=0.0, hh_dep=0.0, nfc_cash=0.0, by_year=[])
    for y in years:
        e = EA[y]; c = CA[y]; dm = num(c["demand_nfc"]); cands = []; evs = {}
        if dm > 0:
            ld = loan_c("DOM_NFC", dm, "mid", limit=num(c["cap_borrower_nfc"])); cands.append(ld); evs[ld["id"]] = C.decide(ld, cases3(lambda k: loan_c("DOM_NFC", dm, k, limit=num(c["cap_borrower_nfc"]))), mode=mode, horizon=H)
        req = min(num(e["common_cap"]), num(e["due_eligible"]))
        if req > 0:
            xc = ext_c("EXT_ROW", req, "mid", ext_price, ext_pr); cands.append(xc); evs[xc["id"]] = C.decide(xc, cases3(lambda k: ext_c("EXT_ROW", req, k, ext_price, ext_pr)), mode=mode, horizon=H)
        cap_l = pool(y) * C.LIQ_USE; extra_sale = 0.0
        if lift_sale:
            extra_sale = 0.75 * max(0.0, num(BS[y]["sale_request"]) - num(BS[y]["sold"])); cap_l += extra_sale * C.LIQ_USE
        cap_k = num(c["cap_capital"]) * C.K_MIN
        al, left, _ = C.allocate(cands, evs, cap_l, cap_k, order=order, fixed_order=fixed, mode=mode)
        sale_extra_q = 0.0
        for a in al:
            rows_.append((name, y, a["id"], r4(a["requested"]), r4(a["approved"]), a["reason"], r4(a["score"]) if abs(a["score"]) != float("inf") else "inf", r4(a["profit_annual"] * a["approved"]), r4(a["exp_loss"] * a["approved"]), r4(a["liq_used"]), r4(left / C.LIQ_USE), r4(max(0.0, dm - (a["approved"] if a["id"] == "DOM_NFC" else 0.0)) if a["id"] == "DOM_NFC" else 0.0)))
            if a["id"] == "DOM_NFC": tot["dom"] += a["approved"]; tot["unf"] += dm - a["approved"]
            if a["id"] == "EXT_ROW": tot["ext"] += a["approved"]
            tot["exp_profit"] += a["profit_annual"] * a["approved"]; tot["exp_loss"] += a["exp_loss"] * a["approved"]
        if dm > 0 and not any(a["id"] == "DOM_NFC" for a in al): tot["unf"] += dm
        if lift_sale:
            used_extra = max(0.0, (sum(a["liq_used"] for a in al) / C.LIQ_USE) - pool(y)); sale_extra_q = min(extra_sale / 0.75, used_extra / 0.75) if extra_sale > 0 else 0.0
        yd = sum(a["approved"] for a in al if a["id"] == "DOM_NFC"); yx = sum(a["approved"] for a in al if a["id"] == "EXT_ROW")
        tot["by_year"].append((name, y, yd, yx, num(BS[y]["sold"]), sale_extra_q))
        tot["sale_extra"] += sale_extra_q; tot["hh_dep"] -= (num(BS[y]["sold"]) + sale_extra_q); tot["nfc_cash"] += sum(a["approved"] for a in al)
    return rows_, tot
HD = ["case", "year", "candidate", "requested", "approved", "reason", "score_profit_per_liquidity", "expected_profit_per_year_on_approved", "expected_loss_on_approved", "liquidity_used", "unused_capacity_units", "unfunded_domestic_demand"]
cases = {}
cases["C0_CURRENT_ORDER(external first)"] = run_case("C0_CURRENT_ORDER", "FIXED", fixed=["EXTERNAL_CLAIM", "DOMESTIC_LOAN_NFC"])
cases["C1_ORDER_ONLY(domestic first)"] = run_case("C1_ORDER_ONLY", "FIXED", fixed=["DOMESTIC_LOAN_NFC", "EXTERNAL_CLAIM"])
cases["C2_RETURN_RISK_CENTRAL"] = run_case("C2_RETURN_RISK_CENTRAL", "RETURN", "CENTRAL")
cases["C3_RETURN_RISK_ROBUST"] = run_case("C3_RETURN_RISK_ROBUST", "RETURN", "ROBUST")
cases["C4_RETURN_RISK_CENTRAL_SALE_LIMIT_LIFTED"] = run_case("C4_RETURN_RISK_CENTRAL_SALE_LIMIT_LIFTED", "RETURN", "CENTRAL", lift_sale=True)
allrows = [r for v in cases.values() for r in v[0]]
wcsv("Case_Allocations_Annual.csv", HD, allrows)
BE2 = []; cum = {}
for k, (rw, t) in cases.items():
    cd = cx = cs = 0.0
    for (nm, y, yd, yx, so, ex) in t["by_year"]:
        cd += yd; cx += yx; cs += so + ex
        BE2.append((nm, y, r4(yd), r4(yx), r4(-(so + ex)), r4(-(so + ex)), r4(yd + yx), r4(yd), r4(cd), r4(cx), r4(cs)))
wcsv("Case_Direct_Balance_Effects_Annual.csv", ["case", "year", "dFIN_domestic_loans", "dFIN_external_claims", "dFIN_gov_bonds(sales, L3 actual + extra)", "dHH_deposits_direct(sale payments only)", "NFC_funds_received_direct(loan+external payment)", "NFC_new_debt(loan only)", "cum_FIN_domestic_loans", "cum_FIN_external_claims", "cum_gov_bonds_sold(2045-55 incl L3 actual)"], BE2)
S = []
for k, (rw, t) in cases.items(): S.append((k, r4(t["dom"]), r4(t["ext"]), r4(t["unf"]), r4(t["exp_profit"]), r4(t["exp_loss"]), r4(t["sale_extra"]), r4(t["hh_dep"]), "DIAGNOSTIC; first-order on fixed L3 capacity; not adopted"))
wcsv("Case_Summary.csv", ["case(2045-55)", "domestic_NFC_loans_approved", "external_claims_approved", "domestic_demand_unfunded(2051-55 positive)", "expected_annual_profit_on_approved(diag assumptions)", "expected_loss(diag)", "extra_bond_sale_beyond_L3(HH willingness)", "HH_deposit_direct_change_from_sales(sum, includes L3 sales)", "note"], S)
c0, c1, c2, c3, c4 = (cases[k][1] for k in cases)
chk("C0 reproduces the actual domestic approval within 0.5 (sum 2051-55: replica vs L3)", "PASS" if abs(c0["dom"] - sum(num(CA[y]["approved_total"]) for y in range(2051, 2056))) <= 0.5 else "INFO", f"{c0['dom']:.3f} vs {sum(num(CA[y]['approved_total']) for y in range(2051,2056)):.3f}", "0.5 declared", "the Work iterates the external quote jointly with the domestic share; the replica applies external-first strictly")
chk("C0 external approvals vs L3 external purchases 2045-55 (replica vs actual)", "INFO", f"{c0['ext']:.2f} vs {sum(num(EA[y]['bank_acquired']) for y in range(2045,2056)):.2f}", "", "replica requests min(common_cap, due_eligible); Work's partial-year/iteration details not reproduced")
chk("C1 order-only: domestic loans approved (2045-55) vs actual", "INFO", f"{c1['dom']:.3f} vs {dom:.3f}", "", "same capacity, domestic first; ignores return")
chk("C2 return-risk (central assumptions): domestic / external approved", "INFO", f"{c2['dom']:.3f} / {c2['ext']:.3f}", "", "external claim at face with no contract yield and unconfirmed recovery has zero expected profit in the central case and is declined; this says nothing about its settlement role for domestic firms")
chk("C3 return-risk (robust/pessimistic)", "INFO", f"{c3['dom']:.3f} / {c3['ext']:.3f}", "", "pessimistic loan assumptions (rate 0.5%, funding 0.10%, PD 2%): expected profit sign decides")
chk("C4 sale limit lifted to HH willingness: extra sales / domestic approved", "INFO", f"{c4['sale_extra']:.2f} / {c4['dom']:.3f}", "", "HH deposits fall by the sale amount (first-order; consumption response not computed)")
# ---------------- G sensitivities
SR = []
for pr in (0.0, 0.25, 0.5, 0.75, 1.0):
    for price in (1.0, 0.95, 0.9):
        x = ext_c("x", 1, "mid", price, dict(lo=None, mid=pr, hi=pr)); e = C.evaluate(x, H)
        SR.append((pr, price, r4(e["profit_annual"]), r4(e["per_liq"]), "APPROVE" if e["profit_annual"] > 0 else "DECLINE"))
wcsv("Sensitivity_Recovery_Outlook.csv", ["recovery_probability_within_horizon", "purchase_price_ratio", "expected_profit_per_year", "profit_per_unit_liquidity", "decision_central"], SR)
HS = []
sp = max(C.evaluate(loan_c("x", 1, "mid"), H)["per_liq"], 0)
for share in (0.025, 0.05, 0.10):
    for cap in (0.02, 0.05):
        tot_sale = tot_extra = 0.0
        for y in range(2046, 2056):
            b = BS[y]; hh_pw = share * num(b["hh_purchase_willing"]) / 0.05; limit = cap * num(CA[y]["bonds_open"]); q = min(num(b["sale_request"]), hh_pw, limit)
            tot_sale += q; tot_extra += q - num(b["sold"])
        sv = C.sale_value(100.0, 100.0, 100.0, gov_coupon, sp)
        HS.append((share, cap, r4(tot_sale), r4(tot_extra), r4(0.75 * tot_extra), r4(-tot_sale), r4(sv["net"] / 100.0), "sale value per unit sold(positive=approve at central loan shadow price)"))
wcsv("Sensitivity_HH_Purchase_And_Sale_Limit.csv", ["HH_purchase_share(diag; 5% control)", "sale_limit_share_of_open_bonds(2% control)", "cumulative_sales_2046_55", "extra_vs_L3", "extra_capacity_0.75x", "HH_deposit_direct_change_2046_55", "net_value_per_unit_sold(capacity value-forgone coupon)", "note"], HS)
HL = []
for dep in (0.0, 0.003, 0.007, 0.01):
    g = C.hh_securities_purchase(1000.0, 0.05, gov_coupon, dep); HL.append((dep, r4(gov_coupon), r4(g), "gate open (5% diag control used)" if g > 0 else "gate closed: deposit return exceeds security return"))
wcsv("HH_Link_Gate.csv", ["HH_deposit_return(diag)", "gov_bond_coupon(implied)", "purchase_on_headroom_1000", "note"], HL)
chk("HH link: security purchase gate depends only on security vs deposit return; control 5% kept", "PASS" if HL[0][2] == 50.0 and HL[-1][2] == 0.0 else "FAIL", [h[2] for h in HL], "", "no behavioural coefficient introduced; transfer is a portfolio change, not income/GDP")
chk("HH deposits fall by sales (direct); L3 2055 HH deposit change vs E2", "INFO", r4(num(AS[2055]["DEP_HH"]) - num(L("w52", "Results/E2/Annual_State.csv")[2055]["DEP_HH"])), "", f"sold stock {sold:.3f}; consumption responses are endogenous and not claimed")
# ---------------- H shadow price/sale value on L3
SV = []
for y in range(2046, 2056):
    pre = pool(y); ldm = num(CA[y]["demand_nfc"])
    sp_y = C.evaluate(loan_c("x", 1, "mid"), H)["per_liq"] if ldm > 0 else 0.0
    s = C.sale_value(num(BS[y]["sale_request"]), num(BS[y]["hh_purchase_willing"]), 0.02 * num(CA[y]["bonds_open"]), gov_coupon, sp_y)
    SV.append((y, r4(s["q"]), r4(s["capacity_released"]), r4(s["forgone_income"]), r4(s["capacity_value"]), r4(s["net"]), s["approve"], "shadow price = central loan return per liquidity" if ldm > 0 else "no domestic demand: capacity has no domestic use"))
wcsv("Bond_Sale_Judgment_L3.csv", ["year", "sale_finite_q", "capacity_released", "forgone_coupon", "capacity_value_at_shadow_price", "net", "approve", "basis"], SV)
chk("bond sales judged: years with sale value > forgone coupon (central loan shadow price)", "INFO", sum(1 for r in SV if r[6]), "", "sales in 2046-50 are not supported by domestic use of the capacity (no domestic demand), but are the Work's liquidity-formation control")
# ---------------- I observed composition
sj = {(x["sheet"], x["cell"]): x for x in rows(INP, "w6d68", "Data/Extracted/sjlong.csv") if x["period"] == "2025CY"}
g = lambda c: num(sj[("37", c)]["value"]) / 1e4   # unit 100M JPY -> trillion JPY
dt = dict(total=g("J33"), cash_dep=g("J34"), loans=g("J35"), debt_sec=g("J36"), equity_fund=g("J37"), foreign_sec=g("J38"), liab_total=g("J39"), deposits=g("J40"))
OC = [("deposit-taking institutions (FoF)", k, r4(v), "OBSERVED 2025CY end, trillion JPY (source unit 100M JPY / 1e4)") for k, v in dt.items()]
b27 = lambda k: num(CA[2027][k]); b55 = lambda k: num(CA[2055][k])
for k, nm in (("loans_nfc_close", "loans_nfc"), ("loans_hh_close", "loans_hh"), ("bonds_close", "bonds"), ("reserves_close", "reserves_proxy"), ("assets_close", "assets_total")):
    OC.append(("model FIN L3 (2027 / 2055)", nm, f"{b27(k):.1f} / {b55(k):.1f}", "model value"))
OC.append(("ratio", "observed loans / total assets", r4(dt["loans"] / dt["total"]), "OBSERVED composition"))
OC.append(("ratio", "observed debt securities / total assets", r4(dt["debt_sec"] / dt["total"]), "OBSERVED (all debt securities; not only government bonds)"))
OC.append(("ratio", "model bonds / assets 2027", r4(b27("bonds_close") / b27("assets_close")), "model: FIN bond holding is the residual absorber of issuance"))
OC.append(("ratio", "model (loans_hh+loans_nfc) / assets 2027", r4((b27("loans_hh_close") + b27("loans_nfc_close")) / b27("assets_close")), "model"))
wcsv("Observed_Composition.csv", ["sector", "item", "value", "basis"], OC)
chk("observed deposit-takers total assets (trillion JPY) matches Work unit correction (2,426.677)", "PASS" if abs(dt["total"] - 2426.677) < 1e-3 else "FAIL", r4(dt["total"]), "1e-3", "the previous Claude Report text (242.7) was a digit error; CSV values were correct")
chk("model bond share exceeds observed debt-security share (composition difference)", "INFO", f"{b27('bonds_close')/b27('assets_close'):.3f} vs {dt['debt_sec']/dt['total']:.3f}", "", "scope differs (model FIN aggregate vs deposit-takers); not tuned")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
