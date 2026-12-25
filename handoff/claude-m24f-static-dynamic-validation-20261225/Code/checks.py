"""M24f checks.  checks.py RUNS STAGE   (from the delivery root).  Criteria: Logs/Expectations.md, written before the runs.
Old checks are re-evaluated with their old criteria and keep their status; new checks do not replace them."""
import csv, math, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decompose as dc, n3_trace
R, S = sys.argv[1:3]
M24E = "../claude-m24e-taxbase-statistics-integration-20261225"
TOL = 1e-8
cases = {r["case"]: r for r in csv.DictReader(open("Config/Cases.csv", encoding="utf-8"))}
table = {}
for r in csv.DictReader(open(f"{M24E}/Data/Common_Base_Input_IO2020_M24e.csv", encoding="utf-8")):
    table[r["class"]] = dict(share=float(r["numerator_trn"]) / float(r["denominator_trn"]), theta=float(r["taxable_input_share"]))
e = [r for r in csv.DictReader(open(f"{M24E}/Data/F_Base_Input_EDU_UpperBound_M24c.csv", encoding="utf-8")) if r["category"] == "EDU"][0]
EDU = float(e["numerator_trn"]) / float(e["denominator_trn"])
P = lambda c: f"{R}/X_{c}"
rd = lambda c, f: pd.read_csv(f"{P(c)}/{f}.csv")
out = []
def chk(group, i, d, ok, v, n=""):
    out.append([group, i, d, ok if isinstance(ok, str) else ("PASS" if ok else "FAIL"), v, n])
def files(c): return {f for f in os.listdir(P(c)) if f.endswith(".csv")}
def diff(a, b, skip=()):
    A, B = files(a) - set(skip), files(b) - set(skip)
    return [f for f in sorted(A & B) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()], sorted(A ^ B), len(A & B)

# ---- regression / observation-only / switch wiring
for c, v in cases.items():
    if v["profile"] == "0_LAW_REGRESSION":
        d, x, n = diff(c, v["reference"]); chk("R", "R1_" + c, f"default-OFF regression vs {v['reference']}", not d and not x and n == 85, f"{n-len(d)}/{n} identical")
    elif v["reference"]:
        d, x, n = diff(c, v["reference"], ("Tax_Audit_Annual.csv",)); chk("R", "R2_" + c, f"audit ON vs {v['reference']}: identical apart from Tax_Audit", not d and not x, f"{n-len(d)}/{n} identical {d} {x}")
for a, b in (("F24TOQ", "F24BQ"), ("F24POQ", "F24HQ")):
    d, x, n = diff(a, b, ("Tax_Audit_Annual.csv", "Common_Base_Annual.csv")); chk("R", "R3_" + a, f"SQ switch wiring vs {b}", not d and set(x) <= set(), f"{n-len(d)}/{n} identical {d} {x}")
d, x, n = diff("F24HC2", "F24HC"); chk("R", "R4", "repeat run identical", not d and not x, f"{n-len(d)}/{n} identical")

# ---- load audit frames
F, A = {}, {}
for c, v in cases.items():
    if v["profile"] == "0_LAW_REGRESSION": continue
    br = tuple(x for x in v["broaden"].split(",") if x)
    F[c], A[c] = dc.load(P(c), v["law"] == "1", table, EDU, br, bool(br))
mx = {k: 0.0 for k in ("S1", "D1", "C1", "C2", "C3", "C4")}; d2 = -1e9; d2b = 0.0; ident = []
for c, v in cases.items():
    pt = rd(c, "Policy_Tax").set_index("year")
    for y in pt.index:
        rs, rf = dc.rates(v["policy"], y, v["law"] == "1", pt.rate_standard[y])
        mx["S1"] = max(mx["S1"], abs(rs - pt.rate_standard[y]), abs(rf - pt.rate_food[y]))
    if c not in F: continue
    f, a = F[c], A[c]; t = rd(c, "Transactions")
    hh = t[(t.payer == "HH") & t["item"].isin(["consumption_incl_vat", "consumption_incl_vat_import_content"])].groupby("year").amount_nominal_trn.sum()
    gv = t[(t.payee == "GOV") & (t["item"] == "consumption_tax")].groupby("year").amount_nominal_trn.sum()
    fs = rd(c, "Fiscal_Source_Components").groupby("year").consumption_tax.sum()
    for y in f.index:
        mx["D1"] = max(mx["D1"], abs(f.independent_tax[y] - f.accrued[y]))
        mx["C1"] = max(mx["C1"], abs(f.B[y] - hh[y]) / f.B[y]); mx["C2"] = max(mx["C2"], abs(a.accrued[y] - a.cash[y] - a.unpaid[y]))
        mx["C3"] = max(mx["C3"], abs(a.cash[y] + 0 - gv[y])); mx["C4"] = max(mx["C4"], abs(a.accrued[y] - fs[y]))
        if a.base_mode[y] != "NONE":
            d2 = max(d2, a.base_adjust[y] - a.moved[y])
            d2b = max(d2b, abs(f.B[y] * (f.tau_separated[y] + f.tau_moved[y] + f.tau_broad_out[y] + f.tau_broad_credit[y]) - a.base_adjust[y]))
    for y in f.index: ident.append(dict(case=c, year=y, gross=f.B[y], ledger_hh_consumption=hh[y], independent_tax=f.independent_tax[y], accrued=a.accrued[y], cash=a.cash[y], unpaid=a.unpaid[y], old_cash=a.old_cash[y], government_receipt=gv[y], fiscal_components=fs[y], base_adjust=a.base_adjust[y], moved_sq_tax=a.moved[y]))
pd.DataFrame(ident).to_csv("Data/Dynamic_Connection_Annual_M24f.csv", index=False, float_format="%.12g")
chk("S", "S1", "independent rate table = executed rates, all cases and years", mx["S1"] < 1e-12, f"max {mx['S1']:.1e}")
chk("D", "D1", "independent formula B*tau+held+medical = ledger accrued, all audit cases", mx["D1"] <= TOL, f"max {mx['D1']:.1e}")
chk("D", "D2", "same-base bound: adjustment on the case's own B <= moved SQ tax on the same B", d2 <= 1e-12, f"max excess {d2:.1e}")
chk("D", "D2b", "independent adjustment on own B = engine base_adjust", d2b <= TOL, f"max {d2b:.1e}")
chk("C", "C1", "gross = ledger household consumption lines (relative)", mx["C1"] <= 1e-8, f"max {mx['C1']:.1e}", "tolerance fixed after seeing three years of one M24e run")
chk("C", "C2", "accrued = cash + unpaid", mx["C2"] <= TOL, f"max {mx['C2']:.1e}")
chk("C", "C3", "cash = consumption tax received by GOV in Transactions", mx["C3"] <= TOL, f"max {mx['C3']:.1e}")
chk("C", "C4", "accrued = fiscal source components over all scopes", mx["C4"] <= TOL, f"max {mx['C4']:.1e}")

# ---- static test: fixed baseline B0, shares and rate path (arithmetic counterfactual, not a run)
sys.path.insert(0, S)
import CommonBase, FBaseInput
tb = CommonBase.validate(list(csv.DictReader(open(f"{M24E}/Data/Common_Base_Input_IO2020_M24e.csv", encoding="utf-8"))), True)
fb = FBaseInput.load(f"{M24E}/Data/F_Base_Input_EDU_UpperBound_M24c.csv") if False else None
os.environ["SPE_F_BASE_ALLOW_BOUND"] = "ON"
fb = FBaseInput.load(f"{M24E}/Data/F_Base_Input_EDU_UpperBound_M24c.csv")
st = []; smax = -1e9; simp = 0.0
for name, base, mode, br, credit, pol, law in [("SQ_HOLD", "F24BQ", "HOLD", (), False, "SQ", True), ("F_HOLD", "F24BF", "HOLD", (), False, "F", True), ("N3_HOLD", "F24BN", "HOLD", (), False, "N3", True),
        ("SQ_TRUE", "F24BQ", "TRUE", (), False, "SQ", True), ("F_TRUE", "F24BF", "TRUE", (), False, "F", True), ("N3_TRUE", "F24BN", "TRUE", (), False, "N3", True),
        ("F_BROAD_NET", "F24BF", "HOLD", ("EDU", "RENT"), True, "F", True), ("F_M05_HOLD", "F24MB", "HOLD", (), False, "F", True),
        ("M24C_EDU_0", "F24G0", "EDU", (), False, "F", False), ("M24C_EDU_M05", "F24I0", "EDU", (), False, "F", False)]:
    for k in ("SPE_CF_COMMON_TAX", "SPE_CF_COMMON_PRICE"): os.environ.pop(k, None)
    os.environ["SPE_M23_FOOD_VAT"] = "LAW" if law else ""
    cb = None if mode == "EDU" else CommonBase.CommonBase(tb, mode, pol, .25, br, credit)
    pt = rd(base, "Policy_Tax").set_index("year")
    for y in F[base].index:
        B0 = F[base].B[y]; row = A[base].loc[y].copy(); row["year"] = y
        ser = pd.Series(dict(year=y, policy=pol, rate_std=pt.rate_standard[y], base_mode="M24C_EDU" if mode == "EDU" else "COMMON_" + mode, cf_tax="ON", broaden=br, credit=credit))
        t = dc.tau(ser, law, table, EDU); ind = B0 * (t["separated"] + t["moved"] + t["broad_out"] + t["broad_credit"]); bound = B0 * t["moved"] if mode != "EDU" else B0 * t["moved"]
        eng = (fb.terms(pol, y, B0, .25, None) if mode == "EDU" else cb.terms(y, B0, pt.rate_standard[y]))
        if mode == "TRUE": bound = B0 * sum(v["share"] * dc.inc(.10) for v in table.values())
        simp = max(simp, abs(ind - eng["adjust"])); smax = max(smax, ind - bound)
        st.append(dict(test=name, baseline=base, year=y, fixed_B0=B0, separated=B0 * t["separated"], moved=B0 * t["moved"], broad_output=B0 * t["broad_out"], broad_credit=B0 * t["broad_credit"], static_adjustment=ind, static_bound=bound, engine_function=eng["adjust"]))
os.environ.pop("SPE_M23_FOOD_VAT", None)
ST = pd.DataFrame(st); ST.to_csv("Data/Static_Test_Annual_M24f.csv", index=False, float_format="%.12g")
chk("S", "S2", "static adjustment on fixed B0 <= bound, every test and year (HOLD/EDU: moved SQ tax; TRUE: the SQ tax on the separated amount)", smax <= 1e-12, f"max excess {smax:.1e}")
chk("S", "S3", "independent static adjustment = engine functions on the same fixed B0", simp <= 1e-10, f"max {simp:.1e}")
g = ST.groupby("test")[["static_adjustment", "static_bound"]].sum(); g.to_csv("Data/Static_Test_Cumulative_M24f.csv", float_format="%.6f")
chk("A", "A1", "cumulative 2027-55 static adjustment <= cumulative bound", (g.static_adjustment <= g.static_bound + 1e-10).all(), f"{len(g)} tests")

# ---- common decomposition
comps = [("separation_HOLD", "SQ", "F24BQ", "F24HQ"), ("separation_HOLD", "F", "F24BF", "F24HF"), ("separation_HOLD", "N3", "F24BN", "F24HN"),
    ("separation_TRUE", "SQ", "F24BQ", "F24TQ"), ("separation_TRUE", "F", "F24BF", "F24TF"), ("separation_TRUE", "N3", "F24BN", "F24TN"),
    ("broadening_HOLD", "F", "F24HF", "F24HC"), ("gap_before", "F-SQ", "F24BQ", "F24BF"), ("gap_before", "N3-SQ", "F24BQ", "F24BN"),
    ("gap_HOLD", "F-SQ", "F24HQ", "F24HF"), ("gap_HOLD", "N3-SQ", "F24HQ", "F24HN"), ("gap_TRUE", "F-SQ", "F24TQ", "F24TF"), ("gap_TRUE", "N3-SQ", "F24TQ", "F24TN"),
    ("gap_HOLD_broad", "F-SQ", "F24HQ", "F24HC"), ("rebate", "F", "F24HC", "F24RB"), ("separation_HOLD_M05", "F", "F24MB", "F24MH"),
    ("M24c_EDU_0", "F", "F24G0", "F24E0"), ("M24c_EDU_M05", "F", "F24I0", "F24EM")]
ann, cum, cmax, rmax = [], [], 0.0, 0.0
for kind, pol, b, c in comps:
    d = dc.decompose(F[b], F[c]); rmax = max(rmax, float(d.residual_unexplained.abs().max()), abs(float(d.residual_unexplained.sum())))
    cmax = max(cmax, abs(float(d.drop(columns="difference").sum().sum() - d.difference.sum())))
    x = d.reset_index(); x.insert(0, "case", c); x.insert(0, "baseline", b); x.insert(0, "policy", pol); x.insert(0, "comparison", kind); ann.append(x)
    s = d.sum(); cum.append(dict(comparison=kind, policy=pol, baseline=b, case=c, **s.to_dict()))
pd.concat(ann).to_csv("Data/Decomposition_Annual_M24f.csv", index=False, float_format="%.12g")
pd.DataFrame(cum).to_csv("Data/Decomposition_Cumulative_M24f.csv", index=False, float_format="%.6f")
chk("A", "A2", f"decomposition closes: yearly and cumulative residual <= 1e-8 ({len(comps)} comparisons)", rmax <= TOL and cmax <= TOL, f"residual {rmax:.1e}, cumulative {cmax:.1e}")

# ---- old criteria, re-evaluated unchanged
def ct(c): t = rd(c, "Tax_Sources"); t = t[(t.source == "consumption_tax") & (t.year >= 2027)]; return t.groupby("year").accrued.sum()
old = []
for c, b, i in (("F24E0", "F24G0", "O1"), ("F24EM", "F24I0", "O2")):
    f = rd(c, "F_Base_Annual").set_index("year"); diffx = ct(c) - ct(b); over = diffx > f.sq_tax_moved_to_held + 1e-9
    chk("O", i, f"old M24c {'Y3b' if i=='O1' else 'Y4b'}: yearly difference <= moved SQ tax (unchanged criterion)", not over.any(), f"{int(over.sum())} years {[int(y) for y in diffx.index[over]]}, max {float((diffx-f.sq_tax_moved_to_held).max()):.4f}", "kept as FAIL; not closed")
    for y in diffx.index:
        if over[y]: old.append(dict(check=i, year=y, difference=diffx[y], moved_sq_tax=f.sq_tax_moved_to_held[y], excess=diffx[y] - f.sq_tax_moved_to_held[y]))
C = {c: rd(c, "Common_Base_Annual").groupby("year").first() for c in ("F24HQ", "F24HF", "F24HN", "F24TQ", "F24TF", "F24TN")}
mg, yrs = 0.0, []
for hp, tp_ in (("F24HF", "F24TF"), ("F24HN", "F24TN")):
    q = lambda c: C[c].adjust_total / C[c].gross
    g_ = ((q(hp) - q("F24HQ")) - (q(tp_) - q("F24TQ"))).abs(); mg = max(mg, float(g_.max())); yrs += [f"{tp_[3:]}:{y}" for y in g_.index[g_ > 1e-12]]
chk("O", "O3", "old M24e X8: static policy gap per unit of gross identical in HOLD and TRUE (1e-12)", mg < 1e-12, f"max {mg:.1e}; years {yrs}", "kept as FAIL; not closed")
pd.DataFrame(old).to_csv("Data/Old_Check_Exceedance_M24f.csv", index=False, float_format="%.12g")

# ---- N3 replay
tr, bad = [], 0
for c, v in cases.items():
    if v["policy"] == "N3" and c != "F24RN": tr += n3_trace.replay(P(c), c)
T = pd.DataFrame(tr); T.to_csv("Data/N3_Review_Trace_M24f.csv", index=False, float_format="%.12g")
chk("E", "E1", "independent replay of the N3 review = engine decision and rate, all N3 audit cases and years", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)} rows")

# ---- standing identities on the new runs
z = [0] * 5; bad = []; mit = 0; mre = 0
for c in cases:
    cl = rd(c, "Claim_Roll"); z[0] = max(z[0], float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max()))
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]; z[1] = max(z[1], float((ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max()))
    gm = rd(c, "Government_Market"); z[2] = max(z[2], float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())); z[3] = max(z[3], float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    z[4] = max(z[4], float(rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max()))
    it = rd(c, "Iterations"); it = it[pd.to_numeric(it.year, errors="coerce").notna()]; la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max()); ni = int(it.groupby("year").iteration.max().max() + 1); ys = sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()); mit = max(mit, ni); mre = max(mre, er)
    if er > TOL or ni >= 1800 or ys != list(range(2026, 2056)): bad.append(c)
for i, d_, v, t in zip("abcd", ("claim roll, no forced extinguishment", "cash conservation", "issue identity", "BOJ underwriting / reserves / BOP financing = 0"), z, (TOL, 1e-6, TOL, 0)): chk("I", "I1" + i, f"{d_}, {len(cases)} runs", v <= t, f"{v:.1e}")
chk("I", "I1e", "ROW deposit roll", z[4] < TOL, f"{z[4]:.1e}"); chk("I", "I1f", "convergence 1e-8, iterations < 1800, 2026-2055", not bad, f"max residual {mre:.1e}, max iterations {mit}; bad {bad}")
# ---- post-hoc diagnoses of R3 and C3 (added after seeing the results; they do NOT replace those checks)
for a, b in (("F24TOQ", "F24BQ"), ("F24POQ", "F24HQ")):
    x, y = rd(a, "Policy_Tax"), rd(b, "Policy_Tax"); cols = [c for c in x if not x[c].equals(y[c])]
    chk("P", "R3s_" + a, "[post-hoc] the only differing column of Policy_Tax is the reporting split identified_vat", cols == ["identified_vat"], str(cols))
um, am, um2 = 0.0, 0.0, []
for c, v in cases.items():
    if v["profile"] == "0_LAW_REGRESSION": continue
    a = A[c]; t = rd(c, "Transactions"); gv = t[(t.payee == "GOV") & (t["item"] == "consumption_tax")].groupby("year").amount_nominal_trn.sum()
    cl = rd(c, "Claim_Roll"); cl = cl[(cl.holder == "GOV") & (cl["item"] == "consumption_tax")]
    new = cl.groupby("year").accrued.sum().reindex(a.index, fill_value=0.0); rep = cl.groupby("year").repaid.sum().reindex(a.index, fill_value=0.0); stock = cl.groupby("year").close.sum().reindex(a.index, fill_value=0.0)
    am = max(am, float((gv.reindex(a.index) - a.accrued).abs().max())); um = max(um, float((new - a.unpaid).abs().max()), float((stock - (a.unpaid - rep).cumsum()).abs().max()))
    um2.append(dict(case=c, accrued_sum=a.accrued.sum(), cash_sum=a.cash.sum(), unpaid_new_sum=a.unpaid.sum(), arrears_repaid_sum=rep.sum(), arrears_stock_2055=stock.iloc[-1], first_unpaid_year=next((int(y) for y in a.index if a.unpaid[y] > 1e-8), "")))
chk("P", "C3s", "[post-hoc] Transactions records the ACCRUED consumption tax (not cash)", am <= TOL, f"max {am:.1e}")
chk("P", "C3c", "[post-hoc] cash shortfall is carried as NFC->GOV claims: new = unpaid, stock = cumulative unpaid - repaid", um <= TOL, f"max {um:.1e}")
pd.DataFrame(um2).to_csv("Data/Consumption_Tax_Arrears_M24f.csv", index=False, float_format="%.8g")
w = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["group", "id", "check", "status", "value", "note"]); w.writerows(out)
for r in out: print(r[3], r[1], r[4])
