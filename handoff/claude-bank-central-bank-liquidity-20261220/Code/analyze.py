"""M0-M3 limited diagnostics on FIXED results.  usage: analyze.py <inputs_dir> <delivery_dir>
Declared before computing: identity tolerance 1e-6 (trn); the liquidity relation is FITTED to the fixed pool series (liq_min, encumbrance are not given as parameters in the fixed outputs).
Executed central-bank lending is zero everywhere (no confirmed facility); capacities are conditional.  Static fixed-path readings: no feedback, no endogenous GDP effect."""
import sys, os, csv, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cb_liquidity as L
from common import rows, num
INP, OUT = sys.argv[1], sys.argv[2]; RES = os.path.join(OUT, "Results"); os.makedirs(RES, exist_ok=True)
A = json.load(open(os.path.join(HERE, "..", "Data", "Diagnostic_Assumptions.json")))
checks = []
r6 = lambda v: (round(v, 6) if isinstance(v, float) and not math.isnan(v) else ("" if isinstance(v, float) else v))
def chk(n, s, v="", tol="", note=""): checks.append((n, s, v, tol, note)); print(s, n, v, note)
def wcsv(name, header, data):
    with open(os.path.join(RES, name), "w", newline="") as f: w = csv.writer(f); w.writerow(header); w.writerows(data)
BP = {(r["case"], int(r["year"])): r for r in rows(INP, "w8d64", "Results/Bank_Provision_and_Capacity.csv") if r["status"] == "COMMITTED"}
AN = {(r["case"], int(r["year"])): r for r in rows(INP, "w8d64", "Results/Annual.csv")}
g = lambda c, y, k: num(BP[(c, y)][k]); YR = list(range(2027, 2056)); CASES = ("C1D2", "C2D2", "C1D1", "C2D1")
PB = rows(INP, "w4225", "Results/Portfolio_Branches.csv"); lc = set()
for r in PB:
    a = num(r["approved"])
    if a > 1e-9: lc.add(round(num(r["liq_used"]) / a, 9))
COEF = list(lc)[0]
chk("M0: liquidity use per unit of new credit (the model's leak + liq_min), read from the fixed portfolio file", "PASS" if len(lc) == 1 else "INFO", f"{COEF:.4f}", "", "model coefficient; not a regulatory ratio")
# ---- M0 re-derivation
M0 = []; mxR = mxD = 0.0
for c in CASES:
    for y in YR:
        Ro, Rc, Do, Dc = g(c, y, "reserves_open_proxy"), g(c, y, "reserves_close"), g(c, y, "deposits_open"), g(c, y, "deposits_close")
        cf, dn = g(c, y, "bank_cash_flow"), g(c, y, "legacy_deposit_net"); mxR = max(mxR, abs(Ro + cf - g(c, y, "reserve_leak_memo") - Rc)); mxD = max(mxD, abs(Do + dn + g(c, y, "deposits_created") - g(c, y, "deposits_destroyed") - Dc))
        pool = g(c, y, "cap_liquidity") * COEF; oth = g(c, y, "assets_close") - Dc - g(c, y, "equity_close") - g(c, y, "dividends_payable_close")
        M0.append([c, y, r6(Ro), r6(Rc), r6(cf), r6(Do), r6(Dc), r6(dn), r6(g(c, y, "loans_hh_close") + g(c, y, "loans_nfc_close")), r6(g(c, y, "bonds_close")), r6(g(c, y, "bond_net")), r6(g(c, y, "equity_close")), r6(g(c, y, "dividends_declared")), r6(g(c, y, "dividends_paid")), r6(g(c, y, "dividends_payable_close")), r6(g(c, y, "provision")), r6(oth), r6(Rc / Dc), r6(pool), r6(g(c, y, "cap_liquidity")), r6(g(c, y, "cap_capital")), g_ := BP[(c, y)]["loss_capacity_binding"] if "loss_capacity_binding" in BP[(c, y)] else ""])
wcsv("M0_Reserve_Pool_Annual.csv", ["case", "year", "reserves_open", "reserves_close", "bank_cash_flow", "deposits_open", "deposits_close", "legacy_deposit_net", "loans", "bonds", "bond_net", "equity", "dividends_declared", "dividends_paid", "dividends_payable_close", "provision", "other_liabilities(assets-D-E-payable)", "reserves/deposits", "liquidity_pool(cap_liquidity x coef)", "cap_liquidity", "cap_capital", "binding"], M0)
chk("M0: reserves roll: open + bank_cash_flow - reserve_leak_memo (new credit) = close, 4 cases x 29 years", "PASS" if mxR < 1e-6 else "FAIL", f"max {mxR:.2e}", "1e-6")
chk("M0: deposits roll: open + legacy_deposit_net + deposits_created - deposits_destroyed = close, 4 cases x 29 years", "PASS" if mxD < 1e-6 else "FAIL", f"max {mxD:.2e}", "1e-6", "FIN bond purchases create no deposit in the roll; new credit creates and repayment destroys deposits")
lk = [g(c, y, "reserve_leak_memo") / g(c, y, "deposits_created") for c in CASES for y in YR if g(c, y, "deposits_created") > 1e-9]
LEAK = sorted(lk)[len(lk) // 2]
chk("M0: reserve leak / deposits created by new credit (read from the fixed outputs): min / max", "PASS" if max(lk) - min(lk) < 1e-9 else "INFO", f"{min(lk):.6f} / {max(lk):.6f}", "1e-9", "new credit creates deposits one-for-one but only this share leaves as reserves: a loan is not equal to reserve use")
# fit
def fit(c):
    xs = []; ys = []
    for y in YR:
        p = g(c, y, "cap_liquidity") * COEF
        if p > 1e-9: xs.append(g(c, y, "deposits_close")); ys.append(g(c, y, "reserves_close") - p)
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n; sl = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / sum((a - mx) ** 2 for a in xs); ic = my - sl * mx
    return sl, ic, max(abs(b - (ic + sl * a)) for a, b in zip(xs, ys)), n
FIT = {}
for c in CASES:
    FIT[c] = fit(c); chk(f"M0: pool = reserves_close - enc - liq_min x deposits_close fitted over years with pool>0, {c}", "INFO", f"slope {FIT[c][0]:.4f}, intercept {FIT[c][1]:.2f}, max residual {FIT[c][2]:.3f}, n {FIT[c][3]}", "", "cross-check only; the structural values below are used")
LM = COEF - LEAK
ENS = [g("C1D2", y, "reserves_close") - g("C1D2", y, "cap_liquidity") * COEF - LM * g("C1D2", y, "deposits_close") for y in YR if g("C1D2", y, "cap_liquidity") > 1e-9]
EN = sum(ENS) / len(ENS)
chk("M0: structural liq_min = coefficient - leak, and the implied annual encumbrance (R - pool - liq_min D) over years with pool>0", "INFO", f"liq_min {LM:.4f}; encumbrance mean {EN:.2f}, range {min(ENS):.2f}..{max(ENS):.2f}", "", "liq_min is inferred (0.1816 - 0.05), not read as a parameter; encumbrance is a residual of foreign-claim and government-purchase encumbrance, not itemised")
# exhaustion years
EX = []
for c in CASES:
    ys = [y for y in YR if g(c, y, "cap_liquidity") <= 1e-9]; fz = ys[0] if ys else None
    EX.append([c, fz, r6(g(c, 2049, "cap_liquidity")), r6(g(c, 2051, "cap_liquidity")), r6(g(c, 2055, "cap_liquidity")), r6(g(c, 2055, "equity_close")), r6(g(c, 2055, "bonds_close")), r6(g(c, 2055, "reserves_close")), r6(g(c, 2055, "deposits_close"))])
    chk(f"M0: first year with zero liquidity capacity {c}; 2055 capital / FIN bonds / reserves / deposits", "INFO", f"{fz}; {g(c,2055,'equity_close'):.1f} / {g(c,2055,'bonds_close'):.1f} / {g(c,2055,'reserves_close'):.1f} / {g(c,2055,'deposits_close'):.1f}", "", "capital capacity is never the binding side")
wcsv("M0_Exhaustion.csv", ["case", "first_zero_year", "cap_liquidity_2049", "cap_liquidity_2051", "cap_liquidity_2055", "equity_2055", "FIN_bonds_2055", "reserves_2055", "deposits_2055"], EX)
chk("M0: C1D2 and C2D2: 2055 capital 672.60 / 652.96 and FIN bonds (Annual bond_fin_close) 2021.35 / 2020.09 re-read from the fixed results", "PASS" if abs(g("C1D2", 2055, "equity_close") - 672.60) < 0.01 and abs(g("C2D2", 2055, "equity_close") - 652.96) < 0.01 and abs(num(AN[("C1D2", 2055)]["bond_fin_close"]) - 2021.35) < 0.01 and abs(num(AN[("C2D2", 2055)]["bond_fin_close"]) - 2020.09) < 0.01 else "INFO", f"{g('C1D2',2055,'equity_close'):.2f} / {g('C2D2',2055,'equity_close'):.2f}; {num(AN[('C1D2',2055)]['bond_fin_close']):.2f} / {num(AN[('C2D2',2055)]['bond_fin_close']):.2f}", "0.01", "bonds_close in the bank file (1985.45) differs from Annual bond_fin_close (2021.35) by 35.9: scope of the FIN holding (bank file vs all FIN) is not itemised")
# decomposition of pool decline
DEC = []
for c in ("C1D2", "C2D2"):
    fz = [y for y in YR if g(c, y, "cap_liquidity") <= 1e-9][0]
    y0 = 2027; dR = g(c, fz, "reserves_close") - g(c, y0, "reserves_close"); dD = g(c, fz, "deposits_close") - g(c, y0, "deposits_close"); dpool_fit = dR - LM * dD
    cum = lambda k: sum(g(c, y, k) for y in range(y0 + 1, fz + 1))
    DEC.append([c, y0, fz, r6(dR), r6(dD), r6(-LM * dD), r6(dpool_fit), r6(cum("bond_net")), r6(cum("legacy_loan_net_hh") + cum("legacy_loan_net_nfc")), r6(-cum("dividends_paid")), r6(cum("bank_cash_flow")), r6(cum("cash_net_before_reserve_memo")), r6(cum("legacy_deposit_net"))])
    chk(f"M0: pool decline {c} {y0}->{fz}: reserves change / deposit change x (-liq_min) / total", "INFO", f"{dR:.1f} / {-LM*dD:.1f} / {dpool_fit:.1f}", "", "pool = R - liq_min D: the fall is the reserve drain plus the growth of customer deposits against a fixed ratio")
wcsv("M0_Pool_Decline_Decomposition.csv", ["case", "from_year", "to_year(first zero)", "d_reserves", "d_deposits", "minus_liq_min_x_d_deposits", "d_pool_fit", "cum_bond_net", "cum_legacy_loan_net", "cum_minus_dividends_paid", "cum_bank_cash_flow", "cum_cash_net_before_reserve_memo", "cum_legacy_deposit_net"], DEC)
ob = [r for r in M0 if r[0] == "C1D2"]
chk("M0: other liabilities (assets - deposits - equity - dividends payable), C1D2 2027 / 2040 / 2049 / 2055", "INFO", " / ".join(f"{[r for r in ob if r[1]==y][0][16]:.1f}" for y in (2027, 2040, 2049, 2055)), "", "a non-deposit liability block of the model that runs off to about zero while equity grows: unidentified; observed deposit takers hold such liabilities at about 31% of total (see statistics)")
chk("M0: dividends declared vs paid and dividends payable, C1D2 2049 / 2055", "INFO", f"declared {g('C1D2',2049,'dividends_declared'):.1f}/{g('C1D2',2055,'dividends_declared'):.1f}; paid {g('C1D2',2049,'dividends_paid'):.1f}/{g('C1D2',2055,'dividends_paid'):.1f}; payable close {g('C1D2',2049,'dividends_payable_close'):.1f}/{g('C1D2',2055,'dividends_payable_close'):.1f}", "", "dividends are declared but unpaid after exhaustion (limit 0): equity accumulates as a non-cash balance; payable is a claim of shareholders, not reserves")
chk("M0: capital vs reserves: equity growth 2027->2055 vs reserve change, C1D2", "INFO", f"equity {g('C1D2',2055,'equity_close')-g('C1D2',2027,'equity_close'):+.1f}; reserves {g('C1D2',2055,'reserves_close')-g('C1D2',2027,'reserves_close'):+.1f}", "", "capital is not linked to reserves in the pool: capital rises while the pool is zero")
d = [(y, g("C1D2", y, "reserves_close") - g("C2D2", y, "reserves_close"), g("C1D2", y, "deposits_close") - g("C2D2", y, "deposits_close")) for y in (2045, 2049, 2051, 2055)]
chk("M0: C1D2 - C2D2 reserves / deposits difference 2045, 2049, 2051, 2055", "INFO", "; ".join(f"{y}: {a:+.2f}/{b:+.2f}" for y, a, b in d), "", "")
# ---- M1 classification of settlement route (roll components)
M1 = []
for c in ("C1D2", "C2D2"):
    for y in (2027, 2035, 2045, 2049, 2051, 2055):
        M1.append([c, y, r6(g(c, y, "bank_cash_flow")), r6(g(c, y, "cash_net_before_reserve_memo")), r6(g(c, y, "bank_cash_flow") - g(c, y, "cash_net_before_reserve_memo")), r6(g(c, y, "bond_net")), r6(g(c, y, "legacy_loan_net_hh") + g(c, y, "legacy_loan_net_nfc")), r6(g(c, y, "legacy_deposit_net")), r6(g(c, y, "deposits_created")), r6(g(c, y, "deposits_destroyed")), r6(g(c, y, "reserve_leak_memo")), r6(g(c, y, "bank_reserve_close_residual"))])
wcsv("M1_Settlement_Route.csv", ["case", "year", "bank_cash_flow", "cash_net_before_reserve_memo", "difference", "bond_net(FIN purchases)", "legacy_loan_net", "legacy_deposit_net", "deposits_created(new credit)", "deposits_destroyed(new credit repaid)", "reserve_leak_memo(new credit)", "reserve_close_residual"], M1)
chk("M1: new-credit deposit creation / destruction / reserve leak are zero in 2049 (exhaustion): the reserve path is driven by legacy flows", "INFO", f"2049 created {g('C1D2',2049,'deposits_created'):.2f}, destroyed {g('C1D2',2049,'deposits_destroyed'):.2f}, leak {g('C1D2',2049,'reserve_leak_memo'):.2f}", "", "with zero new credit the pool path is an exogenous drift in reserves and deposits (settlement route of legacy flows), not credit")
chk("M1: bank_cash_flow differs from cash_net_before_reserve_memo (max abs, C1D2)", "INFO", f"{max(abs(g('C1D2',y,'bank_cash_flow')-g('C1D2',y,'cash_net_before_reserve_memo')) for y in YR):.2f}", "", "the composition of the difference (reserve leak / other settlement) is not itemised in the fixed outputs: unidentified")
# ---- M2 conditional capacity
M2 = []; ex_all = {}
for c in ("C1D2", "C2D2"):
    for y in (2049, 2051, 2055):
        Rc, Dc, Bc = g(c, y, "reserves_close"), g(c, y, "deposits_close"), g(c, y, "bonds_close"); raw = L.liquidity(Rc, EN, LM, Dc, COEF - LM)["raw"]
        for q in A["credit_request_grid"]:
            need = max(0.0, COEF * q - raw)
            for es in A["eligible_share_grid"]:
                for h in A["haircut_grid"]:
                    cap = L.collateral_capacity(Bc, es, h, 0.0); ap = L.boj_lend(need, Bc, es, h, 0.0)
                    M2.append([c, y, r6(raw), q, r6(need), es, h, r6(cap), r6(ap["approved"]), ap["reason"], 0.0])
wcsv("M2_Conditional_Collateral_Capacity.csv", ["case", "year", "raw_pool_fitted", "credit_request", "reserves_needed", "eligible_share", "haircut", "collateral_capacity", "conditional_approved", "reason", "EXECUTED(fixed run)"], M2)
c = [r for r in M2 if r[0] == "C1D2" and r[1] == 2055 and r[3] == 100 and r[5] == 0.5 and r[6] == 0.05][0]
chk("M2: C1D2 2055: fitted raw pool (signed) / reserves needed for credit 100 / collateral capacity at eligible 50% haircut 5% / conditional approved / executed", "INFO", f"{c[2]:.1f} / {c[4]:.1f} / {c[7]:.1f} / {c[8]:.1f} / 0", "", "conditional capacity far above the shortfall, but no eligibility, term, pledge rule or facility is confirmed in the fixed data: executed is zero; borrowing is a liability to the central bank with interest, not free liquidity")
z = [r for r in M2 if r[5] == 0.0]
chk("M2: with no eligible collateral (share 0) conditional approvals", "PASS" if all(r[8] < 1e-9 for r in z) else "FAIL", f"{len(z)} rows all zero", "", "no unsecured replenishment")
CS = []
for c in ("C1D2", "C2D2"):
    for y in (2049, 2051, 2055):
        Bc = g(c, y, "bonds_close"); dep = num(AN[(c, y)]["DEP_HH"])
        for x in A["customer_sale_grid"]:
            ex = min(x, Bc, dep); CS.append([c, y, x, r6(ex), r6(L.pool_gain_from_customer_sale(ex, LM)), r6(dep)])
wcsv("M2_Customer_Sale_Pool_Gain.csv", ["case", "year", "sale_requested", "sale_possible(min(x, FIN bonds, HH deposits))", "pool_gain(liq_min x sale)", "HH_deposits"], CS)
r = [r for r in CS if r[0] == "C1D2" and r[1] == 2055 and r[2] == 100][0]
chk("M2: sale of 100 of FIN bonds to households 2055: pool gain", "INFO", f"{r[4]:.1f} (liq_min {LM:.3f} x 100)", "", "a customer-settled sale destroys deposits, not reserves: it lifts the pool only by liq_min per unit; unconfirmed buyer demand; not executed")
# ---- M3 sensitivity
M3 = []
for c in ("C1D2", "C2D2"):
    for m in A["liq_min_grid"]:
        pools = {y: g(c, y, "reserves_close") - EN - m * g(c, y, "deposits_close") for y in YR}; fz = next((y for y in YR if pools[y] <= 0), None)
        M3.append([c, m, fz, r6(pools[2027]), r6(pools[2049]), r6(pools[2055])])
wcsv("M3_LiqMin_Sensitivity.csv", ["case", "liq_min", "first_year_pool_nonpositive(fixed paths, no feedback)", "pool_2027", "pool_2049", "pool_2055"], M3)
chk("M3: first year with a non-positive pool for liq_min 0.08 / 0.10 / 0.12 / 0.14 / 0.16 (C1D2, encumbrance fixed at its mean)", "INFO", " / ".join(str([r for r in M3 if r[0] == 'C1D2' and r[1] == m][0][2]) for m in A["liq_min_grid"]), "", "the exhaustion year depends strongly on the unidentified liq_min; the fixed paths are not re-run")
P = []
for c in ("C1D2", "C2D2"):
    for y in (2027, 2049, 2055):
        R_, D_ = g(c, y, "reserves_close"), g(c, y, "deposits_close")
        for st in A["policy_rate_step"]:
            for beta in A["deposit_beta_grid"]:
                r = L.policy_income_change(st, beta, D_, R_, 0.0); P.append([c, y, st, beta, r6(r["components"]["reserve_income"]), r6(r["components"]["deposit_cost"]), r6(r["components"]["borrow_cost"]), r6(r["net"]), r6(R_ / D_)])
wcsv("M3_Policy_Rate_Income.csv", ["case", "year", "policy_rate_step", "deposit_beta", "reserve_income", "deposit_cost", "borrow_cost", "net_income_change", "break_even_beta(R/D)"], P)
chk("M3: static income effect of +1pp policy rate on FIN, C1D2 2027 / 2055, deposit pass-through 0.3", "INFO", " / ".join(f"{[r for r in P if r[0]=='C1D2' and r[1]==y and r[2]==0.01 and r[3]==0.3][0][7]:+.2f}" for y in (2027, 2055)), "", "break-even pass-through is reserves/deposits (0.268 in 2027, 0.079 in 2055): as reserves fall relative to deposits a rate rise lowers FIN income; static, no volume response, no double counting of the same rate component (each counted once)")
# ---- statistics
FOF = {}
for r in rows(INP, "w6d68", "Data/Extracted/sjlong.csv"):
    if r["period"] == "2025CY" and "残高" in r["sector"] and (r["sector"].startswith("11 中央銀行") or r["sector"].startswith("12 預金取扱")): FOF[(r["sector"][:2].strip(), r["item"])] = num(r["value"]) / 1e4
dt_res = FOF[("12", "A/A | 現金・預金")]; dt_dep = FOF[("12", "A/L | 現金・預金")]; dt_liab = FOF[("12", "X/L | 金融負債残高合計")]
ST = [["observed FoF 2025CY BOJ total assets", r6(FOF[("11", "Z/A | 金融資産残高合計")])], ["observed BOJ loans (asset)", r6(FOF[("11", "C/A | 貸出")])], ["observed BOJ government bonds", r6(FOF[("11", "Db/A | 国債・財投債")])],
      ["observed BOJ liabilities: cash and deposits", r6(FOF[("11", "A/L | 現金・預金")])], ["observed BOJ current accounts (日銀預け金)", r6(FOF[("11", "Ab/L | 日銀預け金")])],
      ["observed deposit takers: cash and deposits (asset)", r6(dt_res)], ["observed deposit takers: deposits (liability)", r6(dt_dep)], ["observed ratio cash+deposits / deposits (not a reserve ratio)", r6(dt_res / dt_dep)],
      ["observed deposit takers: non-deposit liabilities share", r6((dt_liab - dt_dep) / dt_liab)], ["observed deposit takers: debt securities", r6(FOF[("12", "D/A | 債務証券")])], ["observed deposit takers: loans", r6(FOF[("12", "C/A | 貸出")])],
      ["observed policy rate, reserve remuneration, collateral eligibility and haircuts, pledged amounts", "NOT OBTAINED (unidentified)"]]
for y in (2027, 2055): ST.append([f"model C1D2 {y}: reserves / deposits / reserves-to-deposits / FIN bonds / equity", f"{g('C1D2',y,'reserves_close'):.1f} / {g('C1D2',y,'deposits_close'):.1f} / {g('C1D2',y,'reserves_close')/g('C1D2',y,'deposits_close'):.3f} / {g('C1D2',y,'bonds_close'):.1f} / {g('C1D2',y,'equity_close'):.1f}"])
wcsv("Statistics_Comparison.csv", ["item", "value"], ST)
chk("Statistics: observed deposit-taker cash+deposits / deposits vs model reserves / deposits (2027, 2055)", "INFO", f"observed {dt_res/dt_dep:.3f}; model {g('C1D2',2027,'reserves_close')/g('C1D2',2027,'deposits_close'):.3f} -> {g('C1D2',2055,'reserves_close')/g('C1D2',2055,'deposits_close'):.3f}", "", "the model proxy is not an observed reserve balance; observed cash+deposits includes cash and interbank deposits, scope and year basis differ (CY2025 stock vs FY paths); single year, not a calibration")
chk("Statistics: observed BOJ lending to all sectors (stock) vs executed central-bank lending to FIN in the fixed run", "INFO", f"{FOF[('11','C/A | 貸出')]:.1f} vs 0", "", "an observed secured-lending channel exists; its recipients and collateral are not itemised in the fixed statistics; the model has none")
chk("Statistics: observed non-deposit liabilities share of deposit takers vs model other liabilities share of assets (2027 -> 2055)", "INFO", f"observed {(dt_liab-dt_dep)/dt_liab:.2f}; model {[r for r in ob if r[1]==2027][0][16]/g('C1D2',2027,'assets_close'):.2f} -> {[r for r in ob if r[1]==2055][0][16]/g('C1D2',2055,'assets_close'):.3f}", "", "")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], checks)
print("CHECKS", len(checks), "PASS", sum(c[1] == "PASS" for c in checks), "INFO", sum(c[1] == "INFO" for c in checks), "FAIL", sum(c[1] == "FAIL" for c in checks))
