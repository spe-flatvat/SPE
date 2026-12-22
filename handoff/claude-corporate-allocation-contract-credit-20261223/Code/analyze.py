"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs> <out_dir>"""
import os, sys, csv, json, ast, re, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, alloc as A
TOL = 1e-8
def W(inp, rel): return C.path(inp, "w9", rel)
def jopen(inp, name): return json.load(open(W(inp, f"Results/{name}_Opening.json")))
def cohorts(d): return [(c["year"], c["principal"], c["paid"]) for c in d["finance_credit"]["cohorts_nfc"]["cohorts"]]
def parse_dict(s):
    return ast.literal_eval(re.sub(r"np\.float64\(([^()]*)\)", r"\1", s))
def wr(out, name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header)
        for r in rows: w.writerow([repr(x) if isinstance(x, float) else x for x in r])
def f(x):
    try: return float(x)
    except Exception: return None

def main(inp, out):
    os.makedirs(out, exist_ok=True)
    shadow = C.rows(inp, "w9", "Results/Allocation_Shadow.csv"); ast_ = C.rows(inp, "w9", "Results/Accepted_And_Stalled.csv")
    jac = C.rows(inp, "w9", "Results/Jacobian_Summary.csv")
    sh = {(r["case"], int(r["year"]), r["phase"]): r for r in shadow}
    asd = {(r["case"], int(r["year"])): r for r in ast_}
    # 1 contract schedule check
    rows = []
    for o in C.OPENINGS:
        case, year = o.rsplit("_", 1); year = int(year); d = jopen(inp, o); co = cohorts(d)
        due = A.contract_due(co, year)["total"]
        ref = [r for k, r in sh.items() if k[0] == case and k[1] == year]
        wd = f(ref[0]["due"]) if ref else None
        arrears = d["finance_credit"]["cohorts_nfc"].get("arrears_prev")
        rows.append((o, case, year, len(co), sum(c[1] for c in co), sum(c[2] for c in co), due, wd, None if wd is None else due - wd, arrears,
                     "MATCH" if wd is not None and abs(due - wd) <= 1e-6 else ("NO_WORK_DUE_VALUE" if wd is None else "DIFFERS_SEE_NOTE")))
    wr(out, "Contract_Schedule_Check.csv", ["opening", "case", "year", "cohorts", "sum_principal", "sum_paid", "reconstructed_due", "work_due", "diff", "work_arrears_prev", "status"], rows)
    # 2 waterfall replay
    rows = []
    for case in ("N3_REPEAT", "N3_KIND", "SQ_OFF", "SQ_DIAG"):
        a, b = f"{case}_2041", f"{case}_2042"
        if not (os.path.exists(W(inp, f"Results/{a}_Opening.json")) and os.path.exists(W(inp, f"Results/{b}_Opening.json"))): continue
        c1 = cohorts(jopen(inp, a)); c2 = {y: (p, pd) for y, p, pd in cohorts(jopen(inp, b))}
        pay = sum(c2[y][1] - pd for y, p, pd in c1 if y in c2)
        rep = A.pay_oldest_first(c1, 2041, pay)
        for (y, p, pd), (_, _, pd_rep) in zip(c1, rep["cohorts"]):
            if y in c2: rows.append((case, 2041, y, p, pd, c2[y][1], pd_rep, pd_rep - c2[y][1], pay, "OLDEST_FIRST_REPRODUCED" if abs(pd_rep - c2[y][1]) <= 1e-6 else "ORDER_NOT_REPRODUCED"))
    wr(out, "Waterfall_Replay.csv", ["case", "year", "cohort", "principal", "paid_opening", "paid_next_opening_work", "paid_replay_oldest_first", "diff", "total_payment_implied", "status"], rows)
    # 3 allocation rules on the frozen pool
    rows = []
    for k, r in sh.items():
        case, year, phase = k; funds = f(r["funds"]); due = f(r["due"]); ceil_ = f(r["investment_ceiling"]); a = asd.get((case, year))
        obs_p = f(a["principal"]) if a else None
        for rule in ("CONTRACT_SENIOR", "PRO_RATA_ALL", "INVEST_FIRST"):
            q = A.allocate(funds, due, ceil_, rule)
            rows.append((case, year, phase, rule, funds, due, ceil_, obs_p, None if obs_p is None else funds - obs_p, q["principal"], q["investment"], q["arrears"], q["leftover"], None if obs_p is None else q["principal"] - obs_p,
                         "OBSERVED_IS_ONE_POINT_OF_INTERVAL" if obs_p is not None and f(r["principal_low"]) - 1e-9 <= obs_p <= f(r["principal_high"]) + 1e-9 else "OBSERVED_OUTSIDE_OR_NA"))
    wr(out, "Allocation_Rules_Frozen_Pool.csv", ["case", "year", "phase", "rule", "funds", "due", "investment_ceiling", "observed_principal", "observed_pool_not_to_principal", "rule_principal", "rule_investment", "rule_arrears", "rule_leftover", "rule_minus_observed_principal", "note"], rows)
    # 4 two-year roll (N3_REPEAT frozen pools, hand-derived in report)
    r41 = sh[("N3_REPEAT", 2041, "accepted")]; r42 = sh[("N3_REPEAT", 2042, "accepted")]
    co41 = cohorts(jopen(inp, "N3_REPEAT_2041")); co42 = cohorts(jopen(inp, "N3_REPEAT_2042"))
    obs1 = asd[("N3_REPEAT", 2041)]; obs2 = asd[("N3_REPEAT", 2042)]
    p_obs1 = f(obs1["principal"]); arrears1 = f(r41["due"]) - p_obs1
    sched2_clean = f(r42["due"]) - arrears1   # Work due(2042) = scheduled + carried arrears
    rows = []
    f1, f2 = f(r41["funds"]), f(r42["funds"]); d1 = f(r41["due"]); pl1, pl2 = f(r41["investment_ceiling"]), f(r42["investment_ceiling"])
    obs_proxy1 = f1 - p_obs1
    rows.append(("OBSERVED", p_obs1, f(obs2["principal"]), obs_proxy1, f2 - f(obs2["principal"]), p_obs1 + f(obs2["principal"]), obs_proxy1 + f2 - f(obs2["principal"]), arrears1, "Work frozen pools (principal + investment proxy)"))
    for rule in ("CONTRACT_SENIOR", "INVEST_FIRST"):
        t = A.roll_two_years(f1, f2, d1, sched2_clean, obs_proxy1, pl2, rule)
        rows.append((rule, t["principal"][0], t["principal"][1], t["investment"][0], t["investment"][1], t["total_principal"], t["total_investment"], t["arrears_end"], "plan of year 1 = observed investment proxy; plan of year 2 = Work investment ceiling of 2042; frozen pools (diagnostic, not equilibrium)"))
    wr(out, "TwoYear_Roll_N3_REPEAT.csv", ["rule", "principal_2041", "principal_2042", "investment_2041", "investment_2042", "total_principal", "total_investment", "arrears_end", "note"], rows)
    # 5 redundancy evidence
    by = {}
    for r in jac: by.setdefault((r["case"], int(r["year"]), r["phase"]), {})[float(r["h"])] = r
    rows = []
    for k, d in sorted(by.items()):
        hs = sorted(d); lo, hi = d[hs[0]], d[hs[1]]
        s_lo, s_hi = f(lo["smallest"]), f(hi["smallest"])
        expo = math.log(s_lo / s_hi) / math.log(hs[1] / hs[0]) if s_lo and s_hi else None   # s ~ h^-expo ; ~1 means noise floor / eps/h
        for h in hs:
            r = d[h]; null = parse_dict(r["null"]) if r["null"] else {}; ln = parse_dict(r["left_null"]) if r["left_null"] else {}
            top = lambda m: ";".join(f"{a}={v:.3f}" for a, v in sorted(m.items(), key=lambda kv: -abs(kv[1])) if abs(v) >= 0.1)
            resid = f(r["left_null_residual_norm"]); rank = int(r["rank"])
            cls = "FULL_RANK_28" if rank == 28 and f(r["smallest"]) > 1e-3 else A.classify_redundancy(resid, TOL)
            rows.append((k[0], k[1], k[2], h, rank, r["side_ranks"], f(r["smallest"]), f(r["smallest"]) * h, expo, resid, cls, f(r["max_one_sided_gap"]), r["max_kink_equation"], r["max_kink_variable"],
                         abs(null.get("household_consumption", 0.0)), abs(null.get("credit_repay_nfc", 0.0)), abs(ln.get("credit_repay_nfc", 0.0)), abs(ln.get("external_bank_room", 0.0)), top(null), top(ln)))
    wr(out, "Redundancy_Evidence.csv", ["case", "year", "phase", "h", "rank", "side_ranks", "smallest_sv", "smallest_sv_times_h", "scaling_exponent_between_h", "left_null_residual", "classification", "max_one_sided_gap", "kink_equation", "kink_variable",
                                     "null_loading_household_consumption", "null_loading_credit_repay_nfc", "left_null_loading_credit_repay_nfc", "left_null_loading_external_bank_room", "null_top", "left_null_top"], rows)
    # 6 bank independence in 2041 N3 branches + household link
    rows = []
    br = [asd[("N3_08", 2041)], asd[("N3_09", 2041)], asd[("N3_1", 2041)]]
    for r in br: rows.append((r["case"], f(r["principal"]), f(r["investment"]), f(r["approved"]), f(r["liquidity"]), f(r["demand"]), r["binding"]))
    ap = [f(r["approved"]) for r in br]
    rows.append(("MAX_MINUS_MIN_APPROVAL", max(f(r["principal"]) for r in br) - min(f(r["principal"]) for r in br), max(f(r["investment"]) for r in br) - min(f(r["investment"]) for r in br), max(ap) - min(ap), None, None, "principal range / investment range / approval range"))
    wr(out, "Bank_Independence_2041.csv", ["branch", "principal", "investment", "approved", "liquidity_capacity", "demand", "binding"], rows)
    rows = []
    for c in ("N3_08", "N3_09", "N3_1"):
        a = C.rows(inp, "w9", f"Results/{c}_Annual.csv"); y = [r for r in a if r["year"] == "2041"][0]
        rows.append((c, f(y["real_gdp"]), f(y["HH_disposable"]), f(y["I_firm"]), f(y["gdp_nominal"])))
    wr(out, "Household_Link_2041.csv", ["branch", "real_gdp", "HH_disposable", "I_firm", "gdp_nominal"], rows)
    # 7 fixed paths of completed cases
    fp = C.rows(inp, "w9", "Results/Four_Policy_Fixed_Paths.csv"); rows = []
    for c in sorted({r["case"] for r in fp}):
        R = [r for r in fp if r["case"] == c]; g = lambda k: [f(r[k]) or 0.0 for r in R]
        due, pr, un = g("total_contract_due"), g("principal_nfc"), g("contract_unpaid")
        gap = [abs(d - p - u) for d, p, u in zip(due, pr, un)]
        rows.append((c, R[0]["reference"], R[0]["provenance"], len(R), sum(due), sum(pr), sum(un), max(un), max(gap), sum(g("executed_nfc")), sum(g("I_firm")), sum(g("maintenance_demand")), sum(g("expansion_demand")),
                     sum(1 for v in g("unfunded_prior_uses") if v > TOL), min(g("closing_nfc_deposit")), min(g("bank_liquidity_capacity")), sum(g("cash_delivery_household_consumption")), sum(g("HH_disposable"))))
    wr(out, "Fixed_Path_Contract_Performance.csv", ["case", "reference", "provenance", "years", "sum_due", "sum_principal", "sum_unpaid_end", "max_unpaid", "max_abs_due_minus_principal_minus_unpaid", "sum_executed_credit", "sum_I_firm", "sum_maintenance", "sum_expansion", "years_unfunded_prior_uses", "min_closing_nfc_deposit", "min_bank_liquidity_capacity", "sum_HH_consumption_cash", "sum_HH_disposable"], rows)
    # 8 candidate evaluation (static, NOT adopted)
    cand = [("A_CONTRACT_SENIOR_STAGED", "existing contract order is oldest-cohort-first and the scheduled due is contractual; arrears keep matching claim/payable", "removes the one-parameter principal/investment family (single-valued split) ; bank approval remains independent of firm allocation", "adopted nothing; diagnostic", "falsified if native 2041 accepted points differ from CONTRACT_SENIOR split by more than the shadow interval, or if two-year cumulative principal/investment totals change", "LIMITED_OFF_BY_DEFAULT_NOT_ADOPTED"),
            ("B_PRO_RATA_ALL", "no contract basis for equal-fraction treatment of a contractual claim and a discretionary one", "diagnostic only (symmetry bound)", "none", "no contract basis", "DIAGNOSTIC_ONLY"),
            ("C_INVEST_FIRST", "contradicts contract priority; reproduces arrears-with-investment seen in Work", "diagnostic only (upper bound of arrears)", "none", "contradicts contract", "DIAGNOSTIC_ONLY"),
            ("D_EXTERNAL_BANK_ROOM_DERIVED", "external bank room is a residual of bank closing balance after firm settlement, not an independent unknown", "removes left-null redundancy with principal equation (consistent when compatible, fatal at 1.01e-4)", "needs native external-room formula (not in fixed Work)", "falsified if SQ 2042 stall persists with room derived", "LIMITED_STOP_FORMULA_UNIDENTIFIED")]
    wr(out, "Candidate_Evaluation.csv", ["candidate", "contract_basis_and_rationale", "effect_on_structure", "numerical_claim", "falsification", "status"], cand)
    # 9 unidentified
    un = [("stepper_bounds_and_clip", "residual projection 1.0117e-4 source (clip) not identifiable from Work outputs"), ("native_external_bank_room_formula", "only labelled unknown; formula inside native not in fixed Work"), ("interest_and_default_interest", "no interest column in cohorts; principal-only schedule"), ("bank_provision_rule", "provision≈0.5*arrears observed ratio, not exact"), ("SQ_2042_state_after_stall", "trial values only, unconfirmed"), ("component_internals_of_residual_index_13", "not exported")]
    wr(out, "Unidentified.csv", ["item", "status"], [(a, b + " | UNIDENTIFIED_KEPT_AS_NONE") for a, b in un])
    wr(out, "Correction_Notice.csv", ["item", "value"], [("carry_correction", "1.93 -> 1.93e-14 maintained (truncation misreading of scientific notation)")])

if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
