"""Deterministic diagnostics from fixed outputs only (no native re-run, no 100-series recompute). usage: analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, timing as T
inp, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); N = C.num
def w(name, rows, cols=None):
    cols = cols or list(rows[0].keys())
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f, lineterminator="\n"); wr.writerow(cols)
        for r in rows: wr.writerow([("" if r.get(c) is None else (repr(r[c]) if isinstance(r[c], float) else r[c])) for c in cols])
CS = C.rows(inp, "w3", "Results/Cases_2041.csv"); AN = {(r["series"], int(r["year"])): r for r in C.rows(inp, "w3", "Results/Annual.csv")}
DK = {(r["series"], int(r["year"])): r for r in C.rows(inp, "w2", "Results/Debt_Key_Window.csv")}
# ---- 1. branch table + identities ----
bt = []
for r in CS:
    f = lambda k: N(r[k]); lq = T.free_liquidity(f("reserves_screen"), f("deposits_screen"))
    bt.append(dict(case=r["case"], policy=r["policy"] + "/" + r["tax"], seed=f("seed"), damping=f("damping"), no_stepper=r["no_stepper"], projection=r["projection"], label=r["active"], classification=r["classification"],
                   real_gdp=f("real_gdp"), desired_real=f("desired_real"), capacity=f("capacity"), firm_investment=f("firm_investment"), principal=f("principal"), due=f("due"), principal_gap=f("due") - f("principal"),
                   repayment_funds=f("repayment_funds"), approval=f("approval"), liquidity_reported=f("liquidity"), liquidity_identity_resid=lq - f("liquidity"), cap_from_liquidity=T.credit_cap_from_free(f("liquidity")),
                   approval_minus_cap=f("approval") - T.credit_cap_from_free(f("liquidity")), max_residual=f("max_residual")))
w("Branch_Table_2041.csv", bt)
# ---- 2. screen dependence (opening information vs same-year flow) ----
ser = {"SQ": "CAP_ON1_SQ_ANCHOR", "F": "CAP_ON1_F_ANCHOR", "N3": "CAP_ON1_N3_ANCHOR", "N3_BOTH": "CAP_ON1_N3_BOTH_ANCHOR"}
rep = {"SQ": ("SQ_SEED08", "SQ_SEED12"), "F": ("F_SEED08", "F_SEED12"), "N3": ("N3_SEED08", "N3_SEED12"), "N3_BOTH": ("BOTH_BASE", "BOTH_SEED08", "BOTH_SEED09")}
CD = {r["case"]: r for r in CS}; sd = []
for p, cases in rep.items():
    d = DK[(ser[p], 2041)]; ro, do = N(d["bank_reserves_open_proxy"]), N(d["bank_deposits_open"])
    for c in cases:
        x = CD[c]; s = T.screen_dependence(ro, do, N(x["reserves_screen"]), N(x["deposits_screen"]))
        sd.append(dict(policy=p, case=c, label=x["active"], reserves_open=ro, deposits_open=do, reserves_screen=N(x["reserves_screen"]), deposits_screen=N(x["deposits_screen"]), free_open=s["free_open"], free_screen=s["free_screen"],
                       flow_part=s["flow_part"], cap_open_information=T.credit_cap_from_free(s["free_open"]), cap_screen=T.credit_cap_from_free(s["free_screen"]), approval_observed=N(x["approval"]), reserves_change_open_to_screen=N(x["reserves_screen"]) - ro, deposits_change_open_to_screen=N(x["deposits_screen"]) - do))
w("Screen_Dependence_2041.csv", sd)
# ---- 3. allocation pairs at identical GDP (continuum evidence) ----
pairs = []
for a, b, tag in (("SQ_SEED08", "SQ_SEED12", "SQ"), ("F_SEED08", "F_SEED12", "F"), ("N3_SEED08", "N3_SEED12", "N3"), ("BOTH_BASE", "BOTH_SEED11", "N3_BOTH same label"), ("BOTH_SEED08", "BOTH_SEED09", "N3_BOTH different label")):
    x, y = CD[a], CD[b]; g = lambda k, z: N(z[k]); dP = g("principal", y) - g("principal", x); dI = g("firm_investment", y) - g("firm_investment", x)
    pairs.append(dict(pair=tag, case_a=a, case_b=b, same_label=x["active"] == y["active"], label_a=x["active"], label_b=y["active"], delta_real_gdp=g("real_gdp", y) - g("real_gdp", x), delta_principal=dP, delta_firm_investment=dI,
                      delta_approval=g("approval", y) - g("approval", x), delta_repayment_funds=g("repayment_funds", y) - g("repayment_funds", x), delta_reserves=g("reserves_screen", y) - g("reserves_screen", x), delta_deposits=g("deposits_screen", y) - g("deposits_screen", x),
                      slope_dI_dP=T.pair_slope(dP, dI), delta_desired_real=g("desired_real", y) - g("desired_real", x), both_capacity_bound=(x["active"].endswith("CAPACITY") and y["active"].endswith("CAPACITY"))))
w("Allocation_Pairs_2041.csv", pairs)
# ---- 4. seed -> branch map (N3 replacement 100%) ----
sm = [dict(case=r["case"], seed=N(r["seed"]), damping=N(r["damping"]), no_stepper=r["no_stepper"], projection=r["projection"], label=r["active"], real_gdp=N(r["real_gdp"]), firm_investment=N(r["firm_investment"]), stepper_updates=r["stepper_updates"], raw_outside=r["raw_outside"])
      for r in CS if r["policy"] == "N3" and r["tax"] == "BOTH"]
w("Seed_Branch_Map.csv", sm)
grp = T.seed_branch_groups([(N(r["seed"]), r["active"]) for r in CS if r["policy"] == "N3" and r["tax"] == "BOTH" and r["damping"] == "0.35" and r["no_stepper"] == "0" and r["projection"] == "0"])
# ---- 5. candidate evaluation (static, assumptions explicit) ----
dB = DK[(ser["N3_BOTH"], 2041)]; dep_open = N(dB["nfc_deposit_open"]); due = N(dB["inc_due_total"]); wanted = N(CD["BOTH_BASE"]["approval"]) * 0 + 133.56001528227074   # request base reported in prior Claude/Work trace (credit demand with zero internal funds)
exp_op = N(DK[(ser["N3_BOTH"], 2040)]["operating_cash_raw"]); cap_open = T.credit_cap_from_free(T.free_liquidity(N(dB["bank_reserves_open_proxy"]), N(dB["bank_deposits_open"])))
cand = []
for c, label in (("BOTH_BASE", "current-simultaneous solution A"), ("BOTH_SEED08", "branch B"), ("BOTH_SEED09", "branch C")):
    x = CD[c]; Fobs = N(x["repayment_funds"]); realised_op = Fobs - dep_open
    # realised funds ex-borrowing: exported (A) or inferred = paid when funds-binding (B, C)
    r = T.plan_and_realise(dep_open, exp_op, realised_op, due, wanted, cap_open)
    cand.append(dict(case=c, branch=label, assumption_expected_operating_cash="2040 realised operating cash (static extrapolation; NOT identified from sources)", expected_operating_cash=exp_op, opening_deposit=dep_open, due=due, wanted=wanted, cap_opening_information=cap_open,
                     realised_funds_ex_borrowing=Fobs, plan_principal=r["principal_plan"], plan_internal=r["internal_plan"], plan_credit=r["credit"], plan_investment=r["investment_plan"], expectation_error_funds=r["expectation_error"],
                     real_principal=r["principal_real"], real_arrears=r["arrears"], real_investment=r["investment_real"], real_credit_used=r["credit_used"], unfunded_orders=r["unfunded_orders"], closing_deposit=r["closing_deposit"],
                     observed_principal=N(x["principal"]), observed_investment_budget_approval=N(x["approval"]), note="diagnostic arithmetic on fixed inputs; realised funds taken from the simultaneous branch (not re-solved)"))
w("Candidate_Evaluation_2041.csv", cand)
# ---- 6. policy comparison conditional on branch ----
pol = []
BR = {"current": "CAP_ON1_N3_BOTH_ANCHOR", "B_seed0.8": "DEBT_LOW_SEED_N3_BOTH", "C_seed0.9": "EQ_BOTH_SEED09_FULL"}
OTH = {"SQ": ("CAP_ON1_SQ_ANCHOR", "EQ_SQ_SEED12_FULL"), "F": ("CAP_ON1_F_ANCHOR", "EQ_F_SEED12_FULL"), "N3": ("CAP_ON1_N3_ANCHOR", None)}
for y in (2041, 2042, 2045, 2050, 2055):
    gdp = lambda s: N(AN[(s, y)]["real_gdp"])
    br = {k: gdp(s) for k, s in BR.items()}; row = dict(year=y, **{"N3_BOTH_" + k: v for k, v in br.items()}, **{"SQ_current": gdp(OTH["SQ"][0]), "SQ_seed1.2": gdp(OTH["SQ"][1]), "F_current": gdp(OTH["F"][0]), "F_seed1.2": gdp(OTH["F"][1]), "N3_current": gdp(OTH["N3"][0])})
    row["N3_BOTH_branch_spread"] = T.branch_spread(list(br.values()))
    row["other_policy_branch_spread_SQ"] = abs(row["SQ_current"] - row["SQ_seed1.2"]); row["other_policy_branch_spread_F"] = abs(row["F_current"] - row["F_seed1.2"])
    row["policy_range_current"] = T.branch_spread([br["current"], row["SQ_current"], row["F_current"], row["N3_current"]])
    for k, v in br.items(): row["rank_N3_BOTH_" + k + "_among_4"] = T.rank_of(v, [row["SQ_current"], row["F_current"], row["N3_current"]])
    for k, v in br.items(): row["N3_BOTH_minus_N3_" + k] = v - row["N3_current"]
    pol.append(row)
w("Policy_Branch_Conditional.csv", pol)
# ---- 7. timeline / information sets (documentation table; evidence cites fixed files) ----
tl = [("1 opening confirmed", "Opening balances: NFC deposit, incremental loans/arrears, bank reserves & deposits (open proxy), capital stock", "confirmed at start of year", "observed model state", "Debt_Key_Window: nfc_deposit_open, bank_reserves_open_proxy, bank_deposits_open"),
      ("2 contractual", "Scheduled principal (5-year equal instalments of pooled incremental loans) + carried arrears = due 91.538", "known at start of year", "contract-based model rule", "w2 Report s1; Debt_Key_Window inc_due_*"),
      ("3 expectation", "Expected operating cash / sales; planned replacement (F_repl_wanted)", "formed before settlement", "UNIDENTIFIED in fixed outputs (no expectation variable exported)", "absence in Annual/Debt_Key_Window columns"),
      ("4 current realised", "Sales settlement, operating cash, taxes, household consumption, GDP guess; repayment funds R2 (post-settlement deposit with trial repayment added back, current borrowing removed)", "same-year, endogenous to GDP guess", "model rule (simultaneous)", "w2 Interface; Cases_2041 repayment_funds"),
      ("5 bank screen", "Reserves and deposits at screen time = opening +/- same-year cash effects of the trial; free liquidity = reserves - 0.1316 x deposits; cap = free/0.1816", "uses same-year realised flows (look-ahead relative to decision time)", "model rule; liq_min is a model parameter, not the statutory ratio", "Screen_Dependence_2041.csv; w2 Report (open 243.241 -> screen 229.488)"),
      ("6 execution", "Investment order = internal funds after principal + approved credit; execution and receipt by capital-goods sellers feeds sales in the same year", "same-year (closes the loop 4->6->4)", "model rule (simultaneous)", "Branch_Table_2041.csv identities"),
      ("7 closing", "Closing deposit = funds - paid + credit draw (2041 current solution, residual 1e-9)", "year end", "identity", "prior Claude Deposit_Identity_2041")]
w("Timeline_Information_Sets.csv", [dict(stage=a, content=b, information_timing=c, status=d, evidence=e) for a, b, c, d, e in tl])
# ---- 8. sources (institutional facts), ranges of applicability ----
src = [("S1", "Civil Code Art.136(1) (期限は債務者の利益のために定めたものと推定), Art.137 (期限の利益の喪失: 破産手続開始・担保の滅失/減少・担保供与義務不履行)", "https://www.mc-law.jp/?p=28547 ; https://www.mc-law.jp/?p=30076 (secondary commentary; e-Gov statute text not fetched)", "institutional fact (law)", "Repayment on due dates is the debtor's obligation; deferral requires a contract change or loss-of-benefit event. Practical loan contracts add own acceleration clauses (https://keiyaku-watch.jp/media/keiyakuruikei/kigennoriekisoushitsujoukou/). Not evidence for the model's 5-year pooled schedule.", "Japan, civil loans"),
       ("S2", "FSA comprehensive supervisory guideline for SMEs/regional financial institutions II-4-1: institutions expected to ensure smooth funding and consider changes of loan terms (貸付条件の変更等)", "https://www.fsa.go.jp/news/24/ginkou/20130321-1/04.pdf (new/old comparison table, 2013)", "institutional fact (supervisory expectation)", "Term modification is an institutionally recognised practice but case-by-case; no universal repayment priority or automatic deferral. No contract basis for deferral is identified in SPE inputs.", "SME/regional lenders; not a rule for all firms"),
       ("S3", "BOJ explainer: with abundant BOJ funding since the 2000s many institutions hold excess reserves; reserve requirement system covers banks, shinkin >JPY160bn, Norinchukin", "https://www.boj.or.jp/about/education/oshiete/seisaku/b33.htm", "institutional fact", "Reserve requirement is not the practical binding limit on lending when excess reserves are the norm; reserves are not a per-loan prerequisite.", "Japan, post-2000s"),
       ("S4", "BOJ statistics note: reserve maintenance period is 16th of the month to 15th of the next month; averages are used", "https://www.boj.or.jp/statistics/outline/note/notest1.htm ; https://www.boj.or.jp/mopo/measures/term_cond/yoryo37.htm (interest on excess balances computed over the maintenance month from daily balances)", "institutional fact", "Required reserves are an average over a one-month maintenance period, not an instantaneous year-end screen.", "Japan reserve requirement system"),
       ("S5", "BOJ published statutory reserve ratios (1991/10/16): 0.05%-1.3% depending on deposit class and size", "https://www.boj.or.jp/statistics/boj/other/reservereq/junbi.htm", "institutional fact", "Model liq_min 0.1316 (13.16%) is about 10x the highest statutory ratio shown; it is a model liquidity parameter whose empirical basis is not identified here.", "Japan statutory ratios"),
       ("S6", "Tankan capex plan commentary: fiscal-year capex plans start in March and are revised in later surveys (large manufacturers usually revised down, SME non-manufacturers revised up as plans progress)", "https://www.murc.jp/wp-content/uploads/2024/04/tankan_res_2404_01.pdf ; https://www.murc.jp/wp-content/uploads/2025/10/tankan_res_2510_01.pdf (private research reports summarising BOJ Tankan)", "observation (secondary)", "Capital expenditure is planned ahead of the year and revised during it; plan and realisation differ systematically. Supports an expectation/plan stage; does not identify firms' repayment-vs-investment priority.", "Tankan sample; large/SME differ"),
       ("S7", "SPE fixed Work outputs (Cases_2041, Debt_Key_Window)", "fixed commits a8ba9631 / be1b5397", "model observation", "All branch quantities are model outputs.", "SPE only")]
w("Sources.csv", [dict(id=a, content=b, locator=c, category=d, relevance_and_limits=e, applicability=f) for a, b, c, d, e, f in src])
# ---- 9. unidentified ----
un = [("firm expectation of operating cash / sales within the year", "no expectation variable in fixed outputs; candidate uses 2040 realised cash as an explicit assumption"), ("contractual basis for deferral/refinancing of the 91.5 principal", "not in inputs; inc_refinance_identified empty; sources S1,S2 give no universal rule"),
      ("empirical basis of liq_min=0.1316 and the screen-time reserve definition", "model parameter; statutory ratio is <=1.3% (S5)"), ("branch-specific operating cash for non-simultaneous (staged) recomputation", "needs native staged run; decomposition of operating cash by sales source not exported"),
      ("why same-year flows raise reserves/deposits more in funds-binding branches", "cash-effect decomposition (settlement ledger) not exported per branch"), ("uniqueness / basin geometry / count of fixed points", "finite probes only"), ("which branch (if any) corresponds to real economy", "no identifying evidence; selection not possible"),
      ("actual Japanese corporate repayment-vs-investment priority", "heterogeneous practice; no single universal order identified")]
w("Unidentified.csv", [dict(item=a, reason=b) for a, b in un])
print("analyze done", len(bt), len(sd), len(pairs), grp)
