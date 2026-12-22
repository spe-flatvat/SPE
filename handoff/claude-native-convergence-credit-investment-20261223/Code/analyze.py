"""usage: analyze.py <inputs_dir> <out_dir>. Deterministic, fixed inputs only. Native internals not in the fixed originals stay UNIDENTIFIED."""
import sys, os, csv, json, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, convdiag as D
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def W(name, header, rws):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rws)
R8 = lambda rel: C.rows(inp, "w8", rel); fl = lambda x: float(x) if x not in ("", "nan", None) else 0.0
TOL = 1e-8
# ---- A. stall of the SQ-without-ROW 2042 solve (last 40 logged iterations of 1800)
Q = R8("Results/SQ_Initial_Rejected_2042.csv"); vec = [json.loads(r["residual_vector"]) for r in Q]
named = {k: [float(r[k]) for r in Q] for k in Q[0] if k.endswith("_residual") and k not in ("price_identity_residual", "wedge_residual") and Q[0][k] != ""}
rowsA = []
for r, v in zip(Q, vec):
    s = D.residual_stats(v); rowsA.append([r["iteration"], r["branch"], s["max_abs"], s["argmax"], v[13], v[1], v[3], v[4], v[22], float(r["cash_fiscal_delta"]), float(r["nominal_tax"]), float(r["public_balance"])])
W("Stall_History.csv", ["iteration", "branch", "max_abs_residual", "argmax_index", "res_13", "res_1", "res_3", "res_4", "res_22", "cash_fiscal_delta", "nominal_tax", "public_balance"], rowsA)
cls = D.classify_history(vec, TOL)
last = vec[-1]; comps = []
for i, x in enumerate(last):
    if abs(x) <= 1e-30: continue
    series = [v[i] for v in vec]; first = series[0]; rel = abs(x - first) / abs(x) if x else 0.0
    nm = [k for k, s in named.items() if abs(abs(s[-1]) - abs(x)) <= 1e-18 * 0 + 1e-15 * max(abs(x), 1e-300)]
    lg = [math.log(abs(a)) for a in series if abs(a) > 0]; slope = (lg[-1] - lg[0]) / (len(lg) - 1) if len(lg) > 1 else 0.0
    proj = (math.log(TOL / abs(x)) / slope) if (abs(x) > TOL and slope < 0) else None
    comps.append([i, ",".join(nm), x, abs(x) > TOL, rel, slope, proj])
W("Stall_Components.csv", ["index", "named_residual(value match)", "value_last", "above_tol_1e-8", "relative_change_over_window", "log_slope_per_iteration", "projected_extra_iterations_if_slope_persisted"], comps)
tax = [r[10] for r in rowsA]; pb = [r[11] for r in rowsA]; dl = [r[9] for r in rowsA]
ct = D.chatter_stats(tax); cp = D.chatter_stats(pb); cd = D.chatter_stats(dl)
rowsB = [["label", cls["label"], "classification of the 40 logged residual vectors against TOL=1e-8"], ["largest component index", D.residual_stats(last)["argmax"], "index 13 is the principal variable (principal_index=13 in Iterations_2041.csv)"], ["largest component value", D.residual_stats(last)["max_abs"], ""],
         ["largest component stationary (rel change <=1e-6)", cls["stationary_max_component"], ""], ["components above tolerance", len(cls["above_tol"]), ",".join(map(str, cls["above_tol"]))],
         ["tolerance (predeclared)", TOL, "w6 AgentYear.py TOL=1e-8; CASH_TOL=1e-8; PRICE_TOL=1e-12"], ["max residual over tolerance", D.residual_stats(last)["max_abs"] / TOL, "factor"],
         ["nominal_tax mean |step| per iteration", ct[0], f"relative spread of |step| {ct[1]:.3e}; sign changes {ct[2]} of {len(tax) - 2}; net change {ct[3]:.3e}"], ["public_balance mean |step| per iteration", cp[0], f"relative spread {cp[1]:.3e}; sign changes {cp[2]}; net {cp[3]:.3e}"],
         ["tax and balance move one-for-one", abs(ct[0] - cp[0]) <= 1e-6 * ct[0], "same constant-size sign-switching step in the fiscal block (chattering at a discontinuity, not contraction)"],
         ["cash_fiscal_delta min", min(dl), "finance-vector change per iteration; must be <=1e-8 (CASH_TOL) for acceptance"], ["cash_fiscal_delta max", max(dl), f"non-decaying: {min(dl) / 1e-8:.0f} times CASH_TOL at the minimum"], ["iterations logged", len(Q), "of ceiling 1800 (1761..1800)"],
         ["branch", ",".join(sorted(set(r["branch"] for r in Q))), "GDP capacity branch throughout the logged window"]]
W("Stall_Classification.csv", ["item", "value", "note"], rowsB)
# ---- B. 2041 branch family (initial multiplier) and the two-year principal ledger
An = R8("Results/Annual.csv"); AN = {(r["case"], int(r["year"])): r for r in An}; cases = sorted(set(r["case"] for r in An))
fam = []
for c in cases:
    a, b = AN[(c, 2041)], AN[(c, 2042)]
    fam.append([c, fl(a["principal_nfc"]), fl(a["I_firm"]), fl(a["approved_nfc"]), fl(a["executed_nfc"]), fl(a["demand_nfc"]), fl(a["principal_nfc"]) + fl(a["I_firm"]), fl(b["principal_nfc"]), fl(b["I_firm"]), fl(a["principal_nfc"]) + fl(b["principal_nfc"]), fl(b["unfunded_prior_uses"]), fl(a["real_gdp"]), fl(b["real_gdp"])])
W("Branch_Family_2041.csv", ["case", "principal_2041", "investment_2041", "approved_2041", "executed_credit_2041", "demand_2041", "principal_plus_investment_2041", "principal_2042", "investment_2042", "principal_2041_plus_2042", "unfunded_prior_uses_2042", "real_gdp_2041", "real_gdp_2042"], fam)
tri = [c for c in ("WC_ROW_BOTH", "WC_ROW_08", "WC_ROW_09")]; S = [[fl(AN[(c, 2041)]["principal_nfc"]), fl(AN[(c, 2041)]["I_firm"]), fl(AN[(c, 2041)]["approved_nfc"])] for c in tri]
cs = D.conserved_sum(S, [0, 1]); cum = [fl(AN[(c, 2041)]["principal_nfc"]) + fl(AN[(c, 2042)]["principal_nfc"]) for c in tri]
It = R8("Results/Iterations_2041.csv"); byc = collections.defaultdict(list)
for r in It: byc[r["case"]].append(r)
rowsI = []
for c in sorted(byc):
    v = byc[c]; sv = collections.Counter(r["step_used"].split("_")[0] for r in v)
    rowsI.append([c, v[0]["seed"], len(v), sv.get("SEED", 0), sv.get("PICARD", 0), sv.get("STEPPER", 0), v[-1]["committed"], fl(v[-1]["principal_guess"]), fl(v[-1]["firm_investment"]), fl(v[-1]["credit_approval"]), v[-1]["active"]])
W("Iteration_Path_2041.csv", ["case", "seed_multiplier", "iterations", "seed_steps", "picard_steps", "stepper_steps", "accepted_last_row", "final_principal", "final_investment", "final_approval", "final_active_set"], rowsI)
rowsT = [["principal+investment spread over seeds (1.0/0.8/0.9)", cs["sum_spread"], "trn"], ["largest single-variable spread", cs["max_component_spread"], "trn"], ["ratio", cs["ratio"], "sum spread / component spread"], ["approval spread", max(s[2] for s in S) - min(s[2] for s in S), "same credit in all three"],
         ["principal 2041 + 2042 spread", max(cum) - min(cum), f"cumulative {min(cum):.4f}..{max(cum):.4f}: timing shift only"]]
W("Branch_Family_Summary.csv", ["item", "value", "note"], rowsT)
# ---- C. regime table: investment corner and unfunded prior uses, all completed runs
rowsG = []; sumG = []
for c in cases:
    ys = sorted(y for (cc, y) in AN if cc == c); z = []; u = []; both = 0; ucount = 0
    for y in ys:
        r = AN[(c, y)]; iz = fl(r["I_firm"]) < 0.5 and y > 2027; un = fl(r["unfunded_prior_uses"]) > 1e-6; ap0 = fl(r["approved_nfc"]) < 1e-9 and fl(r["demand_nfc"]) > 1.0
        if 2039 <= y <= 2046: rowsG.append([c, y, fl(r["I_firm"]), fl(r["principal_nfc"]), fl(r["approved_nfc"]), fl(r["demand_nfc"]), fl(r["unfunded_prior_uses"]), fl(r["opening_nfc_deposit"]), fl(r["closing_nfc_deposit"]), iz, un, ap0])
        if iz: z.append(y)
        if un: u.append(y); ucount += 1; both += 1 if iz else 0
    sumG.append([c, ",".join(map(str, z)), ",".join(map(str, u)), ucount, both])
W("Regime_Table_2039_2046.csv", ["case", "year", "investment", "principal", "approved", "demand", "unfunded_prior_uses", "opening_deposit", "closing_deposit", "investment_zero", "unfunded_prior_uses_positive", "approval_zero_with_demand"], rowsG)
W("Regime_Summary.csv", ["case", "investment_zero_years", "unfunded_prior_use_years", "unfunded_year_count", "of_which_investment_zero"], sumG)
tot_un = sum(r[3] for r in sumG); tot_both = sum(r[4] for r in sumG)
# reference: previous Work converged SQ without ROW
L = {(r["case"], int(r["year"])): r for r in C.rows(inp, "w7", "Results/Corporate_Funding_Ledger.csv")}
P = R8("Results/SQ_Initial_Accepted_Prefix.csv"); PF = {int(r["year"]): r for r in P}
rowsS = []
for y in range(2038, 2042):
    p = PF[y]; l = L[("CP_SQ", y)]; rowsS.append([y, fl(p["I_firm"]), fl(l["investment"]), fl(p["D_nfc_operating_cash_raw"]), fl(l["operating_cash"]), fl(p["D_nfc_cash_gap"]), fl(p["F_IF"]), fl(p["real_gdp"])])
W("SQ_Prefix_vs_Previous_Work.csv", ["year", "investment_this_run", "investment_previous_Work_CP_SQ", "operating_cash_this_run", "operating_cash_previous_Work", "cash_gap_this_run", "IF_this_run", "real_gdp_this_run"], rowsS)
# ---- D. synthetic experiments with the split system (artificial, not economics)
F, Dd, I = 10.0, 8.0, 6.0; syn = []
lo, hi, uq = D.split_solutions(F, Dd, I); syn += [["family interval p (F=10,D=8,I=6)", f"{lo}..{hi}", f"unique={uq}"], ["unique when funds suffice (F=20)", str(D.split_solutions(20.0, Dd, I)), ""], ["contract-first (diagnostic only)", str(D.split_contract_first(F, Dd, I)), "NOT ADOPTED"], ["investment-first (diagnostic only)", str(D.split_investment_first(F, Dd, I)), "NOT ADOPTED"]]
for p0, i0, om in ((0.0, 0.0, 1.0), (0.0, 0.0, 0.5), (8.0, 0.0, 0.5), (2.0, 5.0, 0.5)):
    h = D.split_iterate(F, Dd, I, p0, i0, om, 80); syn.append([f"iterate from ({p0},{i0}) omega={om}", f"final {tuple(round(x, 9) for x in h[-1])}", f"sum={sum(h[-1]):.9f}"])
rm = lambda x: [x[0] - min(Dd, max(0.0, F - x[1])), x[1] - min(I, max(0.0, F - x[0]))]
Jm = D.jacobian_fd(rm, [5.5, 4.5], 1e-6); Ju = D.jacobian_fd(lambda x: [x[0] - min(Dd, max(0.0, 20.0 - x[1])), x[1] - min(I, max(0.0, 20.0 - x[0]))], [8.0, 6.0], 1e-6)
syn += [["Jacobian condition on family interior", str(D.condition_number(Jm)), "singular: a neutral direction exists"], ["Jacobian condition at unique solution (F=20)", str(D.condition_number(Ju)), ""], ["null direction (interior)", str([round(abs(v), 6) for v in D.null_direction(Jm)]), "split of cash between principal and investment"],
        ["kink gap at the family edge p=4", str(round(D.kink_gap(rm, [4.0, 6.0], 1e-6), 6)), "non-smooth at the bounds"]]
ph = D.projected_scalar_history(1.0001, 0.0, 1.0, 0.5, 40); syn += [["projected iteration residual at the bound", str(round(ph[-1], 12)), "stationary nonzero residual, label " + D.classify_history([[x] for x in ph[-20:]], TOL)["label"]]]
jh = D.split_iterate(F, Dd, I, 0.0, 0.0, 1.0, 12); syn += [["undamped Jacobi history label", D.classify_history([[a, b] for a, b in jh], TOL)["label"], "period " + str(D.classify_history([[a, b] for a, b in jh], TOL)["period"])]]
W("Synthetic_Experiments.csv", ["experiment", "result", "note"], syn)
# ---- E. judgement tables
W("Mechanism_Matrix.csv", ["phenomenon", "fixed-data evidence", "mechanism reading", "same as others?", "grade"], [
    ["SQ ROWなし 2042 non-convergence", "Stall_Classification.csv: largest residual component (principal, index 13) 1.1311e-4 stationary over 40 logged iterations; tax and balance step by a constant size with switching sign; finance-vector change 0.0081673 non-decaying; GDP capacity branch", "principal residual frozen at a nonzero value while the fiscal block steps by a constant size with switching sign: chattering at a discontinuity (switch/clip) with a flat principal direction; not a slow contraction", "numerical symptom of the same degeneracy as the 2041 family (principal/investment split)", "CONSISTENT; Jacobian at the stall point not in the fixed originals"],
    ["2041 N3置換100% three branches", "Branch_Family_Summary.csv: same credit and approval, principal+investment spread 0.12 vs component spread 3.06; principal 2041+2042 constant", "different initial multipliers land on different points of a one-dimensional family (cash split between contract principal and investment); the difference is timing of principal", "yes: same degeneracy, reached from three starts", "SUPPORTED by fixed data (identity-level); solver multiplicity untested natively"],
    ["2044 in-kind investment stop", "Regime_Summary.csv: investment zero years coincide with unfunded prior uses; WC_KIND 2042/44/45/46/55", "corner of the same split: contract principal plus unfunded prior uses absorb all cash, investment is the residual claimant at zero", "same economic corner, but the iteration converges (no numerical stall)", "SUPPORTED as economic corner; numerical multiplicity absent"],
    ["investment stops in 2042 across N3 replacement runs", "Regime_Table: WC_BOTH, WC_EXPECT, WC_REPEAT, WC_ROW_08/09/30/5, WC_ROW_BOTH have I=0 in 2042 with unfunded prior uses", "contract load after the 2041 timing shift", "same corner family", "SUPPORTED"],
    ["EXPECT/BOTH introduce the SQ stall", "SQ ROWなし converged to 2055 in the previous Work (CP_SQ) but not here; Request fixed", "the opening application changes the credit path before 2042; whether it moves the SQ system next to the flat direction is untested", "-", "UNTESTED (needs native run with expectation toggled at 2041)"]])
W("Numerical_vs_Economic.csv", ["classification", "item", "evidence", "status"], [
    ["NUMERICAL", "stationary nonzero residual in the principal variable at the 1800 ceiling", "Stall_Classification.csv", "diagnosed; fix candidate below"],
    ["NUMERICAL", "constant-size sign-switching steps of tax and balance", "Stall_Components.csv / Stall_Classification.csv", "diagnosed"],
    ["NUMERICAL", "initial-multiplier dependence of the accepted 2041 point", "Branch_Family_2041.csv", "one-dimensional family"],
    ["ECONOMIC", "contract principal plus unfunded prior uses leave no cash for investment (2042, 2044 in-kind)", f"Regime_Summary.csv: {tot_both}/{tot_un} unfunded-prior-use years have zero investment", "economic funding shortage, not a solver artefact"],
    ["ECONOMIC", "approval zero while demand positive in many years", "Regime_Table_2039_2046.csv", "bank screen outcome; not changed"],
    ["UNDECIDED", "which split is economically right in 2041", "no contract priority is identified in fixed data", "needs an explicit contract rule; not adopted"]])
W("Candidate_Evaluation.csv", ["id", "type", "candidate", "evidence_basis", "impact", "falsification", "status"], [
    ["N1", "NUMERICAL", "classify the iteration history (CONVERGED/STALLED/CYCLE/SLOW/DIVERGING) before spending the iteration ceiling", "convdiag.classify_history on 2042 log", "no change to equations or tolerance", "history classified CONVERGED where Work later accepts", "IMPLEMENTED default OFF (diagnostic)"],
    ["N2", "NUMERICAL", "Jacobian rank / null direction / kink gap at the stall point", "synthetic split system: singular on family interior, cond 1 at a unique point", "tells whether the residual is flat (family) or inconsistent", "Jacobian of the 2042 system at iteration 1800 is full rank", "IMPLEMENTED diagnostic; needs native evaluate()"],
    ["N3", "NUMERICAL", "enumerate the family interval of the principal/investment split and report it with the accepted point", "split_solutions", "reports multiplicity; selection stays with the existing rule", "native accepted point lies outside the interval", "IMPLEMENTED diagnostic"],
    ["N4", "NUMERICAL", "same-residual local solve accepted only under original tolerance and branch", "convdiag.accept_candidate; the Work polish at 161/321/641 failed", "no loosening", "polish finds root with same gates", "ALREADY TRIED by Work; failed at 2042"],
    ["E1", "ECONOMIC", "explicit contract-versus-investment priority for the cash split", "family identity", "would pick the point; changes economics", "contract schedule observation shows another order", "NOT ADOPTED (forbidden to adopt here)"],
    ["E2", "ECONOMIC", "lower bound or smoothing on investment in contract-heavy years", "I=0 corners", "would remove corners", "bank/market data show investment persistence", "NOT ADOPTED"],
    ["X1", "REJECTED", "more iterations / looser tolerance / credit easing / choose the higher-GDP branch / fill funds", "-", "-", "-", "FORBIDDEN"]])
W("Native_Requests.csv", ["priority", "output needed from native run", "where", "purpose"], [
    ["1", "residual vector names and index map (28 entries), plus finance vector (names, previous and current values) for 2042 iterations 1..1800 of SQ ROWなし", "AgentYear.py history", "separate period-2 flip from linear creep; identify the 0.0081673 component"],
    ["2", "Jacobian (finite difference with the same evaluate, same branch) of the residual at iteration 1800, its singular values, null direction", "Polish.py evaluate()", "decide flat-direction versus inconsistent equation"],
    ["3", "active set and bound flags for principal (13), room, liquidity, capacity at each iteration; projection column of the 2041 file for 2042", "stepper / credit engine", "test clipped-variable hypothesis"],
    ["4", "SQ ROWなし 2041-2042 with SPE_WORKINGCAP=OFF and EXPECT only, same code, to locate which opening-application change precedes the stall", "Run_Cases.sh", "test X-hypothesis UNTESTED row"],
    ["5", "2041 seeds 1.0/0.8/0.9: residual of the original equations at the three accepted points and the Jacobian null direction at each", "Iterations_2041", "confirm family versus separate roots"]])
W("Unidentified.csv", ["item", "why_unidentified", "resolution_condition"], [
    ["stepper internals at 2042 (bounds, active projection)", "only the 40 last residual vectors and summary columns were logged", "Native_Requests.csv #1,#3"], ["component name map of the 28 residuals beyond value matches", "not exported", "Native_Requests.csv #1"],
    ["Jacobian and rank at the stall", "evaluate() not runnable in this workspace", "Native_Requests.csv #2"], ["cause of the non-decaying finance-vector change 0.0081673", "components not logged", "Native_Requests.csv #1"],
    ["why the previous Work's SQ ROWなし run passed 2042", "no iteration log for it", "Native_Requests.csv #4"], ["contract priority between principal and investment", "no observation in fixed data; adoption forbidden", "explicit approval and observation"]])
W("Sources.csv", ["source", "scope"], [["w8 Results/SQ_Initial_Rejected_2042.csv", "last 40 logged iterations of the 1800-iteration 2042 failure"], ["w8 Results/Iterations_2041.csv", "17 converged 2041 solves (seed, solver step, active set)"], ["w8 Results/Annual.csv", "17 completed runs x 30 years"], ["w8 Logs", "failure and polish logs"], ["w6 AgentYear.py", "TOL, CASH_TOL, PRICE_TOL and the damped update (0.35)"], ["w7 Corporate_Funding_Ledger.csv", "previous converged SQ ROWなし reference"], ["extra primary fetch", "NONE"]])
cn = C.rows(inp, "ce", "Results/Correction_Notice.csv")
W("Correction_Notice.csv", ["item", "previous_statement", "corrected_value", "where_to_check"], [[r["item"], r["previous_statement"], r["corrected_value"], r["where_to_check"]] for r in cn])
