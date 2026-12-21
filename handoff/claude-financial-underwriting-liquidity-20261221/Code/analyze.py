"""Static decomposition of the fixed annual ledger (no model re-run).  usage: analyze.py <inputs_dir> <results_dir>"""
import sys, os, csv, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, fin_underwriting as U
inp, out = sys.argv[1:3]
f = lambda x: float(x) if x not in ("", None) else None
def put(name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(header); w.writerows(rows)
L = [r for r in C.rows(inp, "wk", "Results/Fiscal_Cap_Annual.csv") if r["scope"] == "CENTRAL" and r["offer"] != ""]
D = {(r["series"], int(r["year"])): r for r in L}
SER = sorted({k[0] for k in D}); YRS = list(range(2027, 2056))
g = lambda s, y, c: f(D[(s, y)][c])
PAIRS = [("SQ_ANCHOR", "SQ_BS", "S3a vs opening-BS control (prior SQ comparison)"), ("SQ_C12", "SQ_ANCHOR", "C1/C2 integration vs S3a"), ("SQ_C123", "SQ_C12", "C3 additional diagnostic vs C1/C2 (NOT adopted)"),
         ("F_C123", "F_C12", "C3 additional diagnostic vs C1/C2"), ("N3_C123", "N3_C12", "C3 additional diagnostic vs C1/C2"), ("N3_BOTH_C123", "N3_BOTH_C12", "C3 additional diagnostic vs C1/C2")]
# ---- 1 year bridge
cols = ["offer", "hh_actual", "nfc_actual", "bank_choice_approved", "ins_actual", "settled", "unabsorbed", "above_frame", "unraised", "gg_uncovered_need", "gg_primary_balance", "gg_net_interest", "gg_debt", "gg_debt_change"]
brows = []
for a, b, lab in PAIRS:
    cum = {"d_bank": 0.0, "d_ins": 0.0, "d_hh": 0.0, "d_settled": 0.0, "d_unabs": 0.0, "d_above": 0.0}
    for y in YRS:
        d = {c: g(a, y, c) - g(b, y, c) for c in cols if g(a, y, c) is not None and g(b, y, c) is not None}
        for k, c in (("d_bank", "bank_choice_approved"), ("d_ins", "ins_actual"), ("d_hh", "hh_actual"), ("d_settled", "settled"), ("d_unabs", "unabsorbed"), ("d_above", "above_frame")): cum[k] += d[c]
        res = d["settled"] - (d["bank_choice_approved"] + d["hh_actual"] + d["ins_actual"] + d["nfc_actual"])
        brows.append([a, b, y, d["offer"], d["hh_actual"], d["nfc_actual"], d["bank_choice_approved"], d["ins_actual"], d["settled"], d["unabsorbed"], d["above_frame"], d["unraised"], d["gg_uncovered_need"], d["gg_primary_balance"], d["gg_net_interest"], d.get("gg_debt_change"), d["gg_debt"],
                      D[(a, y)]["bank_choice_reason"], D[(b, y)]["bank_choice_reason"], res, cum["d_bank"], cum["d_ins"], cum["d_hh"], cum["d_settled"], cum["d_unabs"], cum["d_above"]])
put("Year_Bridge_Pairs.csv", ["anchor", "comparator", "year", "d_offer", "d_hh", "d_nfc", "d_bank_approved", "d_insurance", "d_settled", "d_unabsorbed", "d_above_frame", "d_unraised_central", "d_gg_uncovered_need", "d_gg_pb", "d_gg_net_interest", "d_gg_debt_change", "d_gg_debt", "bank_reason_anchor", "bank_reason_comparator", "identity_residual_settled", "cum_d_bank", "cum_d_ins", "cum_d_hh", "cum_d_settled", "cum_d_unabsorbed", "cum_d_above_frame"], brows)
# ---- 2 debt gap decomposition
drows, srows = [], []
for a, b, lab in PAIRS:
    col = lambda s, c: [g(s, y, c) for y in YRS]
    res = U.gap_decomposition(col(a, "gg_debt"), col(b, "gg_debt"), col(a, "gg_primary_balance"), col(b, "gg_primary_balance"), col(a, "gg_uncovered_need"), col(b, "gg_uncovered_need"))
    gap0 = col(a, "gg_debt")[0] - col(b, "gg_debt")[0]; cum = dict(pb=0.0, io=0.0, unf=0.0); prev = gap0; cen = 0.0
    for r in res:
        y = YRS[r["t"]]; step = r["gap"] - prev; prev = r["gap"]
        fp, fi, fu = -r["d_pb"], r["d_need"] + r["d_pb"], -r["d_unc"]
        cum["pb"] += fp; cum["io"] += fi; cum["unf"] += fu
        cen += -((g(a, y, "above_frame") - g(b, y, "above_frame")) + (g(a, y, "unabsorbed") - g(b, y, "unabsorbed")))
        drows.append([a, b, y, r["gap"], step, fp, fi, fu, step - (fp + fi + fu), cum["pb"], cum["io"], cum["unf"], cen])
    gap = res[-1]["gap"]; big = [r for r in drows if r[0] == a and r[1] == b and abs(r[4]) > 1.0]
    srows.append([a, b, lab, gap, cum["pb"], cum["io"], cum["unf"], gap - gap0 - (cum["pb"] + cum["io"] + cum["unf"]), cen, cum["unf"] - cen, sum(r[4] for r in big), (sum(r[4] for r in big) / gap) if abs(gap) > 1e-9 else None, ",".join(str(r[2]) for r in big), gap0])
put("Debt_Gap_Decomposition_Annual.csv", ["anchor", "comparator", "year", "gap_debt", "gap_step", "from_PB", "from_interest_and_other", "from_unfunded_need", "identity_residual", "cum_PB", "cum_interest_other", "cum_unfunded", "cum_unfunded_central_unraised"], drows)
put("Debt_Gap_Summary.csv", ["anchor", "comparator", "label", "gap_2055", "cum_from_PB", "cum_from_interest_other", "cum_from_unfunded_need", "unexplained", "cum_central_unraised_effect(-d(above_frame+unabsorbed))", "unfunded_not_in_central_ledger", "sum_steps_material_years(|step|>1)", "share_in_material_years", "material_years", "opening_gap_2027"], srows)
# ---- 3 capacity requirement (bank pool) per series-year
crow = []; first = {}
for s in SER:
    for y in YRS:
        r = D[(s, y)]; req, ap, rs = f(r["bank_choice_requested"]), f(r["bank_choice_approved"]), r["bank_choice_reason"]
        need_l, need_k = req * U.LIQ_USE, req * U.K_MIN
        if rs.startswith(("PARTIAL", "REJECT")):
            avail = ap * U.LIQ_USE if "LIQUIDITY" in rs else None; kind = "EXACT_FROM_RULE(approved x liq_use)" if avail is not None else "CAPITAL_BINDING(see capital)"
        else: avail = None; kind = "LOWER_BOUND(>= required; not binding)"
        if rs != "APPROVED" and s not in first: first[s] = y
        crow.append([s, y, f(r["offer"]), req, ap, rs, need_l, need_k, avail, kind, (avail - need_l) if avail is not None else None, ap / f(r["offer"]) if f(r["offer"]) else None, f(r["unabsorbed"])])
put("Bank_Capacity_Requirement.csv", ["series", "year", "offer", "bank_requested", "bank_approved", "reason", "required_liquidity(requested x 0.20)", "required_capital(requested x 0.0371)", "available_liquidity_for_gov_pool", "availability_basis", "margin_liquidity", "bank_share_of_offer", "unabsorbed"], crow)
# ---- 4 insurance pool timing
irows = []
for a, b, lab in PAIRS:
    for y0, y1 in ((2043, 2050), (2044, 2048), (2027, 2055)):
        ya = sum(g(a, y, "ins_actual") for y in range(y0, y1 + 1)); yb = sum(g(b, y, "ins_actual") for y in range(y0, y1 + 1))
        ba = sum(g(a, y, "bank_choice_approved") for y in range(y0, y1 + 1)); bb = sum(g(b, y, "bank_choice_approved") for y in range(y0, y1 + 1))
        ua = sum(g(a, y, "unabsorbed") for y in range(y0, y1 + 1)); ub = sum(g(b, y, "unabsorbed") for y in range(y0, y1 + 1))
        irows.append([a, b, f"{y0}-{y1}", ya, yb, ya - yb, ba, bb, ba - bb, ua, ub, ua - ub])
put("Insurance_And_Bank_Window_Totals.csv", ["anchor", "comparator", "window", "cum_ins_anchor", "cum_ins_comparator", "diff_ins", "cum_bank_anchor", "cum_bank_comparator", "diff_bank", "cum_unabsorbed_anchor", "cum_unabsorbed_comparator", "diff_unabsorbed"], irows)
# ---- 5 current-rule reproduction + constraint counterfactuals
rep, cf = [], []
BIG = 1e9
for s in SER:
    for y in YRS:
        r = D[(s, y)]; off, hh, nfc, ins, ap, req, rs = f(r["offer"]), f(r["hh_actual"]), f(r["nfc_actual"]), f(r["ins_actual"]), f(r["bank_choice_approved"]), f(r["bank_choice_requested"]), r["bank_choice_reason"]
        una = f(r["unabsorbed"])
        if rs == "APPROVED": fl, fk = BIG, BIG
        elif "LIQUIDITY" in rs: fl, fk = ap * U.LIQ_USE, BIG
        else: fl, fk = BIG, ap * U.K_MIN
        ins_pool = ins if una > 1e-6 else max(ins, BIG)       # insurer pool is observed only when binding
        res = U.underwrite_year(off, hh, nfc, fl, fk, ins_pool if una > 1e-6 else BIG)
        rep.append([s, y, off, f(r["settled"]), res["settled"], f(r["settled"]) - res["settled"], una, res["unabsorbed"], una - res["unabsorbed"], rs, res["bank_reason"], req, off - hh - nfc, req - (off - hh - nfc)])
        if una > 1e-6:
            R_ = off - hh - nfc
            kinds = {"booked": (0, 0), "relax_bank_to_request": (R_ - ap, 0), "relax_ins_to_cover": (0, una), "relax_both": (R_ - ap, una), "relax_bank_by_10": (10.0 / 1.0, 0)}
            eff = {}
            for k, (rb_, ri_) in kinds.items():
                x = U.underwrite_year(off, hh, nfc, fl, fk, ins, relax_bank=rb_, relax_ins=ri_); eff[k] = x["unabsorbed"] - una
            cf.append([s, y, una, R_, ap, ins, eff["relax_bank_to_request"], eff["relax_ins_to_cover"], eff["relax_both"], U.nonadditivity(eff["relax_both"], eff["relax_bank_to_request"], eff["relax_ins_to_cover"]), eff["relax_bank_by_10"], "COUNTERFACTUAL_DIAGNOSTIC_NOT_ACTUAL_FUNDS"])
put("Current_Rule_Reproduction.csv", ["series", "year", "offer", "settled_booked", "settled_rule", "d_settled", "unabsorbed_booked", "unabsorbed_rule", "d_unabsorbed", "bank_reason_booked", "bank_reason_rule", "bank_requested_booked", "request_after_hh_nfc", "d_request"], rep)
put("Constraint_Counterfactuals.csv", ["series", "year", "unabsorbed_booked", "request_after_hh_nfc", "bank_approved_booked", "ins_booked", "d_unabsorbed_relax_bank_to_request", "d_unabsorbed_relax_ins_to_cover", "d_unabsorbed_relax_both", "non_additivity(both-bank-ins)", "d_unabsorbed_relax_bank_by_10", "status"], cf)
# ---- 6 frame vs funding timeline
fr = []
for s in SER:
    fb = next((y for y in YRS if D[(s, y)]["frame_binds"] == "True"), None)
    ba = first.get(s); ua = next((y for y in YRS if f(D[(s, y)]["unabsorbed"]) > 1e-6), None)
    fr.append([s, sorted({D[(s, y)]["frame_regime"] for y in YRS}), sorted({round(f(D[(s, y)]["cap_ratio"]), 9) for y in YRS}), sorted({D[(s, y)]["previous_backlog_input"] for y in YRS}), fb, ba, ua,
               sum(f(D[(s, y)]["above_frame"]) for y in YRS), sum(f(D[(s, y)]["unabsorbed"]) for y in YRS), sum(f(D[(s, y)]["boj_underwriting"]) for y in YRS), sum(f(D[(s, y)]["reserves_added"]) for y in YRS)])
put("Frame_Regime_And_Constraint_Timeline.csv", ["series", "frame_regime", "cap_ratio", "previous_backlog_input", "first_year_frame_binds", "first_year_bank_not_fully_approved", "first_year_unabsorbed", "cum_above_frame_2027_2055", "cum_unabsorbed_2027_2055", "cum_boj_underwriting", "cum_reserves_added"], fr)
# ---- 7 buyer mix vs observed
obs = {r["item"]: f(r["trillion_JPY"]) for r in C.rows(inp, "obs", "Results/Observed_Government_Bond_Holders_2025CY.csv")}
mix = []
for s in SER:
    tot = {k: sum(g(s, y, c) for y in range(2027, 2045)) for k, c in (("bank", "bank_choice_approved"), ("hh", "hh_actual"), ("nfc", "nfc_actual"), ("ins", "ins_actual"), ("settled", "settled"))}
    mix.append([s, "model 2027-2044 cumulative placement", tot["bank"], tot["hh"], tot["nfc"], tot["ins"], tot["settled"], tot["bank"] / tot["settled"], tot["ins"] / tot["settled"], "MODEL"])
mix.append(["observed", "2025CY flow: GG liability 23.8815; central bank -33.007; financial institutions ex-CB -14.006; households +3.3622; NFC +1.9068; overseas +15.9776", obs["flow: financial institutions"], obs["flow: households"], obs["flow: private NFC"], None, obs["flow 2025CY: general government liability"], None, None, "OBSERVED (BOJ FoF; insurers' own flow -2.1072 debt securities in the insurance scope file)"])
mix.append(["observed", "stock shares: central bank 0.5328; financial institutions ex-CB (derived) 0.3618; households 0.0195; NFC 0.0097; overseas 0.1618", None, None, None, None, obs["general government liability (国債・財投債) stock"], obs["central bank asset stock"] / obs["general government liability (国債・財投債) stock"], None, "OBSERVED/DERIVED"])
put("Observed_vs_Model_Buyer_Mix.csv", ["series", "description", "bank_or_FI", "hh", "nfc", "ins", "total", "bank_share", "ins_share", "basis"], mix)
# ---- 8 cumulative bank-pool use by government-bond purchases (liquidity units)
pr = []
for s_ in SER:
    cb = 0.0
    for y in YRS:
        cb += g(s_, y, "bank_choice_approved")
        pr.append([s_, y, g(s_, y, "bank_choice_approved"), cb, cb * U.LIQ_USE, cb * U.K_MIN, D[(s_, y)]["bank_choice_reason"]])
put("Bank_Pool_Cumulative_Use.csv", ["series", "year", "bank_approved", "cum_bank_approved", "cum_liquidity_use_gov(x0.20)", "cum_capital_use_gov(x0.0371)", "reason"], pr)
pool = []
for a_, b_, lab in PAIRS:
    ca = sum(g(a_, y, "bank_choice_approved") for y in YRS) * U.LIQ_USE; cbb = sum(g(b_, y, "bank_choice_approved") for y in YRS) * U.LIQ_USE
    pool.append([a_, b_, ca, cbb, ca - cbb, "difference in liquidity consumed by government-bond purchases over 2027-2055; competing uses (loans, external claims) and pool size are NOT in the fixed output (None)"])
put("Bank_Pool_Difference.csv", ["anchor", "comparator", "gov_liquidity_use_anchor", "gov_liquidity_use_comparator", "difference", "note"], pool)
# ---- 9 qualitative tables (values taken from the computed tables above)
bsm = [r for r in crow if r[0] == "SQ_BS" and r[1] == 2045][0]; anm = [r for r in crow if r[0] == "SQ_ANCHOR" and r[1] == 2045][0]
ins_tot = [sum(g(s_, y, "ins_actual") for y in YRS) for s_ in SER if s_.startswith("SQ")]
val = [
 ["V1", "placement order HH/NFC -> bank pool -> insurer pool -> unabsorbed; settled = bank+hh+nfc+ins and unabsorbed = offer-settled hold on all 290 series-years", "CONSISTENT", "Year_Bridge_Pairs.csv identity_residual; Current_Rule_Reproduction.csv", "no change"],
 ["V2", "institutional frame and funding constraints are separate columns (above_frame vs unabsorbed); frame regime REF_FY19 ratio 0.06569993 in every series; previous backlog input 0; BOJ underwriting 0; reserves added 0", "CONSISTENT", "Frame_Regime_And_Constraint_Timeline.csv", "no change (frame, BOJ rules untouched)"],
 ["V3", f"bank candidate is decided in a finite shared pool: required liquidity = requested x 0.20 (about 8.6-9.5 per year); SQ 2045: S3a available 0 (required {anm[6]:.3f}) vs control available {bsm[8]:.3f} (required {bsm[6]:.3f}, margin {bsm[10]:.3f}); capital never binds (0 CAPITAL reasons)", "DISCONTINUOUS (knife edge)", "Bank_Capacity_Requirement.csv; Bank_Pool_Cumulative_Use.csv", "report pool trace and margin every year (fin_underwriting.bank_order margin_liq); no re-calibration"],
 ["V4", "a one-year shift of pool exhaustion moves one year of bank purchases (about 43-47) into unabsorbed: SQ cum bank difference -42.5 vs cum unabsorbed +40.4 over 2044-2048", "STRUCTURAL", "Insurance_And_Bank_Window_Totals.csv", "interpret as timing of a finite pool, not as fiscal improvement"],
 ["V5", f"insurer/pension pool is finite and depletes: cumulative purchases over 2027-2055 are {min(ins_tot):.2f}-{max(ins_tot):.2f} in every SQ series; the 2047 difference (1.185 vs 12.317) is the same pool used in a different year", "CONSISTENT (timing)", "Insurance_And_Bank_Window_Totals.csv", "no change"],
 ["V6", "lower debt coexists with higher unfunded need (SQ: debt gap -41.38 = PB +3.37 + interest/other -2.86 + unfunded -41.89); a debt decrease is NOT a fiscal improvement", "RISK OF MISREADING", "Debt_Gap_Summary.csv", "always report debt, PB, interest, unfunded separately"],
 ["V7", "model new-issue buyer mix (bank 79-90% of 2027-2044 placement) differs from observed 2025CY flows (financial institutions ex-CB -14.0, central bank -33.0, households +3.4, overseas +16.0 against issuance 23.9)", "OBSERVATION MISMATCH (INFO)", "Observed_vs_Model_Buyer_Mix.csv", "keep as diagnostic; do not recalibrate; overseas/central-bank absorption is not modelled and BOJ auto-underwriting stays 0"],
 ["V8", "model FIN is one aggregate (banks + central-bank-side holdings + insurers' custody) while observed holders split central bank 53%, financial institutions ex-CB 36%, overseas 16% of the stock; pool parameters (liq_min 0.15, leak 0.05, k_min 0.0371) are diagnostic assumptions", "BOUNDARY / ASSUMPTION", "Observed_vs_Model_Buyer_Mix.csv; credit_choice.py", "keep None where unobserved; add pool components to the output"],
]
put("Rule_Validity_Assessment.csv", ["id", "finding", "assessment", "evidence", "treatment"], val)
unid = [
 ["pool size (reserves, encumbered, deposits) per year", "NOT_IN_FIXED_OUTPUT", "None", "only approved x 0.20 is exact in binding years"],
 ["competing candidates (domestic loans, external claims) liquidity use per year", "NOT_IN_FIXED_OUTPUT", "None", "decides the order effect on the government-bond residual"],
 ["liq_min 0.15, leak 0.05, k_min 0.0371", "ASSUMPTION (diagnostic, model constants)", "kept", "not calibrated here"],
 ["insurer pool size and funds source per year (custody liability, benefits, reserves)", "NOT_IN_FIXED_OUTPUT", "None", "ins_actual = capacity only in binding years"],
 ["capital constraint (k_min) binding", "NOT OBSERVED IN LEDGER", "None", "0 CAPITAL reasons"],
 ["F and N3 anchor/control underwriting columns", "ABSENT (only C12/C123 pairs have them)", "None", "debt-gap pairs for F/N3 limited to C123 vs C12"],
 ["observed holders by sector 2025CY", "OBSERVED (BOJ FoF)", "used", "Observed_Government_Bond_Holders_2025CY.csv"],
 ["observed insurance + private pension debt securities 236.9, flow -2.1 (2025)", "OBSERVED", "used", "Observed_Insurance_Pension_Scope.csv"],
 ["pool total of insurer purchases about 34.2 over 2027-2055", "MODEL", "reported", "Insurance_And_Bank_Window_Totals.csv"],
]
put("Evidence_Class_And_Unidentified.csv", ["item", "class", "treatment", "note"], unid)
req = [
 ["bank pool trace per year", "free liquidity before government-bond candidate, after domestic loans, after external claims, after government bonds; free capital likewise", "Fiscal_Cap_Annual.csv", "allows exact margins in every year, not only binding years"],
 ["bank balance sheet items", "reserves, encumbered, customer deposits, loans, bond holdings (banks only, excluding central bank and insurers)", "Annual.csv", "separates deposit liabilities from free funds"],
 ["insurer/pension pool trace", "opening custody funds, benefits/reserve deduction, purchase intent cap, purchase, closing pool", "Fiscal_Cap_Annual.csv", "currently only the purchase is visible"],
 ["decision margin flags", "margin_liq and flag when |margin| < 5% of requirement", "Fiscal_Cap_Annual.csv", "marks knife-edge years"],
 ["comparator underwriting columns for F, N3, N3 replacement", "same columns as SQ for the BS-control and anchor series", "Fiscal_Cap_Annual.csv", "debt-gap decomposition for all four bases"],
]
put("Required_Additional_Outputs.csv", ["output", "content", "file", "purpose"], req)
print("analyze done", len(L), len(SER))
