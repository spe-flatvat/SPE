"""Deterministic analysis. usage: python3 -I -B analyze.py <inputs> <out_dir>"""
import os, sys, csv, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, finmarket as M
TOL = 1e-8
W = "w13"; ANN = "Results/Annual.csv"
def fl(x):
    try: return float(x)
    except Exception: return None
def wr(out, name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header)
        for r in rows: w.writerow([repr(x) if isinstance(x, float) else x for x in r])
PAIRS = [("HH_SQ", "SSQ"), ("HH_F", "SF"), ("HH_N3", "SN3"), ("HH_BOTH", "SBOTH"), ("HH_RSQ", "SRSQ"), ("HH_RF", "SRF"), ("HH_RN3", "SRN3"), ("HH_RBOTH", "SRBOTH")]
def main(inp, out):
    os.makedirs(out, exist_ok=True)
    A = C.rows(inp, W, ANN); O = C.rows(inp, "w12", "Results/Annual.csv")
    ser = lambda rs, c: {int(r["year"]): r for r in rs if r["case"] == c}
    cases = [p[0] for p in PAIRS]
    # T1 market ledger by year (household side of the market and the government counterpart)
    rows = []; summ = {}
    for c in cases:
        for y, r in sorted(ser(A, c).items()):
            sup, app, ex, dem, un = (fl(r[k]) for k in ("bond_supply", "bond_approval", "bond_executed", "bond_demand", "bond_unmet"))
            placed, unr = fl(r["total_issue_placed"]), fl(r["government_unraised"])
            other = None if placed is None or ex is None else placed - ex
            rows.append((c, y, fl(r["investable"]), dem, sup, app, ex, un, None if sup is None or ex is None else sup - ex, placed, other, unr, fl(r["equity_demand"]), fl(r["equity_executed"]), fl(r["foreign_demand"]), fl(r["foreign_executed"]), r["foreign_status"], fl(r["investable_cash_retained"])))
            s = summ.setdefault(c, dict(hh=0.0, fd=0.0, fe=0.0, n=0)); s["hh"] += ex or 0.0; s["fd"] += fl(r["foreign_demand"]) or 0.0; s["fe"] += fl(r["foreign_executed"]) or 0.0; s["n"] += 1
    wr(out, "Market_Ledger_By_Year.csv", ["case", "year", "investable", "hh_bond_demand", "gov_bond_supply", "hh_bond_approval", "hh_bond_executed", "hh_bond_unmet", "supply_not_taken_by_hh", "total_issue_placed", "placed_by_other_buyers_unidentified", "government_unraised", "equity_demand", "equity_executed", "foreign_demand", "foreign_executed", "foreign_status", "investable_cash_retained"], rows)
    # T2 ledger identity: government bond liability = sum of all buyers' bond assets, year by year
    E = C.rows(inp, W, "Results/Government_Bond_Entries.csv"); agg = {}; yb = {}
    for r in E:
        agg.setdefault((r["case"], r["sector"], r["instrument"], r["side"]), []).append((int(r["year"]), float(r["delta"])))
        if r["instrument"] == "BOND": yb.setdefault((r["case"], int(r["year"]), r["sector"], r["side"]), 0.0); yb[(r["case"], int(r["year"]), r["sector"], r["side"])] += float(r["delta"])
    rows = []; SEC = ["HH", "FIN", "INS_PENSION", "NFC"]
    for c in cases:
        yrs = sorted({k[1] for k in yb if k[0] == c}); mx = 0.0; mx2 = 0.0; ex = {y: fl(r["bond_executed"]) or 0.0 for y, r in ser(A, c).items()}
        for y in yrs:
            gl = yb.get((c, y, "GOV", "L"), 0.0); al = sum(v for (cc, yy, sec, sd), v in yb.items() if cc == c and yy == y and sd == "A")
            mx = max(mx, abs(gl - al))
        for y in ex: mx2 = max(mx2, abs(ex[y] - yb.get((c, y, "HH", "A"), 0.0)))
        tot = {sec: sum(v for (cc, yy, s2, sd), v in yb.items() if cc == c and s2 == sec and sd == "A") for sec in SEC}
        gtot = sum(v for (cc, yy, s2, sd), v in yb.items() if cc == c and s2 == "GOV" and sd == "L")
        rows.append((c, gtot, sum(tot.values()), mx, mx2, summ[c]["hh"], summ[c]["fd"], summ[c]["fe"], len(ex)))
    wr(out, "Ledger_Identity_Checks.csv", ["case", "gov_bond_liability_entries_total", "all_buyer_bond_asset_entries_total", "max_abs_year_gap_GOVL_vs_all_buyers", "max_abs_year_gap_HH_entries_vs_executed", "annual_hh_bond_executed_total", "foreign_demand_total", "foreign_executed_total", "years"], rows)
    # T3 counterparty matrix
    wr(out, "Counterparty_Matrix.csv", ["case", "sector", "instrument", "side", "total", "years"], [(k[0], k[1], k[2], k[3], sum(d for _, d in v), len(v)) for k, v in sorted(agg.items())])
    # T4 government bond placement by buyer sector and binding regime
    rows = []; gap = []
    for c in cases:
        for y, r in sorted(ser(A, c).items()):
            sup = fl(r["bond_supply"]); placed = fl(r["total_issue_placed"]); unr = fl(r["government_unraised"])
            if sup is None or placed is None: continue
            reg = "SUPPLY_BOUND" if abs(sup - placed) <= 1e-6 else "DEMAND_BOUND"
            b = {sec: yb.get((c, y, sec, "A"), 0.0) for sec in SEC}
            rows.append((c, y, sup, placed, b["HH"], b["FIN"], b["INS_PENSION"], b["NFC"], unr, reg))
    wr(out, "Bond_Placement_By_Buyer.csv", ["case", "year", "gov_bond_supply", "total_issue_placed", "HH", "FIN_bank", "INS_PENSION", "NFC", "government_unraised", "regime"], rows)
    bp = list(rows); lastfin = {c: max([r[1] for r in bp if r[0] == c and r[5] > 1e-9] or [0]) for c in cases}
    for c in cases:
        rs = [r for r in rows if r[0] == c]
        gap.append((c, len(rs), sum(r[8] for r in rs), sum(r[3] for r in rs), sum(r[4] for r in rs), sum(r[5] for r in rs), sum(r[6] for r in rs), sum(r[7] for r in rs), sum(1 for r in rs if r[9] == "SUPPLY_BOUND"), sum(1 for r in rs if r[9] == "DEMAND_BOUND"), "UNRAISED_KEPT_AS_UNFUNDED_NOT_FILLED"))
    wr(out, "Government_Funding_Gap.csv", ["case", "years", "sum_government_unraised", "sum_placed", "sum_HH", "sum_FIN_bank", "sum_INS_PENSION", "sum_NFC", "years_supply_bound", "years_demand_bound", "treatment"], gap)
    # T5 ON vs OFF divergence
    rows = []; first = {}; first_mat = {}
    for on, off in PAIRS:
        a, b = ser(A, on), ser(O, off)
        for y in sorted(a):
            if y in b:
                d = [fl(a[y][k]) - fl(b[y][k]) if fl(a[y][k]) is not None and fl(b[y][k]) is not None else None for k in ("gg_debt", "gg_pb", "real_gdp")]
                rows.append((on, off, y) + tuple(d))
                if on not in first and d[0] is not None and abs(d[0]) > TOL: first[on] = y
                if on not in first_mat and d[0] is not None and abs(d[0]) > 1.0: first_mat[on] = y
    rows_div = rows
    wr(out, "ON_OFF_Divergence.csv", ["case_on", "case_off", "year", "d_gg_debt", "d_gg_pb", "d_real_gdp"], rows)
    # T6 iterations per year from the fixed logs
    rows = []; itmax = {}
    for n in C.LOGS:
        t = open(C.path(inp, W, f"Logs/{n}.log"), encoding="utf-8").read()
        for y, it in re.findall(r"ROW converged on trial (\d+) iteration (\d+)", t): rows.append((n, int(y), int(it)))
    wr(out, "Iterations_By_Year.csv", ["case", "year", "converged_iteration"], rows)
    # T7 F cash15 trajectory and 2051 residual decomposition
    f = ser(A, "HH_RF"); sf = ser(O, "SRF"); it = {(a, y): i for a, y, i in rows}; tr = []
    for y in range(2040, 2051):
        r = f[y]; o = sf[y]
        tr.append((y, it.get(("HH_RF", y)), fl(r["real_gdp"]), fl(o["real_gdp"]), fl(r["gg_pb"]), fl(o["gg_pb"]), fl(r["gg_debt"]), fl(o["gg_debt"]), fl(r["deposit_open"]), fl(r["investable"]), fl(r["bond_executed"]), fl(r["government_unraised"]), fl(r["approved_nfc"]), fl(r["executed_nfc"]), fl(r["row_funding_nfc_cash_credit"])))
    wr(out, "F_Cash15_Trajectory.csv", ["year", "converged_iteration_ON", "real_gdp_ON", "real_gdp_OFF", "gg_pb_ON", "gg_pb_OFF", "gg_debt_ON", "gg_debt_OFF", "hh_deposit_open_ON", "hh_investable_ON", "hh_bond_executed_ON", "government_unraised_ON", "approved_nfc_ON", "executed_nfc_ON", "row_nfc_cash_credit_ON"], tr)
    U = C.rows(inp, W, "Results/Unaccepted_Final_Trial.csv")[0]
    names = ["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual", "price_identity_residual", "household_cash_residual", "firm_cash_residual", "hh_old_cash_residual", "enterprise_tax_residual", "credit_controls_residual", "external_controls_residual", "government_market_residual", "insurance_market_residual", "boj_receipt_residual", "cash_delivery_wedge_residual"]
    vals = [(k, float(U[k])) for k in names]; tot = sum(abs(v) for _, v in vals); rk = sorted(vals, key=lambda kv: -abs(kv[1]))
    wr(out, "F2051_Residual_Decomposition.csv", ["rank", "component", "value", "abs_share_of_named_sum", "note"], [(i + 1, k, v, abs(v) / tot, "NAMED_COLUMN_OF_FIXED_UNACCEPTED_TRIAL; iteration %s branch %s" % (U["iteration"], U["branch"])) for i, (k, v) in enumerate(rk)] + [(0, "residual_vector_index_labels", None, None, "UNIDENTIFIED: 29-element vector has no label table in the fixed outputs"), (0, "cash_fiscal_delta", float(U["cash_fiscal_delta"]), None, "= finance_residual 9.17552944 of Stop_Comparison")])
    st = C.rows(inp, W, "Results/Execution.csv")
    # T8 diagnosis (evidence from fixed rows only; hypotheses kept separate)
    mapres = float(st[[r["case"] for r in st].index("HH_RF")]["max_map_residual"]); hh = float(U["household_cash_residual"])
    itn = [i for a, y, i in rows if a == "HH_RF"]; ones = {k: [i for a, y, i in rows if a == k] for k in C.LOGS}
    firstdiv = first.get("HH_RF")
    diag = [("D1", "max map residual equals the household cash residual", "CONFIRMED_BY_FIXED_ROW", "max_map_residual %r == household_cash_residual %r" % (mapres, hh), abs(mapres - hh) < 1e-12),
            ("D2", "stop is a non-convergence at the iteration ceiling (1800) on the DEMAND branch", "CONFIRMED_BY_FIXED_ROW", "iteration %s branch %s" % (U["iteration"], U["branch"]), U["iteration"] == "1800" and U["branch"] == "DEMAND"),
            ("D3", "the cash and fiscal side residual (cash_fiscal_delta 9.1755) is large while only the household cash residual (0.327) is the max map residual: two different norms", "CONFIRMED_BY_FIXED_ROW", "finance_residual %s vs max_map_residual %r" % (U["cash_fiscal_delta"], mapres), True),
            ("D4", "OFF (previous Work, same F cash15 condition) completes to 2055; ON stops at 2051; ON and OFF first differ above 1e-8 at year %s and above 1 trn at year %s" % (firstdiv, first_mat.get("HH_RF")), "CONFIRMED_BY_FIXED_ROWS", "ON_OFF_Divergence.csv; ON iterations 2027-2050 max %d" % max(itn), firstdiv is not None),
            ("D5", "ON raises government debt relative to OFF from the divergence year in all four ON policies (see table); the F cash15 stop therefore follows a different fiscal/deposit path than the OFF run", "CONFIRMED_BY_FIXED_ROWS", "max d_gg_debt HH_RF %.2f trn" % max(r[3] for r in rows_div if r[0] == "HH_RF" and r[3] is not None), max(r[3] for r in rows_div if r[0] == "HH_RF" and r[3] is not None) > 50),
            ("D6", "last committed year credit binding was portfolio (fixed row)", "CONFIRMED_BY_FIXED_ROW", [r for r in st if r["case"] == "HH_RF"][0]["last_committed_credit_binding"], [r for r in st if r["case"] == "HH_RF"][0]["last_committed_credit_binding"] == "portfolio"),
            ("D8", "bank (FIN) government-bond placement last occurs in year %s for HH_RF and %s for HH_SQ; after that every year is demand bound with FIN = 0 and unraised funding grows" % (lastfin["HH_RF"], lastfin["HH_SQ"]), "CONFIRMED_BY_FIXED_ROWS", "Bond_Placement_By_Buyer.csv", all(r[9] == "DEMAND_BOUND" for r in bp if r[0] == "HH_RF" and r[1] > lastfin["HH_RF"])),
            ("D7", "household order, bank screening, government issuance, firm funding and ROW settlement competition cannot be separated for the 2051 trial", "UNIDENTIFIED", "fixed outputs hold only the final trial row and a 29-element unlabelled vector; no per-iteration trace", True),
            ("H1", "household government-bond demand (about 6.5 trn a year) is small against unraised government funding (about 68.5 trn in 2050); years since the first unraised year are demand bound, not supply bound (Bond_Placement_By_Buyer.csv)", "HYPOTHESIS_NOT_CAUSAL", "Government_Funding_Gap.csv", True),
            ("H2", "oscillation between the household cash map and the firm cash map (household +0.327, firm -0.183 in the final trial) near the portfolio credit constraint", "HYPOTHESIS_NOT_CAUSAL", "signs opposite in final trial; no iteration trace", float(U["household_cash_residual"]) > 0 > float(U["firm_cash_residual"])),
            ("H3", "cash15 raises the competing claim on cash (NFC 15/yr) while household deposits fall (1281 -> 1085 trn 2040-2050)", "HYPOTHESIS_NOT_CAUSAL", "F_Cash15_Trajectory.csv", True)]
    wr(out, "F2051_Diagnosis.csv", ["id", "statement", "status", "evidence", "evidence_check"], diag)
    # (bank placement horizon)
    # T9 allocation sensitivity using the common market functions (ARTIFICIAL; fixed budgets, not an endogenous result)
    rows = []
    for c in ("HH_SQ", "HH_RF"):
        for y in (2030, 2041, 2050):
            r = ser(A, c)[y]; sup, app, unr, inv = fl(r["bond_supply"]), fl(r["bond_approval"]), fl(r["government_unraised"]), fl(r["investable"])
            oth = sum(yb.get((c, y, sec, "A"), 0.0) for sec in ("FIN", "INS_PENSION", "NFC"))
            for sc, supply, hhcash, extra in (("OBSERVED_OTHERS_FIRST_THEN_HH", sup, inv, 0.0), ("ARTIFICIAL_EXTRA_BANK_ROOM_5", sup, inv, 5.0), ("ARTIFICIAL_EXTRA_BANK_ROOM_20", sup, inv, 20.0), ("ARTIFICIAL_EXTRA_BANK_ROOM_100", sup, inv, 100.0), ("HH_CASH_1", sup, 1.0, 0.0), ("GOV_SUPPLY_ZERO", 0.0, inv, 20.0), ("HH_APPROVAL_x3", sup, inv, 0.0)):
                ha = app * (3.0 if sc == "HH_APPROVAL_x3" else 1.0)
                o = [dict(buyer="OTH", approved=oth, cash=oth, priority=0), dict(buyer="HH", approved=ha, cash=hhcash, priority=1)]
                if extra > 0: o.append(dict(buyer="XBANK", approved=extra, cash=extra, priority=2))
                al = M.allocate(supply, o); ent = []
                for b_, v in al["executed"].items():
                    if v > 0: ent += M.securities_entries("NEW_ISSUE_BANK_DEPOSIT" if b_ == "XBANK" else "NEW_ISSUE_CASH", b_, "GOV", v)
                xb = al["executed"].get("XBANK", 0.0)
                rows.append((c, y, sc, supply, oth, ha, al["executed"]["OTH"], al["executed"]["HH"], xb, al["unmet_supply"], unr, max(0.0, unr - xb), M.balanced(ent), "ARTIFICIAL_SENSITIVITY_NOT_OBSERVED (fixed budgets; extra bank room is not observed; not an endogenous GDP effect)"))
    wr(out, "Market_Allocation_Sensitivity.csv", ["case", "year", "scenario", "gov_bond_supply", "observed_other_buyers", "hh_approved", "others_executed", "hh_executed", "extra_bank_executed", "gov_supply_left", "government_unraised_fixed", "unraised_after_extra_bank_purchase", "entries_balanced", "label"], rows)
    cand = [("M1_COMMON_ALLOCATION_RULE", "fixed acquisitions (priority 0) first, then pro rata; buyer cash consumed across instruments in stated order", "LIMITED_OFF_DEFAULT_NOT_ADOPTED"),
            ("M2_BANK_SECURITIES_ROOM_SHARED_WITH_LOANS", "credit cap minus loans minus securities; underwriting limited to room; deposit created by bank purchase", "LIMITED_OFF_DEFAULT_NOT_ADOPTED; bank room unobserved"),
            ("M3_BOJ_AUTOMATIC_UNDERWRITING", "central bank fills government gap", "FORBIDDEN"),
            ("M4_BOP_RESIDUAL_FUNDING", "foreign side fills residual", "FORBIDDEN"),
            ("M5_FOREIGN_ASSET_EXECUTION", "execute foreign security purchases without currency/supply/settlement basis", "LIMITED_STOP_DEMAND_ONLY"),
            ("M6_FILL_GOVERNMENT_UNRAISED", "plug government unraised funding with fictitious cash or arbitrary credit", "FORBIDDEN"),
            ("M7_NATIVE_INTEGRATION", "connect finmarket to native and run representative SQ OFF/ON 2026-2055", "NOT_EXECUTED_ENVIRONMENT_CONSTRAINT")]
    wr(out, "Candidate_Evaluation.csv", ["candidate", "basis", "status"], cand)
    un = [("bank_securities_room_and_credit_cap", "no bank securities underwriting capacity series in the fixed outputs"), ("bank_and_insurance_pension_motives_for_bond_purchase", "buyer sector amounts are identified in the entries, but the purchase rule and capacity behind them are not in the fixed outputs"), ("government_unraised_counterpart", "no identified lender; kept as unfunded, not filled"), ("equity_and_foreign_security_supply", "no issuer, currency or settlement basis"), ("household_loan_repayment_schedule", "legacy principal schedule unidentified"), ("OTHER_composite", "equity and individual foreign securities not separable from model OTHER"), ("per_iteration_trace_of_F2051", "not in fixed outputs; residual vector labels unidentified"), ("market_allocation_order_and_expectation_formation", "uncalibrated; artificial sensitivity only")]
    wr(out, "Unidentified.csv", ["item", "status"], [(a, b + " | UNIDENTIFIED_KEPT_AS_NONE") for a, b in un])
    nat = [("repository_stage_bank_cb", "absent: no stages/ or bank_cb path in the fixed commit tree"), ("root_Run.sh_required_by_native_runner", "absent from the repository root (only handoff Run.sh wrappers exist)"), ("reproduce_chain_depth", "64 Reproduce.md files under handoff/chatgpt-*; each defers to earlier fixed Work recipes"), ("engine_files_in_repository", "16"), ("dependency_blobs_listed_by_Work", "437 (verified by Work; not materialised here)"), ("fixed_Work_run_times_seconds", "180.84-933.23 per case on the Work's own environment"), ("this_environment", "2 CPU cores, 7 GB RAM, no prebuilt stage"), ("result", "NATIVE_NOT_RUN: representative SQ OFF regression and ON 2026-2055 not executed; not counted as PASS")]
    wr(out, "Native_Attempt.csv", ["item", "finding"], nat)
    wr(out, "Correction_Notice.csv", ["item", "value"], [("carry_correction", "1.93 -> 1.93e-14 maintained (truncation misreading of scientific notation)")])
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
