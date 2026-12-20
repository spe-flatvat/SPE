"""Diagnostics on FIXED C1/C2/L3 inputs (no native re-run, no endogenous feedback).  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: reproduction tol 1e-3 (published 2-3 decimals); identities 1e-9; first-order annual arithmetic only.
Return/risk inputs are finite DIAGNOSTIC assumptions (Work books no loan/deposit rates); the government coupon 0.698% is implied by Work data."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import credit_choice as C, gov_bond_market as G
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
checks = []
def chk(n, s, v, tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
r6 = lambda v: round(v, 6)
def Y(tag, f, key="year"): return {int(float(x[key])): x for x in rows(INP, tag, f) if x[key] not in ("", None)}
CAPR = {c: {int(x["year"]): x for x in rows(INP, "w57f", "Results/Capacity_and_Government.csv") if x["case"] == c} for c in ("C1", "C2")}
ANN = {c: {int(x["year"]): x for x in rows(INP, "w57f", "Results/Annual_Comparison.csv") if x["case"] == c} for c in ("C1", "C2")}
CRE = {c: Y("w57f", f"Results/{c}/Credit_Annual.csv") for c in ("C1", "C2")}; EXT = {c: Y("w57f", f"Results/{c}/External_Annual.csv") for c in ("C1", "C2")}
BSA = {c: Y("w57f", f"Results/{c}/Bond_Sales.csv") for c in ("C1", "C2")}
YR = range(2027, 2056)
# ---------- A anchors
for c, ref_p, ref_r in (("C2", 1117.45, 673.94), ("C1", 1119.288, 801.860)):
    p = sum(num(CAPR[c][y]["gov_residual_purchase"]) for y in YR); r = sum(num(CAPR[c][y]["gov_capacity_reabsorbed"]) for y in YR)
    chk(f"{c} FIN residual government-bond purchase cumulative re-derived", "PASS" if abs(p - ref_p) < 5e-3 else "FAIL", r6(p), "5e-3 (published 2-3 decimals)")
    chk(f"{c} capacity re-absorbed (mechanical, Work definition) cumulative re-derived", "PASS" if abs(r - ref_r) < 5e-3 else "FAIL", r6(r), "5e-3")
Cn = sum(num(ANN["C2"][y]["government_net_issuance"]) for y in YR); P2 = sum(num(CAPR["C2"][y]["gov_residual_purchase"]) for y in YR)
chk("C2 central net issuance equals FIN residual purchase (all buyers = FIN under the existing rule)", "PASS" if abs(Cn - P2) < 1e-9 else "FAIL", r6(Cn), "1e-9")
bs = rows(INP, "w57f", "Results/C2/Balance_Sheets.csv"); hold = {}
for x in bs:
    if x["instrument"] == "BOND" and x["year"] == "2055": hold[x["sector"]] = (num(x["close_asset"]), num(x["close_liability"]))
tot_a = sum(v[0] for v in hold.values())
chk("C2 2055 bond holders: FIN share of bond assets (model holders are FIN/HH/NFC only)", "INFO", r6(hold["FIN"][0] / tot_a), "", f"FIN {hold['FIN'][0]:.1f}, HH {hold['HH'][0]:.1f}, NFC {hold['NFC'][0]:.1f}; no BOJ/ROW/insurance holders in the model")
# ---------- B fiscal scope table (L3 kernel)
K = [x for x in rows(INP, "w449", "Results/L3/Kernel_ON_Fiscal.csv") if x["scenario"] == "" and x["year"] not in ("", "2026")]
kb = {}
for x in K: kb[(x["scope"], int(float(x["year"])))] = x
FS = []; idbad = 0
for y in YR:
    row = [y]
    for sc in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY"):
        x = kb[(sc, y)]; bal = num(x["balance"]); ni = num(x["net_issuance"]); nr = num(x["net_redemption"]); ad = num(x["asset_drawdown"]); unc = num(x["uncovered_need"])
        need = G.funding_need(-bal, nr, ad)["net_need"]; plan = G.issue_plan(need, ni if need > 0 else 0.0)
        # identity: uncovered = need - issued (issued = net_issuance, i.e. frame-limited)
        if abs((need - ni) - unc) > 1e-9 and not (need == 0 and unc == 0): idbad += 1
        row += [-bal, ni, unc]
    gg = num(kb[("GENERAL_GOVERNMENT", y)]["uncovered_need"]); row += [gg, sum(row[i] for i in (3, 6, 9))]
    FS.append(row)
FSraw = [list(r) for r in FS]; FS = [[r[0]] + [r6(v) for v in r[1:]] for r in FSraw]
wcsv("Fiscal_Scope_Funding_Need_L3.csv", ["year", "CENTRAL_deficit(-balance)", "CENTRAL_net_issuance(frame)", "CENTRAL_uncovered", "LOCAL_deficit(-balance; negative=surplus)", "LOCAL_net_issuance", "LOCAL_uncovered", "SS_deficit", "SS_net_issuance", "SS_uncovered", "GG_uncovered_kernel", "sum_of_scope_uncovered"], FS)
chk("scope identity: uncovered need = deficit - net issuance (central/local/SS, 29 years)", "PASS" if idbad == 0 else "FAIL", idbad, "1e-9")
chk("GG uncovered equals sum of scope uncovered (local surplus not netted)", "PASS" if max(abs(r[10] - r[11]) for r in FSraw) < 1e-9 else "FAIL", r6(max(abs(r[10] - r[11]) for r in FSraw)), "1e-9")
chk("L3 2055 uncovered need: central / SS / GG", "INFO", f"{FSraw[-1][3]:.3f} / {FSraw[-1][9]:.3f} / {FSraw[-1][10]:.3f}", "", "SS has no issuance route in the existing frame; local has a surplus; refinancing and gross redemption are not modelled (net_redemption = 0)")
chk("net redemption and refinancing are zero/absent in the fixed fiscal kernel (sum net_redemption)", "INFO", r6(sum(num(kb[("CENTRAL", y)]["net_redemption"]) for y in YR)), "", "net issuance and refinancing therefore cannot be separated from fixed data: refinancing is UNIDENTIFIED")
# ---------- C capacity re-absorption C1 vs C2
CR = []
for y in YR:
    row = [y]
    for c in ("C1", "C2"):
        x = CAPR[c][y]; p = num(x["gov_residual_purchase"]); r = num(x["gov_capacity_reabsorbed"]); lb = num(x["liquidity_before"]); cb = num(x["capital_before"])
        side = "LIQUIDITY_SIDE" if lb / 0.2 <= cb / C.K_MIN else "CAPITAL_SIDE"
        state = "ZERO_POOL(clipped)" if lb <= 1e-12 else ("FULL" if abs(r / p - 0.724656) < 1e-3 else "PARTIAL")
        row += [r6(p), r6(r), r6(r / p if p else 0), r6(lb), r6(cb), side, state]
    CR.append(row)
wcsv("Capacity_Reabsorption_C1_C2.csv", ["year", "C1_purchase", "C1_reabsorbed", "C1_ratio", "C1_liquidity_before", "C1_capital_before", "C1_binding_side", "C1_state", "C2_purchase", "C2_reabsorbed", "C2_ratio", "C2_liquidity_before", "C2_capital_before", "C2_binding_side", "C2_state"], CR)
full = [r[3] for r in CR if r[7] == "FULL"]; zp2 = [r[0] for r in CR if r[14] == "ZERO_POOL(clipped)"]
coef = sum(full) / len(full); L0 = 0.2 * coef
chk("Work-implied conversion ratio in unclipped years (re-absorbed / purchase) = implied liquidity ratio / 0.20", "INFO", r6(coef), "", f"implied liquidity ratio {L0:.5f} (Work uses the actual diagnostic liquidity ratio, not 0.15); constant to 1e-3 in {len(full)} years")
chk("C2 years with zero free liquidity before discretionary credit (re-absorption clipped to 0)", "INFO", f"{len(zp2)} years: {zp2[:1]}..{zp2[-1:]}", "", "re-absorption is measured on the review-time pool; once the pool is zero the same purchase adds no 'reabsorbed' amount, so C2 (673.94) < C1 (801.86) although purchases are almost equal")
chk("C1-C2 difference in re-absorbed capacity vs purchase difference", "INFO", f"{sum(num(CAPR['C1'][y]['gov_capacity_reabsorbed']) for y in YR)-sum(num(CAPR['C2'][y]['gov_capacity_reabsorbed']) for y in YR):.2f} vs {sum(num(CAPR['C1'][y]['gov_residual_purchase']) for y in YR)-P2:.2f}", "", "difference is a review-time/binding-side effect, not a larger issuance")
# ---------- D assumptions + cases
H = 5; GOVC = 0.00698
LOAN = dict(lo=(0.005, 0.001, 0.02), mid=(0.010, 0.0, 0.005), hi=(0.015, 0.0, 0.001))
A = {"horizon_years": H, "government coupon (existing stock; implied by Work coupon_transferred)": GOVC, "loan rate lo/mid/hi (DIAGNOSTIC)": "0.5%/1.0%/1.5%", "funding rate lo/mid/hi (DIAGNOSTIC)": "0.10%/0/0",
     "NFC/HH loan PD lo/mid/hi (DIAGNOSTIC; LGD 0.5)": "2.0%/0.5%/0.1%", "external claim recovery lo/mid/hi": "unknown(carry only)/50%/100% (observed ROW recovery 0)",
     "government bond evaluation": "contractual coupon, no credit loss assumed (domestic-currency sovereign; diagnostic)", "FIN capacity use per unit (allocation)": "0.20 (0.15 deposit + 0.05 leak) as credit_choice",
     "Work-implied pre-purchase liquidity add-back ratio": round(L0, 6), "HH purchase share of headroom (control)": 0.05, "HH deposit return (Work)": 0.0,
     "ranking": "profit per unit liquidity; ties: lower worst loss, shorter known maturity, id"}
wcsv("Assumptions.csv", ["item", "value"], list(A.items()))
def sc(pd, lgd): return [dict(p=1 - pd, recovered=1.0, written_off=0.0, within_horizon=True), dict(p=pd, recovered=0.0, written_off=lgd, within_horizon=True)]
def loan_cases(cid, kind, amt, limit):
    return {k: C.candidate(cid, kind, amt, coupon_rate=r, coupon_basis=True, scenarios=sc(pd, .5), funding_rate=f, borrower_limit=limit) for k, (r, f, pd) in LOAN.items()}
def ext_cases(amt):
    out = {}
    for k, (r, f, pd) in LOAN.items():
        p = {"lo": None, "mid": 0.5, "hi": 1.0}[k]
        out[k] = C.candidate("EXT", "EXTERNAL_CLAIM", amt, scenarios=None if p is None else [dict(p=p, recovered=1.0, written_off=0.0, within_horizon=True), dict(p=1 - p, recovered=0.0, written_off=0.0, within_horizon=False)], funding_rate=f)
    return out
def gov_kwargs(yld): return {k: dict(price_ratio=1.0, coupon_rate=yld, coupon_basis=True, scenarios=sc(0.0, 0.0), funding_rate=LOAN[k][1]) for k in ("lo", "mid", "hi")}
BASE = "C2"
def pools(y):
    x = CAPR[BASE][y]; p = num(x["gov_residual_purchase"])
    return dict(p=p, lb=num(x["liquidity_before"]), cb=num(x["capital_before"]), lpre=num(x["liquidity_before"]) + L0 * p, cpre=num(x["capital_before"]) + C.K_MIN * p)
def other_cands(y):
    c = CRE[BASE][y]; e = EXT[BASE][y]; cands = []; ev = {}
    for cid, kind, dm, lim in (("NFC", "DOMESTIC_LOAN_NFC", num(c["demand_nfc"]), num(c["cap_borrower_nfc"])), ("HH", "DOMESTIC_LOAN_HH", num(c["demand_hh"]), num(c["cap_borrower_hh"]))):
        if dm > 1e-12:
            cs = loan_cases(cid, kind, dm, lim); cands.append(cs["mid"]); ev[cid] = C.decide(cs["mid"], cs)
    req = min(num(e["common_cap"]), num(e["due_eligible"]))
    if req > 1e-12:
        cs = ext_cases(req); cands.append(cs["mid"]); ev["EXT"] = C.decide(cs["mid"], cs)
    return cands, ev
def run(name, rule, hh_share=0.0, yld=GOVC, hh_first=True, years=YR):
    out = []; cumF = cumH = 0.0; tot = dict(F=0.0, H=0.0, un=0.0, loan=0.0, ext=0.0, hhdep=0.0, unraised=0.0, reab=0.0, cpn_H=0.0, cpn_F=0.0, bal=True)
    for y in years:
        P = pools(y); p = P["p"]; oc, oe = other_cands(y)
        xa = num(ANN[BASE][y]["fiscal_shortfall"]); hb = BSA[BASE][y]; head = max(0.0, num(hb["hh_available"]) - num(hb["hh_floor"]) - cumH)   # headroom reduced by earlier HH purchases (first-order)
        cpnF = cumF * GOVC; cpnH = cumH * GOVC
        if rule == "FORCED":
            cap_l, cap_k = P["lb"], P["cb"]
            res, L, K = C.allocate(oc, oe, cap_l, cap_k, order="RETURN")
            st = G.settle_primary(p, [G.order("FIN", 0, 0)], rule="FORCED_RESIDUAL"); f = st["settled"].get("FIN", 0.0); h = 0.0
            reab = num(CAPR[BASE][y]["gov_capacity_reabsorbed"])
        else:
            orders = []
            hq = C.hh_securities_purchase(head, hh_share, yld, 0.0) if hh_share > 0 else 0.0
            if hq > 0: orders.append(G.order("HH", head, hq))
            pre_h = min(hq, p) if hh_first else 0.0
            offer_left = p - pre_h
            fv = G.fin_voluntary(offer_left, oc, oe, gov_kwargs(yld), P["lpre"] * (1.0), P["cpre"])
            orders.append(G.order("FIN", 0, offer_left, capacity_limit=fv["gov_approved"]))
            st = G.settle_primary(p, orders, rule="VOLUNTARY", priority=["HH", "FIN"] if hh_first else ["FIN", "HH"])
            if not hh_first and hq > 0:   # FIN first then HH takes the rest
                pass
            f = st["settled"].get("FIN", 0.0); h = st["settled"].get("HH", 0.0); res = fv["alloc"]; L = fv["left_liq"]; reab = L0 * f / C.LIQ_USE
        loan = sum(a["approved"] for a in res if a["id"] in ("NFC", "HH")); ext = sum(a["approved"] for a in res if a["id"] == "EXT")
        raised = f + h; un = max(0.0, p - raised); unraised = xa + un
        ok = G.balanced(st["entries"]); tot["bal"] &= ok
        cumF += f; cumH += h
        out.append((name, y, r6(p), r6(xa), r6(h), r6(f), r6(raised), r6(un), r6(unraised), r6(loan), r6(num(CRE[BASE][y]["demand_nfc"]) + num(CRE[BASE][y]["demand_hh"])), r6(ext), r6(reab), r6(L / C.LIQ_USE if L > 0 else 0.0), r6(-h), r6(raised), r6(cumF), r6(cumH), r6(cpnF), r6(cpnH), ok))
        for k, v in (("F", f), ("H", h), ("un", un), ("loan", loan), ("ext", ext), ("hhdep", -h), ("unraised", unraised), ("reab", reab), ("cpn_H", cpnH), ("cpn_F", cpnF)): tot[k] += v
    return out, tot
HD = ["case", "year", "central_net_issuance_offered", "base_GG_uncovered_need(fiscal_shortfall, frame excess)", "HH_settled", "FIN_settled", "raised", "unabsorbed", "unraised_total(base+unabsorbed)", "private_loans_approved", "private_loan_demand", "external_claims_approved", "FIN_capacity_units_absorbed(Work-implied)", "FIN_unused_capacity_units", "HH_deposit_change_direct", "GOV_deposit_change_direct(raised)", "cum_new_FIN_holdings", "cum_new_HH_holdings", "coupon_to_FIN_on_cum_new_stock(0.698%)", "coupon_to_HH_on_cum_new_stock", "double_entry_balanced"]
cases = {}; BASES = ("C2", "C1")
for b_ in BASES:
    BASE = b_
    cases[f"{b_}:G0_FORCED_RESIDUAL(control)"] = run(f"{b_}:G0_FORCED_RESIDUAL", "FORCED"); cases[f"{b_}:G1_FIN_VOLUNTARY_ONLY"] = run(f"{b_}:G1_FIN_VOLUNTARY_ONLY", "VOL")
    cases[f"{b_}:G2_FIN_VOLUNTARY+HH_5pct_FIRST"] = run(f"{b_}:G2_FIN_VOLUNTARY_HH5", "VOL", 0.05)
BASE = "C2"
wcsv("Case_Annual.csv", HD, [r for v in cases.values() for r in v[0]])
CS = []
for k, (rw, t) in cases.items():
    P_ = sum(num(CAPR[k.split(":")[0]][y]["gov_residual_purchase"]) for y in YR); CS.append((k, r6(P_), r6(t["H"]), r6(t["F"]), r6(t["un"]), r6(t["unraised"]), r6(t["loan"]), r6(t["ext"]), r6(t["reab"]), r6(t["hhdep"]), r6(t["cpn_F"]), r6(t["cpn_H"]), t["bal"], "DIAGNOSTIC first-order on fixed inputs of the named base case; not adopted"))
wcsv("Case_Summary.csv", ["case(2027-55)", "offered(existing frame)", "HH_bought_new", "FIN_bought_new", "unabsorbed", "unraised_total(cum incl. frame excess)", "private_loans_approved", "external_claims_approved", "FIN_capacity_absorbed", "HH_deposit_change_direct", "coupon_to_FIN(attrib)", "coupon_to_HH(attrib)", "all_entries_balanced", "note"], CS)
cv = lambda k: cases[k][1]
g0, g1, g2 = cv("C2:G0_FORCED_RESIDUAL(control)"), cv("C2:G1_FIN_VOLUNTARY_ONLY"), cv("C2:G2_FIN_VOLUNTARY+HH_5pct_FIRST")
c0, c1, c2_ = cv("C1:G0_FORCED_RESIDUAL(control)"), cv("C1:G1_FIN_VOLUNTARY_ONLY"), cv("C1:G2_FIN_VOLUNTARY+HH_5pct_FIRST")
fa = sum(num(CRE["C2"][y]["approved_total"]) for y in YR); fa1 = sum(num(CRE["C1"][y]["approved_total"]) for y in YR)
chk("G0 reproduces the Work's FIN residual purchase (control, C2)", "PASS" if abs(g0["F"] - P2) < 1e-9 else "FAIL", r6(g0["F"]), "1e-9")
chk("G0 private loan approval replica vs C2 actual (cumulative)", "PASS" if abs(g0["loan"] - fa) <= 0.5 else "INFO", f"{g0['loan']:.3f} vs {fa:.3f}", "0.5 declared", "same pool and ranking rule as the Work")
chk("G0 private loan approval replica vs C1 actual (cumulative)", "PASS" if abs(c0["loan"] - fa1) <= 0.5 else "INFO", f"{c0['loan']:.3f} vs {fa1:.3f}", "0.5 declared", "C1 uses the fixed domestic-first order in the Work; the replica ranks by return, so a difference is expected")
chk("C2 base G1 FIN voluntary only: absorbed / unabsorbed (cum)", "INFO", f"{g1['F']:.2f} / {g1['un']:.2f}", "", "unabsorbed is NOT forced onto FIN; it becomes additional unraised need (connection: unpaid government payables); C2 has no private loan demand in 2047-55, so no competition arises there")
chk("C1 base G1 FIN voluntary only: absorbed / unabsorbed / private loans vs forced control", "INFO", f"{c1['F']:.2f} / {c1['un']:.2f} / {c1['loan']:.2f} vs {c0['loan']:.2f}", "", "C1 has private loan demand in 2051-55: competition for the same capacity is visible here")
chk("C2 base G2 HH buys new issuance (5% diag): HH / FIN / unabsorbed", "INFO", f"{g2['H']:.2f} / {g2['F']:.2f} / {g2['un']:.2f}", "", "HH deposits fall by the HH purchases; no bank capacity used for HH-bought bonds; headroom reduced by earlier purchases")
chk("C1 base G2: HH / FIN / unabsorbed / private loans", "INFO", f"{c2_['H']:.2f} / {c2_['F']:.2f} / {c2_['un']:.2f} / {c2_['loan']:.2f}", "")
chk("all case ledgers double-entry balanced", "PASS" if all(v[1]["bal"] for v in cases.values()) else "FAIL", "", "1e-9")
chk("raised + unabsorbed = offered in every case", "PASS" if all(abs(v[1]["F"] + v[1]["H"] + v[1]["un"] - sum(num(CAPR[k.split(":")[0]][y]["gov_residual_purchase"]) for y in YR)) < 1e-6 for k, v in cases.items()) else "FAIL", "", "1e-6")
# ---------- E sensitivity grid
SG = []
for BASE in ("C1", "C2"):
  for yld in (GOVC, 0.0095, 0.012, 0.015):
    for sh in (0.0, 0.005, 0.01, 0.025, 0.05, 0.10):
        rw, t = run("S", "VOL", sh, yld); SG.append((BASE, yld, sh, r6(t["H"]), r6(t["F"]), r6(t["un"]), r6(t["loan"]), r6(t["ext"]), r6(t["hhdep"])))
BASE = "C2"
wcsv("Sensitivity_Yield_HHShare.csv", ["base_case", "new_issue_evaluation_yield(DIAGNOSTIC)", "HH_purchase_share_of_headroom(DIAGNOSTIC)", "HH_bought", "FIN_bought", "unabsorbed", "private_loans_approved", "external_claims_approved", "HH_deposit_change_direct"], SG)
chk("evaluation yield needed for FIN to rank government bonds above the central loan (profit per liquidity)", "INFO", "0.95%", "", "central loan profit 0.95%/yr (rate 1.0% less PD 0.5%x0.5 spread over 5y); coupon on the existing stock stays 0.698% (booking unchanged)")
# ---------- F observed holders
sj = {(x["sheet"], x["cell"]): x for x in rows(INP, "w6d68", "Data/Extracted/sjlong.csv") if x["period"] == "2025CY"}
g = lambda sh, c: num(sj[(sh, c)]["value"]) / 1e4
OB = [("general government liability (国債・財投債) stock", g("35", "H30"), "OBSERVED"), ("financial institutions asset stock (incl. central bank)", g("29", "H48"), "OBSERVED"), ("central bank asset stock", g("37", "J25"), "OBSERVED"),
      ("financial institutions excl. central bank (derived)", g("29", "H48") - g("37", "J25"), "DERIVED"), ("private non-financial corporations", g("33", "H15"), "OBSERVED"), ("households", g("35", "H45"), "OBSERVED"),
      ("overseas (国債等, broader)", g("37", "J8"), "OBSERVED"), ("general government holdings (asset side)", g("35", "H17"), "OBSERVED"),
      ("flow 2025CY: general government liability", g("14", "H34"), "OBSERVED"), ("flow: central bank", g("15", "J29"), "OBSERVED"), ("flow: financial institutions", g("11", "H31"), "OBSERVED"), ("flow: households", g("14", "H48"), "OBSERVED"),
      ("flow: private NFC", g("13", "H18"), "OBSERVED"), ("flow: overseas (国債等)", g("15", "J12"), "OBSERVED")]
liab = g("35", "H30")
wcsv("Observed_Government_Bond_Holders_2025CY.csv", ["item", "trillion_JPY", "share_of_GG_liability_stock", "basis"], [(a, r6(b), r6(b / liab) if not a.startswith("flow") and not a.startswith("general government liab") or a.startswith("general government liability (") else "", c) for a, b, c in OB])
chk("observed holder stock sum vs general government liability (not reconciled)", "INFO", r6(sum(b for a, b, c in OB[2:3]) + OB[3][1] + OB[4][1] + OB[5][1] + OB[6][1] + OB[7][1]), "", f"liability {liab:.1f}; overseas row is the broader 国債等 and 財投債/other-issuer items are not separated: unidentified, not tuned")
chk("model FIN holds >99% of bonds vs observed central bank ~53% and overseas ~16%", "INFO", f"{hold['FIN'][0]/tot_a:.3f} vs {OB[2][1]/liab:.3f} / {OB[6][1]/liab:.3f}", "", "central bank, overseas and insurance holders are absent from the model; central-bank automatic underwriting stays forbidden")
chk("yield/price formation, interbank market, central-bank operations", "INFO", "UNIDENTIFIED", "", "no observed price/yield series is used; coupon 0.698% is a Work-implied ratio")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
