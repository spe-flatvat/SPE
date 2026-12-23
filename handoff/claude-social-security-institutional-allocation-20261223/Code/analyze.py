"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs> <out_dir>"""
import os, sys, csv, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, ssalloc as S
TOL = 1e-8
def fl(x):
    try: return float(x)
    except Exception: return None
def wr(out, name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header)
        for r in rows: w.writerow([repr(x) if isinstance(x, float) else x for x in r])

def main(inp, out):
    os.makedirs(out, exist_ok=True)
    # 1 stop trace
    rows = []
    for r in C.rows(inp, "w11", "Results/Run_Execution.csv"):
        st = r["native_status"]; m = re.search(r"Committed (\d+) years", st); ss = re.search(r"STOP unidentified SS scheme at (\d+) iteration (\d+)", st); nc = re.search(r"STOP nonconvergence (\d+)", st)
        kind = "SS_SCHEME_RULE_MISSING" if ss else ("NONCONVERGENCE_1800" if nc else "NONE")
        rows.append((r["case"], int(r["exit_code"]), fl(r["elapsed_sec"]), int(m.group(1)) if m else None, kind, int(ss.group(1)) if ss else (int(nc.group(1)) if nc else None), int(ss.group(2)) if ss else None,
                     "SS->UNID ss_nonmarket_outlay_exceeding_identified_G_unidentified" if ss else ""))
    wr(out, "Stop_Trace.csv", ["case", "exit_code", "elapsed_sec", "committed_years", "stop_kind", "stop_year", "iteration", "item_without_rule"], rows)
    # 2 SS import settlement per case/year/scheme
    rows = []; byc = {}
    for t in C.TX:
        for r in C.rows(inp, "w11", f"Results/Transactions/{t}.csv"):
            if r["payer"].startswith("SS") and r["payee"] == "ROW":
                a, c = fl(r["accrued"]), fl(r["cash"]); byc[(t, int(r["year"]), r["payer"])] = (a, c)
                rows.append((t, int(r["year"]), r["payer"], r["item"], a, c, a - c, c / a if a else None))
    wr(out, "SS_Import_Settlement.csv", ["case", "year", "scheme", "item", "accrued", "cash", "unpaid_current", "cash_over_accrued"], rows)
    # 3 ROW-condition independence before 2040 and 2039/2040 comparison
    rows = []
    for t in ("RRSQ", "RKIND"):
        mx = 0.0; n = 0
        for (c, y, s), (a, cc) in byc.items():
            if c == t and (("RSQ", y, s) in byc):
                a2, c2 = byc[("RSQ", y, s)]; mx = max(mx, abs(a - a2), abs(cc - c2)); n += 1
        rows.append((t, "RSQ", n, mx))
    wr(out, "ROW_Condition_Independence_Before_2040.csv", ["case", "reference", "scheme_year_pairs_2027_2039", "max_abs_diff_accrued_or_cash"], rows)
    rows = []
    for t in C.TX:
        for y in (2039, 2040):
            v = [byc[(t, y, s)] for s in ("SS_MED", "SS_LTC", "SS_OTH") if (t, y, s) in byc]
            if v: rows.append((t, y, sum(a for a, _ in v), sum(c for _, c in v), sum(a - c for a, c in v)))
    wr(out, "SS_Import_Summary_2039_2040.csv", ["case", "year", "accrued", "cash", "unpaid_current"], rows)
    # 4 scheme paths from predecessor Work
    A = C.rows(inp, "ps", "Results/C1S2/Public_SS_Annual.csv"); rows = []; idle = []
    for r in A:
        if r["scheme"] in S.SCHEMES:
            rows.append((int(r["year"]), r["scheme"], fl(r["deposit_open"]), fl(r["cash_received"]), fl(r["cash_paid"]), fl(r["unpaid_open"]), fl(r["new_unpaid"]), fl(r["old_repaid"]), fl(r["unpaid_close"]), fl(r["deposit_close"]), fl(r["finite_payment_upper"]), fl(r["cash_residual"])))
    wr(out, "Scheme_Path_Predecessor_C1S2.csv", ["year", "scheme", "deposit_open", "cash_received", "cash_paid", "unpaid_open", "new_unpaid", "old_repaid", "unpaid_close", "deposit_close", "finite_payment_upper", "cash_residual"], rows)
    for y in sorted({int(r["year"]) for r in A}):
        g = {r["scheme"]: r for r in A if int(r["year"]) == y and r["scheme"] in S.SCHEMES}
        idle.append((y, fl(g["MED"]["deposit_close"]), fl(g["LTC"]["deposit_close"]), fl(g["PEN"]["unpaid_close"]), fl(g["OTH"]["unpaid_close"]), "NETTING_FORBIDDEN_NO_BASIS(CROSS_SCHEME_DIVERSION_FORBIDDEN)"))
    wr(out, "Cross_Scheme_Isolation.csv", ["year", "MED_deposit_close", "LTC_deposit_close", "PEN_unpaid_close", "OTH_unpaid_close", "rule"], idle)
    # 5 structure reference
    sh = C.rows(inp, "ps", "Data/SS_Scheme_Allocation_Shares.csv"); wo = C.rows(inp, "ps", "Data/Work_vs_Observed_FY2024_2027.csv"); un = C.rows(inp, "ps", "Results/C1S2/Unidentified_Scheme_Transactions.csv")
    ref = [("allocation_share", r[""], k, r[k], "OBSERVED_OR_DERIVED_SHARE(predecessor Data; basis not re-derived here)") for r in sh for k in ("contrib_share", "public_share", "capital_share", "cash_benefit_share", "inkind_market_share", "inkind_nonmarket_share")]
    ref += [("work_vs_observed", r["scheme"], r["item"], r["ratio"], f"work {r['Work_C2J2_2027']} vs observed FY2024xGDP ratio {r['observed_FY2024_x_GDP_ratio']} (FY vs model year, reference only)") for r in wo]
    ref += [("unclassified_transaction", r["payer"], r["item"] + "->" + r["payee"], r["accrued"], f"year {r['year']} accrued; paid {r['paid']}; payee UNID") for r in un]
    wr(out, "Scheme_Structure_Reference.csv", ["kind", "scheme", "item", "value", "note"], ref)
    gap = []
    for r in wo:
        w_, o_ = fl(r["Work_C2J2_2027"]), fl(r["observed_FY2024_x_GDP_ratio"]); gap.append((r["scheme"], r["item"], w_, o_, o_ - w_, "REFERENCE_ONLY: FY vs model year; not a funding target, not auto-filled"))
    wr(out, "Observed_Gap_Reference.csv", ["scheme", "item", "work_2027", "observed_FY2024_x_GDP_ratio", "observed_minus_work", "note"], gap)
    # 6 rule evaluation on the observed unclassified item and a reference excess
    shares = {r[""]: fl(r["inkind_nonmarket_share"]) for r in sh}; shares = {k: v for k, v in shares.items() if v}
    u = un[0]; acc = fl(u["accrued"]); paid = fl(u["paid"]); rows = []
    for rule, sh_ in (("UNALLOCATED", None), ("OBSERVED_SHARE", shares), ("ARTIFICIAL_SHARE", {"OTH": 0.5, "MED": 0.5})):
        q = S.allocate_excess(acc, rule, sh_); rows.append((rule, acc, repr(q["allocated"]), q["unallocated"], q["cash_created"], q.get("label", "")))
    try: S.allocate_excess(acc, "POPULATION_RATIO", {"OTH": 1.0}); res = "ALLOWED(unexpected)"
    except ValueError: res = "REFUSED"
    rows.append(("POPULATION_RATIO", acc, "", None, None, res))
    rows.append(("OBSERVED_PAYMENT_2026", paid, "", acc - paid, None, "predecessor Work: paid/accrued = %r (unpaid kept)" % (paid / acc)))
    wr(out, "Excess_Rule_Evaluation.csv", ["rule", "amount", "allocation", "unallocated", "cash_created", "note"], rows)
    # 7 past handling of the same condition
    log = open(C.path(inp, "tc", "Logs/C2_Native.log"), encoding="utf-8").read().splitlines()[:3]; ws = open(C.path(inp, "tc", "Code/WedgeSolve.py"), encoding="utf-8").read()
    wr(out, "Past_Handling_Same_Condition.csv", ["kind", "text"], [("log_line", l) for l in log] + [("code_effect", "trade-credit Work: probe() catches 'SS item without scheme rule' and returns None (the trial point is treated as outside the solvable region; endpoint rejected)" if "return None" in ws else "NOT_FOUND"), ("latest_Work_effect", "latest Work (AgentYear.patch): on the same KeyError under SPE_ROW_CAPACITY=ON the run breaks at that iteration and the year is left unaccepted (STOP)")])
    # 8 candidates, unidentified, correction
    cand = [("S1_UNALLOCATED_MEMO", "keep excess non-market outlay beyond identified G as explicit unallocated memo: no payee, no cash, no scheme debt", "removes missing-rule STOP without inventing a payee; leaves accounting identity of identified part intact", "LIMITED_OFF_DEFAULT_NOT_ADOPTED"),
            ("S2_OBSERVED_SHARE", "allocate by observed/derived scheme share (predecessor Data: in-kind non-market share OTH=1.0); paid only from OTH finite funds, rest unpaid kept", "uses an existing rule, not population ratio", "LIMITED_OFF_DEFAULT_NOT_ADOPTED"),
            ("S3_POPULATION_RATIO", "automatic allocation by population ratio", "forbidden by request", "FORBIDDEN"),
            ("S4_TRIAL_REJECTION_AS_BOUNDARY", "treat trial with missing rule as outside feasible region (trade-credit Work approach)", "diagnostic boundary only; not a structural fix", "DIAGNOSTIC_ONLY_NOT_ADOPTED"),
            ("S5_ARBITRARY_GOVERNMENT_OR_CLR_FUNDING", "fund unallocated excess from CLR residual or government补填", "fictitious funds", "FORBIDDEN"),
            ("S6_CROSS_SCHEME_NETTING", "use MED/LTC idle deposits for PEN/OTH unpaid", "no legal transaction basis", "FORBIDDEN_NO_BASIS")]
    wr(out, "Candidate_Evaluation.csv", ["candidate", "basis", "effect", "status"], cand)
    un_ = [("value_of_2040_excess_outlay_in_trial", "trial values at iteration 88/89 not exported"), ("native_scheme_rule_table_source", "KeyError raised in base native not contained in fixed Work files"), ("payee_of_excess_non_market_outlay", "payee UNID in the raising item; real counterparty unobserved"), ("scheme_attribution_of_excess", "no observed allocation for the excess"), ("PEN_other_unassigned_assets_121.3303", "scheme not identified in predecessor Work"), ("health_provider_payment_split", "supplier payment vs household income split not observed in fixed outputs")]
    wr(out, "Unidentified.csv", ["item", "status"], [(a, b + " | UNIDENTIFIED_KEPT_AS_NONE") for a, b in un_])
    wr(out, "Correction_Notice.csv", ["item", "value"], [("carry_correction", "1.93 -> 1.93e-14 maintained (truncation misreading of scientific notation)")])

if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
