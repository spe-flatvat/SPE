"""Deterministic diagnostics from fixed outputs only (no native re-run, no 97-series recompute). usage: analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv, ast, re, statistics, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, fixedpoint as F, fundalloc as A
inp, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); N = C.num
def w(name, rows, cols=None):
    cols = cols or list(rows[0].keys())
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f, lineterminator="\n"); wr.writerow(cols)
        for r in rows: wr.writerow([("" if r.get(c) is None else (repr(r[c]) if isinstance(r[c], float) else r[c])) for c in cols])
SV = C.rows(inp, "wk", "Results/Solver_2041.csv"); AN = C.rows(inp, "wk", "Results/Annual.csv"); DK = C.rows(inp, "wk", "Results/Debt_Key_Window.csv")
ANN = {(r["series"], int(r["year"])): r for r in AN}; DKW = {(r["series"], int(r["year"])): r for r in DK}
BOTH = "CAP_ON1_N3_BOTH_ANCHOR"; CASES = {"EXISTING": (BOTH, "CAP_ON1_N3_BOTH_ANCHOR"), "LOW_SEED": (BOTH, "DEBT_LOW_SEED_N3_BOTH"), "LOW_DAMPING": (BOTH, "DEBT_LOW_DAMPING_N3_BOTH")}
IT = collections.defaultdict(list)
for r in SV: IT[(r["series"], r["case"])].append(r)
DUE = N(DKW[(BOTH, 2041)]["inc_due_total"])
# ---- 1. per-iteration trajectory + flags ----
traj = []; flags = {}
for case in CASES:
    rr = IT[(BOTH, case)]; fl = []
    for r in rr:
        fg = F.active_flags(N(r["principal_payment_candidate"]), N(r["principal_request"]), N(r["cap_liquidity"]), N(r["firm_investment"])); fl.append(fg)
        g = ast.literal_eval(r["guess"]); pg = N(r["principal_guess"])
        traj.append(dict(case=case, iteration=int(r["iteration"]), real_gdp=N(r["real_gdp"]), desired_real=N(r["desired_real"]), firm_investment=N(r["firm_investment"]), principal_request=N(r["principal_request"]),
                         principal_payment_candidate=N(r["principal_payment_candidate"]), principal_guess=pg, credit_demand=N(r["credit_demand"]), credit_approval=N(r["credit_approval"]), cap_liquidity=N(r["cap_liquidity"]),
                         residual=N(r["residual"]), cash_residual=N(r["cash_residual"]), principal_funds_binding=fg[0], liquidity_clipped=fg[1], investment_zero=fg[2],
                         control_outside_feasible=F.infeasible_control(pg, 0.0, DUE), committed=r["committed"]))
    flags[case] = fl
w("Trajectory_2041.csv", traj)
sw = []
for case in CASES:
    s = F.regime_switches(flags[case]); rr = IT[(BOTH, case)]
    sw.append(dict(case=case, iterations=len(rr), n_regime_switches=len(s), switch_iterations=" ".join(str(rr[i]["iteration"]) for i in s),
                   first_infeasible_control_iteration=next((r["iteration"] for r in rr if F.infeasible_control(N(r["principal_guess"]), 0.0, DUE)), ""),
                   n_infeasible_control=sum(F.infeasible_control(N(r["principal_guess"]), 0.0, DUE) for r in rr), max_principal_guess=max(N(r["principal_guess"]) for r in rr), due=DUE,
                   min_real_gdp=min(N(r["real_gdp"]) for r in rr), max_residual=max(N(r["residual"]) for r in rr)))
w("Regime_Switches.csv", sw)
# ---- 2. fixed-point summary + vectors ----
fin = {c: IT[(BOTH, c)][-1] for c in CASES}; vec = {c: ast.literal_eval(fin[c]["guess"]) for c in CASES}; tgt = {c: ast.literal_eval(fin[c]["target"]) for c in CASES}
summ = []
for c in CASES:
    f = fin[c]; s = CASES[c][1]; ya = ANN[(s, 2041)]
    summ.append(dict(case=c, iterations=int(f["iteration"]), stop_residual=N(f["residual"]), cash_residual=N(f["cash_residual"]), real_gdp=N(f["real_gdp"]), capacity=N(ya["capacity"]), firm_investment=N(f["firm_investment"]),
                     principal_paid=N(f["principal_payment_candidate"]), principal_due=N(f["principal_request"]), credit_demand=N(f["credit_demand"]), credit_approval=N(f["credit_approval"]), cap_liquidity=N(f["cap_liquidity"]),
                     operating_cash=N(ya["D_nfc_operating_cash_raw"]), investment_budget=N(ya["D_nfc_investment_budget"]), I_firm_over_budget=N(ya["I_firm"]) / N(ya["D_nfc_investment_budget"]),
                     flags="/".join(str(v) for v in flags[c][-1]), max_abs_target_minus_guess=max(abs(a - b) for a, b in zip(vec[c], tgt[c]))))
w("Fixed_Point_Summary.csv", summ)
# name components by exact value match with exported fields
named = {0: "real_gdp(guess[0])", 11: "credit_approval/investment budget (matches approved)", 13: "principal_guess(matches)"}
cmp_ = []
for k in range(len(vec["EXISTING"])):
    a, b, d = vec["EXISTING"][k], vec["LOW_SEED"][k], vec["LOW_DAMPING"][k]
    nm = "UNNAMED"
    for lab, c in (("real_gdp", "real_gdp"), ("credit_approval", "credit_approval"), ("principal_guess", "principal_guess")):
        if all(abs(vec[cs][k] - N(fin[cs][c])) < 1e-6 for cs in CASES): nm = lab + "(value match to export)"
    cmp_.append(dict(component=k, name=nm, current=a, low_seed=b, low_damping=d, abs_current_vs_low_seed=abs(a - b), abs_current_vs_low_damping=abs(a - d)))
w("Solution_Vector_Compare.csv", cmp_)
# ---- 3. convergence tail / ill-conditioning ----
ct = []; dist_AD = max(abs(a - b) for a, b in zip(vec["EXISTING"], vec["LOW_DAMPING"]))
for c in CASES:
    res = [N(r["residual"]) for r in IT[(BOTH, c)]]; rate = F.tail_rate(res, 6); bd = F.distance_bound(res[-1], rate)
    ct.append(dict(case=c, last_residual=res[-1], tail_rate_median_last6=rate, linear_bound_distance_to_own_fixed_point=bd, observed_max_component_diff_current_vs_low_damping=dist_AD if c != "LOW_SEED" else None,
                   amplification_diff_over_max_stop_residual=(dist_AD / max(N(fin["EXISTING"]["residual"]), N(fin["LOW_DAMPING"]["residual"])) if c != "LOW_SEED" else None),
                   note="bound valid only if tail is a linear contraction; stop tolerance is residual-based"))
w("Convergence_Tail.csv", ct)
# ---- 4. funds allocation reproduction ----
fa = []
for c in CASES:
    f = fin[c]; s = CASES[c][1]; ya = ANN[(s, 2041)]; op = N(ya["D_nfc_operating_cash_raw"]); bud = N(ya["D_nfc_investment_budget"]); dem = N(f["credit_demand"]); cap = N(f["cap_liquidity"]); P = N(f["principal_payment_candidate"])
    funds = N(DKW[(BOTH, 2041)]["inc_funds_r2"]) if c == "EXISTING" else None
    funds_used = funds if funds is not None else (P if P < DUE - 1e-6 else None)   # binding case: funds == paid (inferred); non-binding & unknown -> None
    row = dict(case=c, operating_cash=op, due=DUE, paid_observed=P, funds_ex_borrowing=funds_used, funds_source=("exported inc_funds_r2" if funds is not None else ("inferred = paid (funds binding)" if funds_used is not None else "UNIDENTIFIED (>= due)")),
               credit_demand=dem, cap_liquidity=cap, budget_observed=bud)
    if funds_used is not None:
        r = A.existing_rule(op, DUE, funds_used, dem, cap); row.update(existing_investment_budget=r["investment"], existing_residual=r["investment"] - bud, existing_deferred=r["deferred"], existing_internal=r["internal"])
        sp = A.single_pool_rule(funds_used, DUE, dem, cap); row.update(single_pool_internal_DIAG=sp["internal"], single_pool_budget_DIAG=sp["investment"], single_pool_minus_existing_DIAG=sp["investment"] - r["investment"])
    else:
        r = A.existing_rule(op, DUE, DUE, dem, cap); row.update(existing_investment_budget=r["investment"], existing_residual=r["investment"] - bud, existing_deferred=r["deferred"], existing_internal=r["internal"],
                                                               single_pool_internal_DIAG=None, single_pool_budget_DIAG=None, single_pool_minus_existing_DIAG=None)
    fa.append(row)
d41 = DKW[(BOTH, 2041)]; ident = A.closing_deposit_identity(N(d41["inc_funds_r2"]), N(d41["inc_principal_paid"]), N(d41["credit_draw"]))
w("Funds_Allocation_2041.csv", fa)
w("Deposit_Identity_2041.csv", [dict(item="closing NFC deposit (exported)", value=N(d41["nfc_deposit_close"])), dict(item="funds_r2 - paid + credit_draw", value=ident), dict(item="residual", value=N(d41["nfc_deposit_close"]) - ident),
    dict(item="opening NFC deposit", value=N(d41["nfc_deposit_open"])), dict(item="funds_r2 minus opening deposit (exported)", value=N(d41["repayment_funds_minus_opening_deposits"])),
    dict(item="operating cash raw", value=N(d41["operating_cash_raw"])), dict(item="own funds left after full repayment (funds_r2 - due)", value=N(d41["inc_funds_r2"]) - N(d41["inc_due_total"])),
    dict(item="share of due covered by funds_r2", value=N(d41["inc_funds_r2"]) / N(d41["inc_due_total"]))])
# ---- 5. credit screen identity over all trial iterations ----
sc = []
for c in CASES:
    rr_ = IT[(BOTH, c)]; tail = [r for r in rr_ if N(r["residual"]) <= 1e-3]
    sc.append(dict(case=c, n_all=len(rr_), max_abs_approval_minus_min_demand_liquidity_all=max(abs(N(r["credit_approval"]) - min(N(r["credit_demand"]), N(r["cap_liquidity"]))) for r in rr_),
                   n_tail_residual_le_1e3=len(tail), max_abs_approval_minus_min_demand_liquidity_tail=max(abs(N(r["credit_approval"]) - min(N(r["credit_demand"]), N(r["cap_liquidity"]))) for r in tail),
                   max_paid_over_due=max(N(r["principal_payment_candidate"]) / N(r["principal_request"]) for r in rr_), final_firm_inv_over_budget=N(ANN[(CASES[c][1], 2041)]["I_firm"]) / N(ANN[(CASES[c][1], 2041)]["D_nfc_investment_budget"])))
w("Screen_Identity_Iterations.csv", sc)
# ---- 6. policy differences vs solver sensitivity ----
pol = []; ser = {"SQ": "CAP_ON1_SQ_ANCHOR", "F": "CAP_ON1_F_ANCHOR", "N3": "CAP_ON1_N3_ANCHOR", "N3_BOTH_current": BOTH, "N3_BOTH_low_seed": "DEBT_LOW_SEED_N3_BOTH", "N3_BOTH_low_damping": "DEBT_LOW_DAMPING_N3_BOTH"}
for y in range(2040, 2056):
    g = {k: N(ANN[(s, y)]["real_gdp"]) for k, s in ser.items()}
    row = dict(year=y, **{"gdp_" + k: v for k, v in g.items()})
    for k in ("SQ", "F", "N3"):
        row["policy_gap_N3_BOTH_minus_" + k + "_current"] = g["N3_BOTH_current"] - g[k]; row["policy_gap_N3_BOTH_minus_" + k + "_low_seed"] = g["N3_BOTH_low_seed"] - g[k]
    row["solver_gap_low_seed_minus_current"] = g["N3_BOTH_low_seed"] - g["N3_BOTH_current"]; row["solver_gap_low_damping_minus_current"] = g["N3_BOTH_low_damping"] - g["N3_BOTH_current"]
    row["policy_range_SQ_F_N3_BOTH_current"] = max(g["SQ"], g["F"], g["N3"], g["N3_BOTH_current"]) - min(g["SQ"], g["F"], g["N3"], g["N3_BOTH_current"])
    row["abs_solver_gap_over_policy_range"] = abs(row["solver_gap_low_seed_minus_current"]) / row["policy_range_SQ_F_N3_BOTH_current"] if row["policy_range_SQ_F_N3_BOTH_current"] else None
    row["rank_N3_BOTH_current"] = sorted((g[k] for k in ("SQ", "F", "N3", "N3_BOTH_current")), reverse=True).index(g["N3_BOTH_current"]) + 1
    row["rank_N3_BOTH_low_seed"] = sorted((g[k] for k in ("SQ", "F", "N3")) , reverse=True) and 1 + sum(g[k] > g["N3_BOTH_low_seed"] for k in ("SQ", "F", "N3"))
    pol.append(row)
w("Policy_vs_Solver_Gap.csv", pol)
# cumulative I_firm / capital end-state difference by branch
cap = []
for k, s in ser.items():
    if k.startswith("N3_BOTH"):
        cap.append(dict(series=k, I_firm_2041=N(ANN[(s, 2041)]["I_firm"]), I_firm_2042=N(ANN[(s, 2042)]["I_firm"]), capital_close_2041=N(ANN[(s, 2041)]["capital_close"]), capital_close_2042=N(ANN[(s, 2042)]["capital_close"]),
                        real_gdp_2042=N(ANN[(s, 2042)]["real_gdp"]), real_gdp_2055=N(ANN[(s, 2055)]["real_gdp"]), gg_debt_2055=N(ANN[(s, 2055)]["gg_debt"])))
w("Branch_Path_Summary.csv", cap)
# ---- 7. unidentified list ----
unid = [("repayment funds concept for LOW_SEED/LOW_DAMPING (inc_funds_r2)", "not exported for the two sensitivity series (Debt_Key_Window covers 4 CAP series only)"),
        ("bank reserves / deposits / signed free liquidity at screen for sensitivity cases", "not exported; cap_liquidity only"),
        ("guess-vector component names 1-10,12,14-27", "vector order not documented in fixed outputs; only value-matched components named"),
        ("stepper algorithm used for i>=65 (finance_mode FULL)", "implementation outside the fixed patch hunk"),
        ("TOL / CASH_TOL / PRICE_TOL constants", "defined outside the fixed patch hunk; stop residuals only observed"),
        ("existence and number of other fixed points / basin geometry", "finite trials (3 cases) cannot establish uniqueness or basin"),
        ("refinancing contract and use of new credit for repayment", "unidentified (Work inc_refinance_identified empty)"),
        ("why bank free liquidity differs between branches (cap_liquidity 0.001 vs 22.1)", "needs reserve/deposit state per iteration"),
        ("native re-evaluation of annual map at fixed opening state", "not executable here (staged inputs/runtime absent); fixed iteration log only")]
w("Unidentified.csv", [dict(item=a, reason=b) for a, b in unid])
# ---- 8. code trace ----
tr = []
for i, line in enumerate(open(C.path(inp, "wk", "Code/AgentYear.patch"), encoding="utf-8").read().split("\n"), 1):
    for pat, role in ((r'sensitivity == "LOW_SEED"', "initial real-GDP guess x0.8 (2041 only)"), (r"guess\[0\] \*= 0\.8", "seed scaling"), (r"damping = \.22", "damping .22 for first 64 iters of 2041 only"), (r"damping\*e", "Picard damped update"),
                      (r"assert credit_session\.s == audit_open_credit", "trial non-mutation audit"), (r"range\(1,1801 if hh_trial_restart else 401\)", "iteration cap 400 (1800 with household restart)"), (r"committed.*True", "commit marker at converged iteration"),
                      (r"finance_mode == \"FULL\" and i>=65", "stepper from iteration 65 (context line)"), (r"max\(map\(abs,errors\)\)<=TOL", "stop: residual<=TOL and expenditure/cash/price tolerances"), (r"credit_session\.discard", "non-converged: session discarded")):
        if re.search(pat, line): tr.append(dict(file=C.FIXED["wk"][1] + "Code/AgentYear.patch", commit=C.FIXED["wk"][0], line=i, role=role, text=line.strip()[:200])); break
w("Code_Trace.csv", tr)
print("analyze done", len(traj), len(tr))
