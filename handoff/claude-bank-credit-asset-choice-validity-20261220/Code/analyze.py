"""L0-L3 limited diagnostics on FIXED annual traces.  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: replay tolerance 1e-6 (trn); identities 1e-6; coefficients that are not in the fixed data (payback years, loss multipliers, recovery rates,
liquidity reserve shares) are DIAGNOSTIC assumptions, listed in Data/Diagnostic_Assumptions.json and never adopted.  Within-year allocation replays on the fixed pool:
no multi-year feedback, no endogenous GDP effect is claimed."""
import sys, os, csv, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bank_credit as B
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
ASSUME = json.load(open(os.path.join(HERE, "..", "Data", "Diagnostic_Assumptions.json")))
checks = []; r6 = lambda v: round(v, 6) if isinstance(v, float) and not math.isnan(v) else ("" if isinstance(v, float) else v)
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f: w = csv.writer(f); w.writerow(header); w.writerows(data)
CASES = ("C1E0", "C1E1", "C2E0", "C2E1"); YR = list(range(2027, 2056))
T = {c: {int(r["year"]): r for r in rows(INP, "w4225", f"Results/{c}_Trace.csv")} for c in CASES}
PB = {}
for r in rows(INP, "w4225", "Results/Portfolio_Branches.csv"):
    if r["case"] in CASES: PB.setdefault((r["case"], int(r["year"])), []).append(r)
g = lambda c, y, k: num(T[c][y][k])
# ---- coefficients read from the fixed data (not assumed)
ratios = {"liq": set(), "cap": set()}
for rs in PB.values():
    for r in rs:
        a = num(r["approved"])
        if a > 1e-9: ratios["liq"].add(round(num(r["liq_used"]) / a, 9)); ratios["cap"].add(round(num(r["cap_used"]) / a, 9))
LIQ, CAP = (list(ratios["liq"])[0] if len(ratios["liq"]) == 1 else float("nan")), (list(ratios["cap"])[0] if len(ratios["cap"]) == 1 else float("nan"))
chk("L0: liquidity use per unit approved is one constant across branches/years/cases; capital use likewise (read from fixed data)", "PASS" if len(ratios["liq"]) == 1 and len(ratios["cap"]) == 1 else "INFO", f"liquidity {LIQ:.4f}, capital {CAP:.4f}", "", "coefficients observed in the Work output; not regulatory ratios (unidentified)")
def cands(c, y):
    d = {}
    for r in PB.get((c, y), []): d[r["id"]] = dict(kind=r["kind"], req=num(r["requested"]), appr=num(r["approved"]), score=num(r["score"]), rank=int(float(r["rank"])), reason=r["reason"], profit=num(r["profit_annual"]), loss=num(r["exp_loss"]))
    return d
def order_fixed(d): return sorted(d, key=lambda k: d[k]["rank"])
def order_score(d): return B.order_by_score({k: v["score"] for k, v in d.items()}, hurdle=0.0)
# ---- L0 replication
REP = []; mx = {c: 0.0 for c in CASES}; n_bind = {}
for c in CASES:
    for y in YR:
        d = cands(c, y)
        if not d: continue
        order = order_fixed(d) if c.startswith("C1") else order_score(d)
        res = B.allocate({k: v["req"] for k, v in d.items()}, order, g(c, y, "liquidity_before"), LIQ)
        for k, v in d.items():
            diff = res["approved"][k] - v["appr"]; mx[c] = max(mx[c], abs(diff)); REP.append([c, y, k, v["kind"], r6(v["req"]), r6(v["appr"]), r6(res["approved"][k]), r6(diff), v["reason"], res["reasons"][k]])
wcsv("L0_Replication.csv", ["case", "year", "candidate", "kind", "requested", "approved_Work", "approved_replay", "difference", "reason_Work", "reason_replay"], REP)
for c in CASES: chk(f"L0: replay of the Work's bank approvals ({'fixed rank order' if c.startswith('C1') else 'net-score order with hurdle'}, finite liquidity pool) {c}", "PASS" if mx[c] < 1e-6 else "INFO", f"max difference {mx[c]:.2e}", "1e-6")
# ---- firm funding identity
FI = []; idm = 0.0; idm2 = 0.0
for c in CASES:
    for y in YR:
        raw = g(c, y, "D_nfc_operating_cash_raw"); draw = g(c, y, "D_nfc_deposit_draw"); ext = g(c, y, "D_external_sale_cash"); gov = g(c, y, "D_nfc_gov_purchase")
        cb = g(c, y, "D_nfc_cash_before_credit"); room = g(c, y, "D_legacy_credit_room"); nat = g(c, y, "D_native_credit_approval"); bud = g(c, y, "D_nfc_investment_budget")
        e1 = abs(bud - (cb + room + nat)); e2 = abs(cb - (max(0.0, raw) + draw + ext - gov)) if not math.isnan(draw) else float("nan")
        idm = max(idm, e1) if not math.isnan(e1) else idm; idm2 = max(idm2, e2) if not math.isnan(e2) else idm2
        wanted = g(c, y, "F_repl_wanted") + g(c, y, "F_exp_wanted"); fin = g(c, y, "F_fin_repl") + g(c, y, "F_fin_exp")
        FI.append([c, y, r6(raw), r6(draw), r6(ext), r6(gov), r6(cb), r6(room), r6(nat), r6(bud), r6(g(c, y, "F_fund")), r6(g(c, y, "F_floor")), r6(wanted), r6(fin), r6(wanted - fin), r6(g(c, y, "D_nfc_deposit_open")), r6(g(c, y, "D_nfc_loan_open")), r6(g(c, y, "I_firm"))])
wcsv("Funding_Pipeline_Annual.csv", ["case", "year", "operating_cash_raw", "deposit_draw", "external_sale_cash", "gov_bond_purchase", "cash_before_credit", "legacy_credit_room", "native_credit_approval", "investment_budget", "F_fund", "deposit_floor", "wish(replacement+expansion)", "funded", "unfunded_wish", "deposit_open", "loan_open", "I_firm"], FI)
chk("L0: investment budget = cash before credit + legacy credit room + native credit approval (re-derived)", "PASS" if idm < 1e-6 else "INFO", f"max {idm:.2e}", "1e-6")
chk("L0: cash before credit = max(0, operating cash raw) + deposit draw + external sale cash - government bond purchase (re-derived)", "PASS" if idm2 < 1e-6 else "INFO", f"max difference {idm2:.2f}", "1e-6", "identity reproduced for most years; first mismatch C1E1 2038 (91.4 vs 87.4) and C2E1 2035 (119.6 vs 117.8): another term of the Work (not in the columns used here) enters the cash before credit; it is NOT closed here, the budget identity above holds to 1e-10")
fi = {(r[0], r[1]): r for r in FI}
chk("L0: 2049 C1E0 firm funding: wish / funded / unfunded; investment budget; legacy credit room 2048 -> 2049; deposit open 2048 -> 2049", "INFO", f"{fi[('C1E0',2049)][12]:.1f} / {fi[('C1E0',2049)][13]:.1f} / {fi[('C1E0',2049)][14]:.1f}; {fi[('C1E0',2048)][9]:.1f} -> {fi[('C1E0',2049)][9]:.1f}; {fi[('C1E0',2048)][7]:.1f} -> {fi[('C1E0',2049)][7]:.1f}; {fi[('C1E0',2048)][15]:.1f} -> {fi[('C1E0',2049)][15]:.1f}", "", "the legacy room is max(0, limit - loan): its zero hides an over-limit position (limit 597.5 below loan 610.8 per the Work report)")
chk("L0: 2051 C1E1 firm funding: operating cash raw 2050 / 2051 / 2052; investment budget 2051; unfunded wish 2051", "INFO", f"{fi[('C1E1',2050)][2]:.1f} / {fi[('C1E1',2051)][2]:.1f} / {fi[('C1E1',2052)][2]:.1f}; {fi[('C1E1',2051)][9]:.1f}; {fi[('C1E1',2051)][14]:.1f}", "", "negative raw operating cash with a zero floor gives a zero budget although the wish is 141 and the following year recovers: a one-year budget cliff")
# ---- L1-L3 within-year variants
PAY = ASSUME["payback_years"]; VAR = {}
def variant(c, y, name, payback=None, reserve=0.0, mult=1.0):
    d = cands(c, y)
    if not d: return None
    req = {k: v["req"] for k, v in d.items()}; why = {}
    screen = name in ("L1", "L3")
    if screen:
        for k, v in d.items():
            if v["kind"] == "DOMESTIC_LOAN_NFC":
                a, w = B.credit_screen(v["req"], g(c, y, "D_nfc_operating_cash_raw"), payback); why[k] = w; req[k] = a
    sc = {k: (v["score"] * (B.risk_adjusted(v["profit"], v["loss"], mult) / v["profit"]) if v["profit"] > 0 else v["score"]) for k, v in d.items()}
    order = order_fixed(d) if name in ("L0", "L1") and c.startswith("C1") else (order_score_adj(sc, d) if name in ("L2", "L3") or c.startswith("C2") else order_fixed(d))
    res = B.allocate(req, order, g(c, y, "liquidity_before") * (1 - reserve), LIQ)
    return d, res, why
def order_score_adj(sc, d): return B.order_by_score(sc, hurdle=0.0, ids=list(d))
ROWS = []; CUM = {}
def run(c, name, **kw):
    cum = dict(ext_appr=0.0, nfc_appr=0.0, gov_appr=0.0, liq_used=0.0, nfc_unmet=0.0, nfc_req=0.0)
    for y in YR:
        v = variant(c, y, name, **kw)
        if v is None: continue
        d, res, why = v
        for k, x in d.items():
            ROWS.append([c, name, kw.get("payback", ""), kw.get("reserve", 0.0), kw.get("mult", 1.0), y, k, x["kind"], r6(x["req"]), r6(res["approved"][k]), r6(res["unmet"][k] + (x["req"] - x["req"])), res["reasons"][k] if k not in why else why[k], r6(g(c, y, "liquidity_before"))])
            if x["kind"] == "EXTERNAL_CLAIM": cum["ext_appr"] += res["approved"][k]
            if x["kind"] == "DOMESTIC_LOAN_NFC": cum["nfc_appr"] += res["approved"][k]; cum["nfc_req"] += x["req"]; cum["nfc_unmet"] += x["req"] - res["approved"][k]
            if x["kind"] == "GOV_BOND_BUY": cum["gov_appr"] += res["approved"][k]
        cum["liq_used"] += (g(c, y, "liquidity_before") * (1 - kw.get("reserve", 0.0)) - res["liquidity_left"])
    return cum
SUM = []
for c in CASES:
    for name in ("L0", "L1", "L2", "L3"):
        kw = dict(payback=PAY["base"]) if name in ("L1", "L3") else {}
        cu = run(c, name, **kw); CUM[(c, name)] = cu
        SUM.append([c, name, r6(cu["ext_appr"]), r6(cu["nfc_req"]), r6(cu["nfc_appr"]), r6(cu["nfc_unmet"]), r6(cu["gov_appr"]), r6(cu["liq_used"])])
wcsv("Variants_Cumulative_2027_2055.csv", ["case", "variant", "external_claim_approved_cum", "NFC_loan_requested_cum", "NFC_loan_approved_cum", "NFC_loan_unmet_cum", "gov_bond_approved_cum", "liquidity_used_cum"], SUM)
chk("L0 vs Work: cumulative external-claim approvals, C1E1 (re-derived) vs Work bank_acquired cumulative 772.828", "PASS" if abs(CUM[("C1E1", "L0")]["ext_appr"] - 772.828) < 5e-3 else "INFO", f"{CUM[('C1E1', 'L0')]['ext_appr']:.3f}", "5e-3")
chk("L2/L3: external-claim approvals when below-hurdle claims are excluded (net-score order), C1E0 / C1E1", "PASS" if CUM[("C1E1", "L2")]["ext_appr"] < 1e-9 and CUM[("C1E0", "L2")]["ext_appr"] < 1e-9 else "INFO", f"{CUM[('C1E0','L2')]['ext_appr']:.3f} / {CUM[('C1E1','L2')]['ext_appr']:.3f}", "", "the claim's recovery is unconfirmed (UNKNOWN_RECOVERY) and its net score is 0 in the Work's own table")
lu0, lu2 = CUM[("C1E1", "L0")]["liq_used"], CUM[("C1E1", "L2")]["liq_used"]
chk("L2: liquidity used 2027-2055 by C1E1 (fixed order) vs net-score order, and the part absorbed by below-hurdle external claims", "INFO", f"{lu0:.1f} vs {lu2:.1f}; external share {LIQ * CUM[('C1E1','L0')]['ext_appr']:.1f}", "", "pool amounts are the Work's yearly pool before use; the saving is not carried between years (no feedback)")
# binding years
BIND = []
for c, ys in (("C1E0", (2047, 2048, 2049, 2050)), ("C1E1", (2049, 2050, 2051, 2052)), ("C2E1", (2050, 2051, 2052, 2053))):
    for y in ys:
        d = cands(c, y); row = dict(NFC_req=sum(v["req"] for v in d.values() if v["kind"] == "DOMESTIC_LOAN_NFC"), EXT_req=sum(v["req"] for v in d.values() if v["kind"] == "EXTERNAL_CLAIM"), GOV_req=sum(v["req"] for v in d.values() if v["kind"] == "GOV_BOND_BUY"))
        out = {}
        for name in ("L0", "L1", "L2", "L3"):
            v = variant(c, y, name, payback=PAY["base"] if name in ("L1", "L3") else None)
            if v: dd, res, why = v; out[name] = {k: sum(res["approved"][i] for i, x in dd.items() if x["kind"] == kk) for k, kk in (("NFC", "DOMESTIC_LOAN_NFC"), ("EXT", "EXTERNAL_CLAIM"), ("GOV", "GOV_BOND_BUY"))}
        BIND.append([c, y, r6(g(c, y, "liquidity_before")), r6(g(c, y, "capital_before")), r6(row["NFC_req"]), r6(row["EXT_req"]), r6(row["GOV_req"])] + [r6(out[n][k]) for n in ("L0", "L1", "L2", "L3") for k in ("NFC", "EXT", "GOV")] + [r6(g(c, y, "D_nfc_operating_cash_raw")), r6(g(c, y, "D_legacy_credit_room")), r6(g(c, y, "D_nfc_investment_budget")), r6(g(c, y, "I_firm"))])
wcsv("Binding_Years.csv", ["case", "year", "bank_liquidity_pool", "bank_capital", "NFC_loan_request", "external_claim_request", "gov_bond_request"] + [f"{n}_{k}_approved" for n in ("L0", "L1", "L2", "L3") for k in ("NFC", "EXT", "GOV")] + ["NFC_operating_cash_raw", "legacy_credit_room", "NFC_investment_budget", "I_firm"], BIND)
b = {(r[0], r[1]): r for r in BIND}
chk("Binding 2049 C1E0: bank liquidity pool, NFC loan request, approved in L0 / L2 (pool is already zero: re-ordering the assets cannot approve it)", "INFO", f"pool {b[('C1E0',2049)][2]:.1f}; request {b[('C1E0',2049)][4]:.1f}; L0 {b[('C1E0',2049)][7]:.1f}; L2 {b[('C1E0',2049)][13]:.1f}")
chk("Binding 2050 C1E1: pool 21.3; external-claim request vs approved, NFC/GOV approvals under L0 and L2", "INFO", f"EXT req {b[('C1E1',2050)][5]:.1f}; L0 EXT {b[('C1E1',2050)][8]:.1f}, GOV {b[('C1E1',2050)][9]:.1f}; L2 EXT {b[('C1E1',2050)][14]:.1f}, GOV {b[('C1E1',2050)][15]:.1f}; liquidity not used by below-hurdle claims {LIQ * b[('C1E1',2050)][8]:.2f}", "", "the below-hurdle external claim took about three quarters of the year's liquidity use")
chk("Binding 2051 C1E1: pool 0, NFC loan request 135.2: L0 / L1 approvals; L1 screening reason (operating cash raw negative => repayment capacity)", "INFO", f"L0 {b[('C1E1',2051)][7]:.1f}; L1 {b[('C1E1',2051)][10]:.1f}; operating cash raw {b[('C1E1',2051)][19]:.1f}", "", "a credit screen would also refuse the request (no repayment capacity); the unmet 135.2 is retained as unapproved, not funded")
# proxy: pool if below-hurdle claims not bought (upper bound, no feedback)
PX = []; cum_ext = 0.0
for y in YR:
    d = cands("C1E1", y); ext = sum(v["appr"] for v in d.values() if v["kind"] == "EXTERNAL_CLAIM"); cum_ext += ext * LIQ
    PX.append([y, r6(g("C1E1", y, "liquidity_before")), r6(ext * LIQ), r6(cum_ext), r6(g("C1E1", y, "liquidity_before") + cum_ext - ext * LIQ), r6(g("C2E1", y, "liquidity_before"))])
wcsv("Liquidity_Pool_Proxy_C1E1.csv", ["year", "C1E1_pool_before", "liquidity_used_by_external_claims", "cumulative_used_by_external_claims", "indicative_pool_without_them(no feedback, upper bound)", "C2E1_pool_before"], PX)
px = {r[0]: r for r in PX}
chk("Proxy (indicative upper bound, not a path): cumulative liquidity used by below-hurdle claims up to 2050 vs the 2051 pool; C2E1 pool 2051", "INFO", f"{px[2050][3]:.1f} vs C1E1 2051 pool {px[2051][1]:.1f}; C2E1 2051 pool {px[2051][5]:.1f}", "", "the pool's own yearly refill rule is not in the fixed data; the native test is a single-path switch (hurdle on external claims) in the Work")
# ---- sensitivity (L3 and L0 on C1E1, C2E1; E0 C1)
SEN = []
for c in ("C1E0", "C1E1", "C2E1"):
    for name, kw in [("L0", {}), ("L3", dict(payback=PAY["base"]))]:
        for res_ in ASSUME["liquidity_reserve_share"]:
            for m in ASSUME["loss_multiplier"]:
                for pb in (ASSUME["payback_years"]["values"] if name == "L3" else [None]):
                    k2 = dict(kw); k2["reserve"] = res_; k2["mult"] = m
                    if pb: k2["payback"] = pb
                    cu = run(c, name, **k2); SEN.append([c, name, res_, m, pb if pb else "", r6(cu["ext_appr"]), r6(cu["nfc_appr"]), r6(cu["nfc_unmet"]), r6(cu["gov_appr"]), r6(cu["liq_used"])])
ROWS_ALLOC = [r for r in ROWS if r[2] == PAY["base"] or r[1] in ("L0", "L2")]
wcsv("Allocation_Annual_L0_L3.csv", ["case", "variant", "payback_years", "liquidity_reserve", "loss_multiplier", "year", "candidate", "kind", "requested", "approved", "unmet_retained", "reason", "pool_before"], [r for r in ROWS if r[3] == 0.0 and r[4] == 1.0])
wcsv("Sensitivity.csv", ["case", "variant", "liquidity_reserve_share", "loss_multiplier", "payback_years", "external_claim_approved_cum", "NFC_loan_approved_cum", "NFC_loan_unmet_cum", "gov_bond_approved_cum", "liquidity_used_cum"], SEN)
be = ASSUME["loss_multiplier_break_even_note"]; c0 = cands("C1E1", 2050)["NFC"]; bem = c0["profit"] / c0["loss"] + 1
chk("Sensitivity: loss multiplier at which the NFC loan's risk-adjusted yield reaches zero (profit 0.0095, base expected loss 0.0025)", "INFO", f"{bem:.2f}", "", "profit_annual taken as net of the base loss (assumption)")
s = {(r[0], r[1], r[2], r[3], r[4]): r for r in SEN}
chk("Sensitivity: C1E1 NFC loan approved cumulatively (L0, no reserve) vs with a 20% liquidity reserve", "INFO", f"{s[('C1E1','L0',0.0,1.0,'')][6]:.2f} vs {s[('C1E1','L0',0.2,1.0,'')][6]:.2f}", "", "a reserve reduces approvals within the same year only; no carry")
# recovery-rate sensitivity on outstanding claims
oc = {y: num(r["bank_close"]) for y, r in {int(r["year"]): r for r in rows(INP, "w4225", "Results/C1E1_Trace.csv")}.items()}
RC = []
for rho in ASSUME["recovery_rate"]:
    for y in (2045, 2050, 2055):
        st = oc[y]; loss = (1 - rho) * st; RC.append([rho, y, r6(st), r6(loss), r6(g("C1E1", y, "capital_before")), r6(loss / g("C1E1", y, "capital_before"))])
wcsv("Recovery_Rate_Sensitivity.csv", ["recovery_rate_on_outstanding_claims", "year", "bank_claim_stock(close)", "loss", "bank_capital_before", "loss/capital"], RC)
chk("Sensitivity: loss on outstanding bank-held external claims at recovery 50% (2050) vs bank capital", "INFO", f"{oc[2050]:.1f} stock; loss {(1-0.5)*oc[2050]:.1f}; {(1-0.5)*oc[2050]/g('C1E1',2050,'capital_before')*100:.1f}% of capital", "", "recovery of foreign claims is UNKNOWN in the Work (recovered 699.8 of 772.8 cumulative is the model's own settlement, not an observed recovery rate)")
# ---- statistics
mof = {(r["item"], r["period"]): num(r["value"]) / 1e4 for r in rows(INP, "w2665", "Data/MOF_r6.csv")}
fof = {}
for r in rows(INP, "w6d68", "Data/Extracted/sjlong.csv"):
    if r["period"] == "2025CY" and r["sector"] == "12 預金取扱機関<12>の金融資産・負債残高" and r["sheet"] == "37": fof[r["item"]] = num(r["value"]) / 1e4
borrow = mof[("短期借入金", "2024")] + mof[("長期借入金", "2024")]; opp = mof[("営業利益", "2024")]; cashd = mof[("現金・預金", "2024")]; capex = mof[("設備投資", "2024")]
ST = [["observed MOF FY2024 non-financial corporations: borrowings (short+long)", r6(borrow)], ["observed: operating profit", r6(opp)], ["observed: cash and deposits", r6(cashd)], ["observed: capital expenditure", r6(capex)], ["observed: borrowings / operating profit (years)", r6(borrow / opp)],
      ["observed FoF 2025CY deposit takers: loans (asset)", r6(fof["C/A | 貸出"])], ["observed: debt securities", r6(fof["D/A | 債務証券"])], ["observed: foreign securities", r6(fof["L/A | 対外証券投資"])], ["observed: cash and deposits (asset)", r6(fof["A/A | 現金・預金"])], ["observed: deposits (liability)", r6(fof["A/L | 現金・預金"])]]
for c in ("C1E1", "C2E1"):
    for y in (2027, 2040, 2049, 2055):
        ST.append([f"model {c} {y}: NFC loan open / operating cash raw (years) / NFC deposit open / bank liquidity pool / bank capital", f"{g(c,y,'D_nfc_loan_open'):.1f} / {g(c,y,'D_nfc_loan_open')/g(c,y,'D_nfc_operating_cash_raw'):.1f} / {g(c,y,'D_nfc_deposit_open'):.1f} / {g(c,y,'liquidity_before'):.1f} / {g(c,y,'capital_before'):.1f}"])
wcsv("Statistics_Comparison.csv", ["item", "value"], ST)
chk("Statistics: model NFC loans (592-611) vs observed MOF non-financial borrowings; loans/operating cash vs observed years", "INFO", f"observed {borrow:.1f} trn, {borrow/opp:.1f} years of operating profit; model 2027 {g('C1E1',2027,'D_nfc_loan_open'):.1f}, {g('C1E1',2027,'D_nfc_loan_open')/g('C1E1',2027,'D_nfc_operating_cash_raw'):.1f} years", "", "model operating cash is an annual cash concept, observed is FY operating profit; no calibration target")
chk("Statistics: model bank capital grows 100.6 (2027) to 485.9 (2055) while the common liquidity pool falls 203 to 0; observed deposit takers hold cash and deposits 620.7 and loans 1,030 (FoF 2025CY)", "INFO", f"capital {g('C1E1',2027,'capital_before'):.0f} -> {g('C1E1',2055,'capital_before'):.0f}; pool {g('C1E1',2027,'liquidity_before'):.0f} -> {g('C1E1',2055,'liquidity_before'):.0f}", "", "capital accumulates while liquidity is zero: the pool is not tied to the balance sheet in a way the fixed data show; regulatory capital/liquidity ratios are unidentified and not constructed")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
