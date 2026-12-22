"""Deterministic diagnostics from fixed outputs only (no native re-run; no recomputation of the 95 series). usage: analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv, math, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, waterfall as W
inp, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
N = C.num; COST = 0.18159428651214327; LIQ_MIN = 0.13159428651214328
def w(name, rows, cols=None):
    cols = cols or list(rows[0].keys())
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f, lineterminator="\n"); wr.writerow(cols)
        for r in rows: wr.writerow([("" if r.get(c) is None else (repr(r[c]) if isinstance(r[c], float) else r[c])) for c in cols])
A = C.rows(inp, "wk", "Results/Annual.csv"); S = collections.defaultdict(dict)
for r in A: S[r["series"]][int(r["year"])] = r
NA = C.rows(inp, "wk", "Results/Native_Annual.csv"); NS = collections.defaultdict(dict)
for r in NA: NS[r["series"]][int(r["year"])] = r
T = {int(r["year"]): r for r in C.rows(inp, "wk", "Results/ON1_N3_2041_Trace.csv")}
g = lambda s, y, k: N(S[s][y][k])
# ---- 1. similar-event scan over all 95 series ----
ev = []
for s in sorted(S):
    yrs = sorted(S[s]); vals = [g(s, y, "I_firm") for y in yrs]
    for thr in (0.7, 0.9):
        for i in W.scan_collapse(vals, thr):
            y = yrs[i]
            ev.append(dict(series=s, family=("capital-scope ON-1" if s.startswith("CAP_ON1") else "capital-scope ON-2" if s.startswith("CAP_ON2") else "legacy/other"), year=y, threshold=thr,
                           I_firm_prev=vals[i - 1], I_firm=vals[i], ratio=vals[i] / vals[i - 1], real_gdp=g(s, y, "real_gdp"), capacity=g(s, y, "capacity"),
                           demand_excess_real=g(s, y, "demand_excess_real"), gdp_constraint=S[s][y].get("gdp_constraint") or S[s][y].get("branch")))
w("Event_Scan.csv", ev)
# ---- 2. firm funds chain (trace) ----
fc = []
for y in sorted(T):
    t = T[y]; op, pr, bc, bud, appr = N(t["D_nfc_operating_cash_raw"]), N(t["D_principal"]), N(t["D_nfc_cash_before_credit"]), N(t["D_nfc_investment_budget"]), N(t["approved_nfc"])
    legacy = N(t["D_legacy_credit_room"]); demand = N(t["demand_nfc"]); wanted = (bc + demand) if demand > 0 else bud   # request base (W_repl+W_exp)*share = cash_before_credit + credit demand
    r = W.waterfall(op, pr, 1e18, wanted, N(t["cap_liquidity"]), "EXISTING")
    fc.append(dict(year=y, binding_gdp=("DEMAND" if N(t["desired_real"]) < N(t["capacity"]) - 1e-9 else "CAPACITY"), operating_cash_raw=op, principal=pr, cash_before_credit_reported=bc, cash_before_credit_identity=max(0., op - pr),
                   identity_residual=bc - max(0., op - pr), legacy_room=legacy, credit_demand=demand, credit_approved=appr, cap_liquidity=N(t["cap_liquidity"]), cap_capital=N(t["cap_capital"]),
                   investment_budget_reported=bud, budget_identity=bc + legacy + appr, budget_residual=bud - (bc + legacy + appr), request_base_wanted=wanted, replacement_wanted_reported=N(t["F_repl_wanted"]), I_firm=N(t["I_firm"]),
                   I_firm_over_wanted=N(t["I_firm"]) / wanted, bank_free_liquidity_implied=N(t["cap_liquidity"]) * COST, approval_ratio=(appr / demand if demand else None),
                   screen_reason=t["bank_nfc_screen_reason"], waterfall_existing_invest=r["investment"], waterfall_residual=r["investment"] - min(wanted, bc + legacy + appr)))
w("Firm_Funds_Chain.csv", fc)
# ---- 3. 2040->2041 change split ----
t0, t1 = T[2040], T[2041]
sp = W.avail_change_split(N(t0["D_nfc_operating_cash_raw"]), N(t0["D_principal"]), N(t1["D_nfc_operating_cash_raw"]), N(t1["D_principal"]))
w("Avail_Change_Split_2040_2041.csv", [dict(item="operating cash change", value=sp["op_part"]), dict(item="principal increase (sign: reduces cash)", value=sp["principal_part"]),
   dict(item="unclipped change in (op - principal)", value=sp["unclipped_change"]), dict(item="reported cash_before_credit change", value=N(t1["D_nfc_cash_before_credit"]) - N(t0["D_nfc_cash_before_credit"])),
   dict(item="share of unclipped change from principal", value=sp["principal_part"] / sp["unclipped_change"]), dict(item="share from operating cash", value=sp["op_part"] / sp["unclipped_change"])])
# ---- 4. static sufficiency test (fixed-input arithmetic, not endogenous) ----
suff = []
base41 = N(T[2041]["D_nfc_cash_before_credit"]) + N(T[2041]["demand_nfc"]); need = N(T[2041]["D_principal"]) + base41
for lab, op in (("2041 reported", N(T[2041]["D_nfc_operating_cash_raw"])), ("2040 level", N(T[2040]["D_nfc_operating_cash_raw"])), ("2039 level", N(T[2039]["D_nfc_operating_cash_raw"])),
                ("2042 level", N(T[2042]["D_nfc_operating_cash_raw"])), ("2043 level", N(T[2043]["D_nfc_operating_cash_raw"]))):
    ex = W.waterfall(op, N(T[2041]["D_principal"]), 1e18, base41, N(T[2041]["cap_liquidity"]), "EXISTING")
    mf = W.waterfall(op, N(T[2041]["D_principal"]), 1e18, base41, N(T[2041]["cap_liquidity"]), "MAINTENANCE_FIRST")
    suff.append(dict(operating_cash_assumption=lab, operating_cash=op, needed_for_full_internal_investment=need, covers_need=op >= need, existing_rule_investment=ex["investment"],
                     existing_rule_shortfall=ex["shortfall"], maintenance_first_investment_DIAGNOSTIC=mf["investment"], maintenance_first_deferred_principal_DIAGNOSTIC=mf["deferred"],
                     note="principal held at the 2041 reported 91.538 (lower bound of due); liquidity cap held at reported 0.00104; operating cash NOT re-solved"))
w("Sufficiency_Test_2041.csv", suff)
# ---- 5. condition comparison (same policy: R0 / ON-1 / ON-2) ----
cc = []
for pol, off, on1, on2 in (("SQ", "BI_R0_SQ_ANCHOR", "CAP_ON1_SQ_ANCHOR", "CAP_ON2_SQ_ANCHOR"), ("F", "BI_R0_F_ANCHOR", "CAP_ON1_F_ANCHOR", "CAP_ON2_F_ANCHOR"),
                           ("N3共通個人税", "BI_R0_N3_ANCHOR", "CAP_ON1_N3_ANCHOR", "CAP_ON2_N3_ANCHOR"), ("N3置換100%", "BI_R0_N3_BOTH_ANCHOR", "CAP_ON1_N3_BOTH_ANCHOR", "CAP_ON2_N3_BOTH_ANCHOR")):
    for y in range(2030, 2046):
        row = dict(policy=pol, year=y)
        for lab, s in (("R0", off), ("ON1", on1), ("ON2", on2)):
            d = g(s, y, "defl")
            row[lab + "_I_firm_real"] = g(s, y, "I_firm") / d; row[lab + "_depreciation_real"] = g(s, y, "depreciation_real"); row[lab + "_formation_real"] = g(s, y, "formation_real")
            row[lab + "_operating_cash_raw"] = g(s, y, "D_nfc_operating_cash_raw"); row[lab + "_investment_budget"] = g(s, y, "D_nfc_investment_budget")
            row[lab + "_real_gdp"] = g(s, y, "real_gdp"); row[lab + "_demand_excess"] = g(s, y, "demand_excess_real")
        row["ON1_over_R0_depreciation"] = row["ON1_depreciation_real"] / row["R0_depreciation_real"]; row["ON1_over_R0_I_firm_real"] = row["ON1_I_firm_real"] / row["R0_I_firm_real"]
        cc.append(row)
w("Condition_Comparison.csv", cc)
# ---- 6. transmission 2040-2043 (arithmetic differences of fixed outputs) ----
s = "CAP_ON1_N3_BOTH_ANCHOR"; tr = []
for y in range(2039, 2045):
    d = g(s, y, "defl"); r = NS[s][y]
    tr.append(dict(year=y, real_gdp=g(s, y, "real_gdp"), capacity=g(s, y, "capacity"), desired_real=g(s, y, "desired_real"), gdp_constraint=r["gdp_constraint"], I_firm_real=g(s, y, "I_firm") / d,
                   hh_cash_consumption_real=N(r["hh_cash_consumption_real_2026"]), hh_disposable_real=N(r["hh_disposable_real_2026"]), formation_real=g(s, y, "formation_real"), depreciation_real=g(s, y, "depreciation_real"),
                   capital_open=g(s, y, "capital_open"), capital_close=g(s, y, "capital_close"), net_investment=g(s, y, "formation_real") - g(s, y, "depreciation_real"),
                   nominal_tax=N(r["nominal_tax"]), gg_pb=N(r["gg_pb"]), uncovered_need=N(r["uncovered_need"]), gg_debt=N(r["gg_debt"]),
                   unrealised_firm_investment=N(r["capital_unrealised_firm_investment"]), unrealised_hh_consumption=N(r["capital_unrealised_hh_consumption"]), replacement_shortfall=N(r["capital_replacement_shortfall"])))
w("Demand_Transition_2039_2044.csv", tr)
# next-year capacity effect: ln(K_2042 open reported) vs a no-collapse arithmetic (2041 formation at 2040 level), fixed-input
k41 = g(s, 2042, "capital_open"); k_alt = g(s, 2041, "capital_open") * (1 - float(NS[s][2041]["capital_scope_depreciation_rate"])) + g(s, 2040, "formation_real")
w("Capital_Effect_2042.csv", [dict(item="K_open_2042 reported", value=k41), dict(item="K_open_2042 if 2041 formation equalled 2040 formation (fixed-input arithmetic)", value=k_alt),
   dict(item="dlnCapacity_2042 (0.35 x ln ratio)", value=0.35 * math.log(k41 / k_alt)), dict(item="capacity 2042 reported", value=g(s, 2042, "capacity"))])
# ---- 7. credit screen reproduction ----
cs = []
for y in sorted(T):
    t = T[y]; a, b = W.credit_screen(N(t["demand_nfc"]), N(t["cap_liquidity"]), N(t["cap_capital"]), float("inf"))
    cs.append(dict(year=y, demand=N(t["demand_nfc"]), cap_liquidity=N(t["cap_liquidity"]), cap_capital=N(t["cap_capital"]), approved_reported=N(t["approved_nfc"]), approved_recomputed=a, binding_recomputed=b,
                   binding_reported=t["binding"], implied_free_liquidity=N(t["cap_liquidity"]) * COST, implied_required_reserve_release_per_unit=LIQ_MIN))
w("Credit_Screen_Reproduction.csv", cs)
# ---- 8. arrears pattern in OFF/R1/R2 series (reference, fixed Credit_Annual of b51ac447) ----
CA = C.rows(inp, "bi", "Results/Credit_Annual.csv"); ar = []
for r in CA:
    if r["series"] in ("FR_N3_BOTH_ANCHOR", "BI_R1_N3_BOTH_ANCHOR", "BI_R2_N3_BOTH_ANCHOR", "FR_SQ_ANCHOR"):
        due = N(r["scheduled_due"]) or 0.; pr = N(r["principal_nfc"]) or 0.
        ar.append(dict(series=r["series"], year=int(r["year"]), scheduled_due=due, principal_nfc=pr, arrears_nfc_close=N(r["arrears_nfc_close"]), incremental_loans_close=N(r["incremental_loans_close"]), repayment_funds_nfc=N(r["repayment_funds_nfc"]), paid_over_due=(pr / due if due else None)))
w("Arrears_Reference_OFF.csv", ar)
# ---- 9. code trace ----
trace = []
def scan(tag, rel, pats):
    for i, line in enumerate(open(C.path(inp, tag, rel), encoding="utf-8").read().split("\n"), 1):
        for pat, role in pats:
            if re.search(pat, line):
                trace.append(dict(file=C.FIXED[tag][1] + rel, commit=C.FIXED[tag][0], line=i, role=role, text=line.strip()[:200])); break
scan("fa", "fin_credit.py", [(r"maturity=5", "incremental-loan maturity 5y (scheduled = outstanding/5, pooled)"), (r"scheduled = min", "scheduled principal"), (r"paid = min\(due, funds\)", "repayment limited by borrower funds"),
      (r"return paid, due - paid", "unpaid -> arrears"), (r"cap_liq = ", "bank liquidity cap"), (r"free_liq =", "free liquidity = reserves - liq_min x deposits"), (r"cap_nfc = ", "borrower cap"),
      (r"a_nfc = min", "approval = min(demand, borrower cap)"), (r"scale = ", "pro-rata scale vs bank cap"), (r"class Session", "trial/commit/discard session")])
scan("fa", "NativeCredit.py", [(r"def before", "initial controls (principal 0 on first iteration)"), (r"credit_funds_nfc", "funds for repayment = opening NFC deposits"), (r"def evaluate", "screen then trial"), (r"outcome\[\"principal_nfc\"\]", "principal control fed back"), (r"session.trial", "trial only (commit later)")])
scan("fa", "AgentYear.patch", [(r"avail_n = max", "avail_n = max(0, avail_n - credit_repay_nfc)"), (r"fund_n = avail_n \+ room_n", "fund_n = avail_n + room_n"), (r"credit_request_nfc", "credit request = (W_repl+W_exp)*share - avail - legacy room"),
      (r"credit_funds_nfc", "credit_funds_nfc = opening NFC deposit"), (r"repay_loan", "principal repaid through ledger")])
scan("dc", "AgentYear.patch", [(r"D_nfc_cash_before_credit", "D_* diagnostic export"), (r"D_principal", "principal export")])
scan("ay", "AgentYear.py", [(r"for i in range\(1,401\)", "annual iteration cap 400"), (r"guess=\[u\+0\.35", "damped update 0.35"), (r"target=\[min\(cap", "real GDP = min(capacity, latent/d)"), (r"latent=row", "latent demand"), (r"TOL", "tolerance use")])
scan("wk", "Code/AgentYear.patch", [(r"SPE_CAPITAL_SCOPE|capital_scope", "capital scope switch")])
w("Code_Trace.csv", trace)
print("analyze done", len(ev), len(trace))
