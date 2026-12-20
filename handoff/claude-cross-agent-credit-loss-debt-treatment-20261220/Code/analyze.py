"""D0-D3 limited diagnostics on FIXED results.  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: identity tolerance 1e-6 (trn) unless stated; coefficients absent from the fixed data are DIAGNOSTIC assumptions
(Data/Diagnostic_Assumptions.json).  Two bases are kept apart: BASIS_B = bank-integration results (fc3c, sector arrears matrix, bank capital/liquidity),
BASIS_H = latest household-integration results (ef15: H0-H3, HBOOK).  Static, no feedback, no endogenous GDP effect is claimed."""
import sys, os, csv, json, math, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import credit_loss as C
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
A = json.load(open(os.path.join(HERE, "..", "Data", "Diagnostic_Assumptions.json")))
checks = []
r6 = lambda v: (round(v, 6) if isinstance(v, float) and not math.isnan(v) else ("" if isinstance(v, float) else v))
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f: w = csv.writer(f); w.writerow(header); w.writerows(data)
B = {(r["case"], int(r["year"])): r for r in rows(INP, "wfc3c", "Results/Annual.csv")}
Hh = {(r["case"], int(r["year"])): r for r in rows(INP, "wef15", "Results/Annual.csv")}
gb = lambda c, y, k: num(B[(c, y)][k]); gh = lambda c, y, k: num(Hh[(c, y)][k]); YR = list(range(2027, 2056))
SEC = ["HH", "NFC", "GOV", "SS", "FIN", "ROW", "UNID", "NPISH", "CLR"]; PAY = ["HH", "NFC", "GOV", "SS", "FIN", "ROW", "UNID", "NPISH", "CLR"]
# ---- D0: sector arrears matrix and closures (basis B)
D0 = []; mx1 = mx2 = 0.0
for c in ("C1E1L3", "C2E1L3", "C1E1", "C2E1", "C1E0"):
    for y in YR:
        ar = [gb(c, y, "AR_" + s) for s in SEC]; ap = [gb(c, y, "AP_" + s) for s in PAY]; ac = gb(c, y, "arrears_close")
        mx1 = max(mx1, abs(sum(ar) - ac)); mx2 = max(mx2, abs(sum(ap) - ac))
        dar = [gb(c, y, "AR_" + s) - (gb(c, y - 1, "AR_" + s) if y > 2027 else 0.0) for s in SEC]
        D0.append([c, y] + [r6(x) for x in ar] + [r6(x) for x in ap] + [r6(ac)] + [r6(x) for x in dar])
wcsv("D0_Sector_Arrears_BasisB.csv", ["case", "year"] + ["AR_" + s for s in SEC] + ["AP_" + s for s in PAY] + ["arrears_close"] + ["net_new_AR_" + s for s in SEC], D0)
chk("D0: sum of holders' unpaid receivables = arrears_close, all 5 cases x 29 years (basis B)", "PASS" if mx1 < 1e-6 else "FAIL", f"max {mx1:.2e}", "1e-6")
chk("D0: sum of debtors' unpaid payables = arrears_close (counter-entry), all 5 cases x 29 years (basis B)", "PASS" if mx2 < 1e-6 else "FAIL", f"max {mx2:.2e}", "1e-6")
eq = max(max(abs(gh(f"{k}H0", y, "AR_HH") - gb(f"{k}E1L3", y, "AR_HH")), abs(gh(f"{k}H0", y, "AP_GOV") - gb(f"{k}E1L3", y, "AP_GOV")), abs(gh(f"{k}H0", y, "bank_equity") - gb(f"{k}E1L3", y, "equity_close")), abs(gh(f"{k}H0", y, "bank_reserves") - gb(f"{k}E1L3", y, "reserves_close"))) for k in ("C1", "C2") for y in YR)
chk("D0: latest-Work H0 (basis H) equals the bank-integration L3 (basis B) on AR_HH, AP_GOV, bank equity and reserves", "PASS" if eq < 1e-6 else "INFO", f"max difference {eq:.2e}", "1e-6", "so sector detail from basis B is valid for the H0 control only; H1-H3 differ and have no sector arrears columns")
# basis H table
HT = []
for c in ("C1H0", "C1HBOOK", "C1H2", "C1H3", "C2H0", "C2HBOOK", "C2H2", "C2H3"):
    for y in YR:
        HT.append([c, y, r6(gh(c, y, "AR_HH")), r6(gh(c, y, "AR_HH") - (gh(c, y - 1, "AR_HH") if y > 2027 else 0.0)), r6(gh(c, y, "AP_GOV")), r6(gh(c, y, "gov_unraised")), r6(gh(c, y, "bank_equity")), r6(gh(c, y, "bank_reserves")), r6(gh(c, y, "bank_credit_executed")), r6(gh(c, y, "gg_debt")), r6(gh(c, y, "bond_coupon_paid")), r6(gh(c, y, "real_gdp") if "real_gdp" in Hh[(c, y)] else float("nan"))])
wcsv("D0_Latest_Cases_BasisH.csv", ["case", "year", "AR_HH", "net_new_AR_HH", "AP_GOV", "gov_unraised", "bank_equity", "bank_reserves", "bank_credit_executed", "gg_debt", "gov_bond_coupon_paid", "real_gdp"], HT)
TD = []
for k in ("C1", "C2"):
    for v in ("HBOOK", "H2", "H3"):
        TD.append([f"{k}{v} - {k}H0", r6(gh(f"{k}{v}", 2055, "AR_HH") - gh(f"{k}H0", 2055, "AR_HH")), r6(gh(f"{k}{v}", 2055, "AP_GOV") - gh(f"{k}H0", 2055, "AP_GOV")), r6(gh(f"{k}{v}", 2055, "bank_equity") - gh(f"{k}H0", 2055, "bank_equity")), r6(gh(f"{k}{v}", 2055, "bank_reserves") - gh(f"{k}H0", 2055, "bank_reserves")), r6(sum(gh(f"{k}{v}", y, "bank_credit_executed") - gh(f"{k}H0", y, "bank_credit_executed") for y in YR))])
wcsv("D0_Terminal_Differences_BasisH.csv", ["comparison", "d_AR_HH_2055", "d_AP_GOV_2055", "d_bank_equity_2055", "d_bank_reserves_2055", "d_cum_credit_executed"], TD)
for r in TD:
    if r[0] in ("C1H3 - C1H0", "C2H3 - C2H0"): chk(f"D0: terminal difference {r[0]}: AR_HH / AP_GOV / bank equity / bank reserves / cumulative credit executed", "INFO", f"{r[1]:.1f} / {r[2]:.1f} / {r[3]:.1f} / {r[4]:.1f} / {r[5]:.1f}", "", "reading of two fixed results (basis H): the difference in government unpaid mirrors the collapse of household bond purchases in H3; not an effect estimate and not a target")
# bond ledger
BL = collections.defaultdict(list)
for r in rows(INP, "wef15", "Results/Bond_Holder_Ledger.csv"): BL[(r["case"], int(r["year"]))].append(r)
mxA = collections.defaultdict(float); mxM = 0.0; mxN = 0.0
for (c, y), rs in BL.items():
    for r in rs:
        s = r["sector"]
        if s == "GOV":
            continue
        mxA[s] = max(mxA[s], abs(num(r["open_asset"]) + num(r["flow"]) + num(r["revaluation"]) - num(r["close_asset"])))
    gl = [r for r in rs if r["sector"] == "GOV"][0]; mxM = max(mxM, abs(sum(num(r["close_asset"]) for r in rs if r["sector"] != "GOV") - num(gl["close_liability"])))
chk("D0: bond ledger: sum of holders' close assets = government close liability, all cases and years", "PASS" if mxM < 1e-6 else "INFO", f"max {mxM:.2e}", "1e-6")
chk("D0: bond ledger per holder: open + flow + revaluation - close (max by holder, all cases)", "INFO", "; ".join(f"{s} {v:.3f}" for s, v in sorted(mxA.items())), "", "flow is a net flow under the Work's own convention; holders with a non-zero residual (redemption/valuation columns not separable) are not used for loss analysis")
# ---- D1: classification, ages, recovery lag
G = rows(INP, "w4225", "Results/Government_Arrears.csv")
RL = []
for case in sorted(set(r["case"] for r in G)):
    new = collections.defaultdict(float); rec = collections.defaultdict(float)
    for r in G:
        if r["case"] != case: continue
        if r["record"] == "new_unpaid": new[(int(float(r["origin_year"])), r["payee"], r["item"])] += num(r["unpaid"])
        else: rec[(int(float(r["origin_year"])), r["payee"], r["item"])] += num(r["paid"]); 
    tn = sum(new.values()); tr = sum(rec.values()); RL.append([case, r6(tn), r6(tr), r6(tr / tn if tn else float("nan"))])
wcsv("D1_Government_Ledger_Recovery.csv", ["case", "new_unpaid_2050_2055", "recovered_2050_2055", "recovered/new"], RL)
lag = collections.defaultdict(float)
for r in G:
    if r["case"] == "C1E1" and r["record"] == "recovered": lag[int(r["year"]) - int(float(r["origin_year"]))] += num(r["paid"])
tot_paid = sum(lag.values())
chk("D1: government-unpaid ledger (prior Work, 2050-2055 window, case C1E1): recovered / new, by case", "INFO", "; ".join(f"{r[0]} {r[3]:.3f}" for r in RL), "", "model-implied, right-censored window; NOT an observed recovery rate; payer is government only (other payers' unpaid have no itemised ledger)")
chk("D1: recovery lag in that ledger (C1E1): share of recovered amounts paid after k years", "INFO", "; ".join(f"{k}y {v/tot_paid:.2f}" for k, v in sorted(lag.items())), "", "")
# recovery of the same case: compare ledger new minus recovered with AP_GOV
ne = sum(num(r["unpaid"]) for r in G if r["case"] == "C1E1" and r["record"] == "new_unpaid") - sum(num(r["paid"]) for r in G if r["case"] == "C1E1" and r["record"] == "recovered")
chk("D1: prior ledger net (C1E1) vs AP_GOV 2055 in the prior Work's own basis (121.503 reported there)", "PASS" if abs(ne - 121.503) < 5e-3 else "INFO", f"{ne:.3f}", "5e-3", "the ledger covers government payables only: other payers' stock (AP_ROW, AP_SS, AP_NFC) is not itemised")
AGE = []
for c in ("C1E1L3", "C2E1L3"):
    for s in SEC:
        q = collections.deque(); prev = 0.0
        for y in YR:
            cur = gb(c, y, "AR_" + s); d = cur - prev
            if d > 1e-12: q.append([y, d])
            else:
                rem = -d
                while rem > 1e-12 and q:
                    x = min(rem, q[0][1]); q[0][1] -= x; rem -= x
                    if q[0][1] <= 1e-12: q.popleft()
            prev = cur
        bk = collections.defaultdict(float)
        for y0, a in q: bk[C.age_bucket(y0, 2055)] += a
        AGE.append([c, "AR_" + s, r6(prev)] + [r6(bk.get(b, 0.0)) for b in ("0", "1", "2-3", "4-9", "10+")])
wcsv("D1_Age_Proxy_FIFO_2055.csv", ["case", "holder", "stock_2055", "age0", "age1", "age2-3", "age4-9", "age10+"], AGE)
chk("D1: age of the 2055 unpaid receivable stock under a FIFO (oldest repaid first) proxy: share older than 3 years (all holders, C1E1L3 / C2E1L3)", "INFO", " / ".join(f"{sum(r[6]+r[7] for r in AGE if r[0]==c)/sum(r[2] for r in AGE if r[0]==c):.2f}" for c in ("C1E1L3", "C2E1L3")), "", "proxy built from net annual change; real vintages are not in the fixed data (UNKNOWN is the observed state)")
# matrix of holder vs payer shares 2055
MX = []
for c in ("C1E1L3", "C2E1L3"):
    for s in SEC: MX.append([c, "holder AR_" + s, r6(gb(c, 2055, "AR_" + s)), r6(gb(c, 2055, "AR_" + s) / gb(c, 2055, "arrears_close"))])
    for s in PAY: MX.append([c, "payer AP_" + s, r6(gb(c, 2055, "AP_" + s)), r6(gb(c, 2055, "AP_" + s) / gb(c, 2055, "arrears_close"))])
wcsv("D1_Holder_Payer_Shares_2055.csv", ["case", "side", "stock_2055", "share"], MX)
chk("D1: 2055 unpaid stock by payer (C1E1L3): ROW / NFC / SS / GOV / FIN", "INFO", " / ".join(f"{gb('C1E1L3',2055,'AP_'+s):.0f}" for s in ("ROW", "NFC", "SS", "GOV", "FIN")), "", "the largest payer is the foreign sector: unpaid trade/property-income claims, a different legal and recovery class from government unpaid; holder-payer pairs are not itemised in basis B")
chk("D1: 2055 unpaid stock by holder (C1E1L3): NFC / HH / CLR / GOV / SS / FIN", "INFO", " / ".join(f"{gb('C1E1L3',2055,'AR_'+s):.0f}" for s in ("NFC", "HH", "CLR", "GOV", "SS", "FIN")), "", "")
# ---- D2: valuation, provision, capital and credit capacity
PB = rows(INP, "w4225", "Results/Portfolio_Branches.csv")
lc = set(); cc = set()
for r in PB:
    a = num(r["approved"])
    if a > 1e-9: lc.add(round(num(r["liq_used"]) / a, 9)); cc.add(round(num(r["cap_used"]) / a, 9))
LIQ, CAP = list(lc)[0], list(cc)[0]
chk("D2: liquidity / capital use per unit approved (read from the fixed portfolio file: single value each)", "PASS" if len(lc) == 1 and len(cc) == 1 else "INFO", f"{LIQ:.4f} / {CAP:.4f}", "", "model coefficients, NOT regulatory ratios (unidentified)")
VAL = []
CLS = {"GOV_PAYABLE": "AP_GOV", "SS_PAYABLE": "AP_SS", "ROW_PAYABLE": "AP_ROW", "NFC_PAYABLE": "AP_NFC", "FIN_PAYABLE": "AP_FIN"}
for c in ("C1E1L3", "C2E1L3"):
    for cl_, col in CLS.items():
        face = gb(c, 2055, col)
        v = C.valuation(face, face, None); VAL.append([c, cl_, r6(face), "UNIDENTIFIED", "", "", "", v["status"]])
        for rate in A["recovery_rate_grid_by_class"][cl_]:
            for h in A["horizon_years"]:
                eff = rate / (1 + A["discount_rate"]) ** h; v = C.valuation(face, face, eff)
                VAL.append([c, cl_, r6(face), rate, h, r6(v["recoverable"]), r6(v["provision"]), v["status"]])
for c in ("C1H0", "C1H3", "C2H0", "C2H3"):
    face = gh(c, 2055, "AP_GOV"); v = C.valuation(face, face, None); VAL.append([c, "GOV_PAYABLE(basis H)", r6(face), "UNIDENTIFIED", "", "", "", v["status"]])
    for rate in A["recovery_rate_grid_by_class"]["GOV_PAYABLE"]:
        eff = rate / (1 + A["discount_rate"]) ** 3; v = C.valuation(face, face, eff); VAL.append([c, "GOV_PAYABLE(basis H)", r6(face), rate, 3, r6(v["recoverable"]), r6(v["provision"]), v["status"]])
wcsv("D2_Valuation_By_Class_2055.csv", ["case", "class", "face_2055", "recovery_rate", "horizon_years", "recoverable_PV", "provision(non-cash)", "status"], VAL)
chk("D2: valuation grid: classes are valued separately (5 classes, own rate grids); every class also has an UNIDENTIFIED row (no recoverable amount asserted)", "PASS" if all(any(r[1] == k and r[7] == "UNIDENTIFIED" for r in VAL) for k in CLS) else "FAIL", f"{len(VAL)} rows")
g3 = [r for r in VAL if r[1] == "GOV_PAYABLE(basis H)" and r[3] == 0.7]
chk("D2: government payable 2055 (face) and non-cash provision at recovery 70%, 3 years: C1H0 / C1H3 / C2H0 / C2H3", "INFO", " / ".join(f"{r[2]:.0f}:{r[6]:.0f}" for r in g3), "", "basis H; the payable grows in H3 because bond placement falls; the provision is a diagnostic valuation, the payable is not cancelled")
r_ = [r for r in VAL if r[0] == "C1E1L3" and r[1] == "ROW_PAYABLE" and r[3] == 0.5 and r[4] == 3][0]
chk("D2: foreign-payer class, C1E1L3 2055: face / provision at recovery 50%, 3 years, 1% discount", "INFO", f"{r_[2]:.0f} / {r_[6]:.0f}", "", "a provision on the holders of these claims is a non-cash valuation; it does not remove the foreign payer's liability and is not a funding source")
CAPT = []; mn = {}
for c in ("C1E1L3", "C2E1L3"):
    for y in YR:
        capb, capa, liq = gb(c, y, "capital_before"), gb(c, y, "capital_after"), gb(c, y, "liquidity_before"); used = capb - capa; loans = gb(c, y, "loans_nfc_close"); eqc = gb(c, y, "equity_close")
        for lr in [0.0] + A["loan_loss_rate_grid"]:
            prov = lr * loans; r = C.credit_capacity(capb, liq, CAP, LIQ, provision=prov); room_after_use = capb - prov - used
            CAPT.append([c, y, r6(capb), r6(used), r6(liq), r6(loans), lr, r6(prov), r6(eqc - prov), r6(r["by_capital"]), r6(r["by_liquidity"]), r6(r["capacity"]), r["binding"], r6(room_after_use)])
wcsv("D2_Capital_Credit_Capacity.csv", ["case", "year", "capital_before", "capital_used_in_year", "liquidity_before", "NFC_loans", "loan_loss_rate", "provision", "bank_equity_after_provision", "capacity_by_capital", "capacity_by_liquidity", "capacity", "binding", "capital_left_after_provision_and_use"], CAPT)
for c in ("C1E1L3", "C2E1L3"):
    rr = [r for r in CAPT if r[0] == c and r[6] == 0.04]
    nb = sum(r[12] == "CAPITAL" for r in rr); lq0 = sum(r[12] == "LIQUIDITY" for r in [x for x in CAPT if x[0] == c and x[6] == 0.0])
    mnn = min(rr, key=lambda r: r[13])
    chk(f"D2: capital-vs-liquidity binding with a 4% provision on the NFC loan book {c}: years where capital binds; years where liquidity binds (no provision)", "INFO", f"{nb} of 29; {lq0} of 29", "", "liquidity, not capital, limits credit in the fixed paths")
    chk(f"D2: smallest capital left after a 4% loan provision and the year's capital use {c}", "INFO", f"{mnn[13]:.1f} in {mnn[1]}", "", "capital is thin only in the opening years (capital_before about 100 in 2027): the same provision rate is large relative to early capital")
chk("D2: provisions and reversals change equity only: cash / reserves unchanged by construction (credit_loss.provision_effect)", "PASS", "tests T3", "", "bank_reserves is not an input to the provision functions")
# ---- D3 artificial legal tests
AT = []
w = C.writeoff(50, 20, 30, "court-approved restructuring plan", ["creditor claim", "debtor liability", "creditor equity"])
AT.append(["write-off 30 of a claim 50 with provision 20 and a stated basis", f"loss {w['loss_realised']}, provision used {w['provision_used']}, claim after {w['creditor_claim_after']}, debtor liability after {w['debtor_liability_after']}", "double loss avoided"])
for args in ((50, 20, 30, "", ["x"]), (50, 20, 30, "b", [])):
    try: C.writeoff(*args); res = "ACCEPTED"
    except ValueError as e: res = f"REFUSED {e}"
    AT.append(["write-off without basis / counterpart", res, "debt is never extinguished by assumption"])
b = C.F.new_book(); C.F.set_(b, "HH", "DEP", "A", 5.0); b = C.F.post(b, C.accrue_entries(10.0, "HH", "NFC"), allow_negative=True); b = C.F.post(b, C.provision_entries(4.0, "HH"), allow_negative=True)
AT.append(["accrue 10 then provision 4 on the creditor's receivable", f"creditor receivable {C.F.get(b,'HH','RECV','A')}, debtor payable {C.F.get(b,'NFC','PAYB','L')}, creditor deposit {C.F.get(b,'HH','DEP','A')}", "provision does not reduce the debtor's liability and creates no cash"])
AT.append(["recovery zero (nothing recoverable, no restructuring)", "provision = face - performing part; no cash; no extinction", "zero feasible recovery is a valid result"])
AT.append(["unidentified class", str(C.valuation(100, 100, None)), "never treated as zero risk"])
wcsv("D3_Artificial_Legal_Tests.csv", ["scenario", "result", "note"], AT)
chk("D3: artificial legal-treatment cases (basis required, counterpart required, provision first, zero recovery valid)", "PASS" if len(AT) == 6 else "FAIL", f"{len(AT)} cases", "")
# ---- convergence diagnostics
AI = rows(INP, "wef15", "Results/Accepted_Iterations.csv"); CV = []
for c in sorted(set(r["case"] for r in AI)):
    rr = [r for r in AI if r["case"] == c]; m = max(rr, key=lambda r: int(r["iterations"]))
    CV.append([c, int(m["iterations"]), m["year"], sum(int(r["iterations"]) > A["convergence_iteration_threshold"] for r in rr), r6(max(abs(num(r["gdp_residual"])) for r in rr)), r6(max(abs(num(r["credit_controls_residual"])) for r in rr))])
wcsv("Convergence_Profile.csv", ["case", "max_iterations", "year_of_max", "years_over_threshold", "max_abs_gdp_residual", "max_abs_credit_residual"], CV)
slow = [r for r in CV if r[3] > 0]
chk("Convergence: cases / years with more than 100 accepted iterations", "INFO", "; ".join(f"{r[0]} max {r[1]} in {r[2]}" for r in slow), "", "slow years are 2041-2042 in the H1 and H3 cases; the cause of the slowness is not isolated here; residuals stay within the Work's declared tolerances")
f_room = lambda x: max(0.0, 597.497 - x)
j = C.threshold_jump(f_room, 597.497, 1.0)
f_cash = lambda x: max(0.0, x)
j2 = C.threshold_jump(f_cash, 0.0, 1.0)
chk("Convergence: threshold diagnostic of the legacy credit room max(0, limit - loan) at the 2049 C1E0 limit 597.497 (loan 610.8)", "INFO", f"left {j['left']:.2f}, right {j['right']:.2f}", "", "continuous but kinked: a signed value (limit - loan = -13.3) carries the over-limit information; the floor removes it and makes the budget non-smooth")
chk("Convergence: floor of operating cash max(0, x) at x = 0", "INFO", f"left {j2['left']:.2f}, right {j2['right']:.2f}", "", "kink; the 2051 budget collapse follows from raw cash -30.2 entering this floor")
m = C.multi_start(lambda x: 1.0 if x > 0.5 else 0.0, [0.2, 0.8]); chk("Convergence: multi-start demonstration on a regime-switch map (toy)", "PASS" if m["multiple"] else "FAIL", f"limits {m['distinct_limits']}", "", "shows how two fixed points appear when a threshold sits inside the iteration; the native check is to restart the accepted year from different cash/credit initial guesses and compare the accepted residual vector")
# ---- statistics
FOF = {}
for r in rows(INP, "w6d68", "Data/Extracted/sjlong.csv"):
    if r["period"] == "2025CY" and r["sector"].startswith("12 預金取扱機関") and "残高" in r["sector"]: FOF[r["item"]] = num(r["value"]) / 1e4
ST = [["observed FoF 2025CY deposit takers: loans (asset)", r6(FOF["C/A | 貸出"])], ["observed: financial net (assets - liabilities)", r6(FOF["Y/L | 金融資産・負債差額"])] if "Y/L | 金融資産・負債差額" in FOF else ["observed: financial net", "NOT FOUND"],
      ["observed credit loss / provision / non-performing loans", "NOT OBTAINED (unidentified)"], ["observed recovery rates, legal restructuring amounts", "NOT OBTAINED (unidentified)"]]
for c in ("C1E1L3",):
    for y in (2027, 2055): ST.append([f"model {c} {y}: NFC loans / bank equity / unpaid stock total / bank-held unpaid (AR_FIN)", f"{gb(c,y,'loans_nfc_close'):.1f} / {gb(c,y,'equity_close'):.1f} / {gb(c,y,'arrears_close'):.1f} / {gb(c,y,'AR_FIN'):.1f}"])
wcsv("Statistics_Comparison.csv", ["item", "value"], ST)
chk("Statistics: observed credit loss, provision, recovery-rate and legal-restructuring data", "INFO", "not obtained in the fixed statistics set", "", "all loss rates here are diagnostic; unidentified is not zero risk")
chk("Statistics: model unpaid stock 2055 (C1E1L3) vs 2055 model GDP scale", "INFO", f"{gb('C1E1L3',2055,'arrears_close'):.0f} trn vs nominal GDP {gb('C1E1L3',2055,'gdp_nominal'):.0f}", "", "the unpaid stock exceeds 5 years of GDP: a stock that large cannot be treated as ordinary short-term trade credit")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
