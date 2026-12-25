"""M24p checks.  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md).  Raw run CSVs, tolerance 1e-8."""
import csv, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n3_trace
R = sys.argv[1]; TOL = 1e-8
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
P = lambda c: f"{R}/X_{c}"
rd = lambda c, f: pd.read_csv(f"{P(c)}/{f}.csv", low_memory=False)
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
files = lambda c: {f for f in os.listdir(P(c)) if f.endswith(".csv")}
for v in CASES:
    if v["profile"] == "REGRESSION":
        a, b = v["case"], v["reference"]; A, B = files(a), files(b)
        d = [f for f in sorted(A & B) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()]
        chk("G1", f"default OFF: {a} = {b}, all CSVs byte identical", not d and A == B and len(A) >= 85, f"{len(A & B) - len(d)}/{len(A)} identical", str(d) if d else "")
runs = [v for v in CASES if v["profile"] != "REGRESSION"]
w = {}
def up(k, x): w[k] = max(w.get(k, 0.0), float(x))
bad, mit, n3 = [], 0, []
RATIO = {"CURRENT": .06569993, "ARREARS": .06569993, "REF_FY21": .10391385}
for v in runs:
    c, var = v["case"], v["variant"]
    m = rd(c, "Government_Market"); k = rd(c, "Kernel_ON_Annual"); k = k[k.year >= 2027].set_index("year")
    m = m[m.year >= 2027].set_index("year")
    z = lambda col: m[col].fillna(0.0) if col in m else pd.Series(0.0, index=m.index)
    up("buyers", (m.fin_actual + m.hh_actual + m.nfc_actual + m.ins_actual + m.unabsorbed - m.offer).abs().max())
    up("need", (m.offer + m.above_frame - m.net_need).abs().max())
    up("boj", max(m.boj_underwriting.abs().max(), m.reserves_added.abs().max(), rd(c, "Cash_Annual").bop_ca_financed.abs().max()))
    up("over_frame", (m.offer - m.frame).max()); up("neg", max(-m.above_frame.min(), -m.unabsorbed.min(), 0.0))
    if var in RATIO: up("frame", (m.frame - RATIO[var] * k.gdp_nominal).abs().max() / k.gdp_nominal.min())
    elif var == "OFF_FIXED": up("frame", (m.frame - 29.584).abs().max())
    else: up("frame", 0.0 if (m.frame == float("inf")).all() else 1.0)
    g = rd(c, "Native_Government_Scopes"); g = g[g.year >= 2027]
    for scope, x in g.groupby("scope"):
        x = x.set_index("year")
        up("debt_roll", (x.debt_close - x.debt_open - x.net_issuance + x.net_redemption).abs().max())
        up("debt_cont", (x.debt_open - x.debt_close.shift(1)).abs().max())
    cen = g[g.scope == "CENTRAL"].set_index("year")
    up("ss_draw", g[g.scope == "SOCIAL_SECURITY"].asset_drawdown.abs().max())
    E = rd(c, "Government_Bond_Entries"); E = E[(E.year >= 2027) & (E.sector == "GOV") & (E.instrument == "BOND") & (E.side == "L")]
    up("journal", (E.groupby("year").delta.sum().reindex(cen.index).fillna(0.0) - cen.net_issuance).abs().max())
    n = rd(c, "Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year").loc[2027:]
    up("gov_cash", pool.cash_identity.abs().max()); up("neg_dep", max(0.0, -n.deposits_close.min()))
    if var.startswith("ARREARS"):
        want = (pool.payables_open - pool.account_open).clip(lower=0.0)
        up("arrears_need", (z("arrears_need") - want.reindex(m.index)).abs().max())
        up("arrears_fin", (z("arrears_financing") - z("arrears_need")).max())
    cl = rd(c, "Claim_Roll"); up("claims", (cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max() + cl.extinguished.abs().max())
    ca = rd(c, "Cash_Annual"); up("cash", (ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max())
    up("row", rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max())
    it = rd(c, "Iterations"); la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max())
    main = it[it.phase.isna()] if "phase" in it else it; ni = int(main.groupby("year").iteration.max().max()); up("conv", er); mit = max(mit, ni)
    if er > TOL or ni >= 1800 or sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()) != list(range(2026, 2056)): bad.append(c)
    if v["policy"] == "N3": n3 += n3_trace.replay(P(c), c, True)
D = pd.read_csv("Data/Government_Unpaid_Decomposition_M24p.csv")
for i, d, key, tol in (("G2a", "buyers + unabsorbed = offer", "buyers", TOL), ("G2b", "offer + above frame = need", "need", TOL), ("G2c", "offer <= frame", "over_frame", TOL),
    ("G2d", "no negative shortfall", "neg", TOL), ("G2e", "BOJ underwriting / reserves added / BOP financing = 0", "boj", 0.0), ("G3a", "debt close - open = issuance - redemption", "debt_roll", TOL),
    ("G3b", "debt open = previous close", "debt_cont", TOL), ("G3c", "bond journal (GOV liability) = central net issuance", "journal", TOL), ("G3d", "government cash identity (engine column)", "gov_cash", TOL),
    ("G3e", "no negative government / fund deposit", "neg_dep", TOL), ("G5a", "arrears need = max(0, opening GOV payables - opening deposit)", "arrears_need", TOL),
    ("G5b", "arrears finance <= arrears need", "arrears_fin", TOL), ("G6", "frame = documented formula of the variant", "frame", TOL), ("G7", "claim roll, no forced extinguishment", "claims", TOL),
    ("G8", "cash conservation", "cash", 1e-6), ("G9", "ROW deposit roll", "row", TOL), ("G10", "social fund asset drawdown = 0 (existing limit kept)", "ss_draw", 0.0)):
    chk(i, f"{d}, {len(runs)} runs", w[key] <= tol, f"{w[key]:.2e}")
chk("G4", "government unpaid decomposition closes (payables change)", D.residual.abs().max() < TOL and not D.residual.isna().any(), f"{D.residual.abs().max():.1e}")
chk("G11", "convergence 1e-8, main-loop iterations < 1800, 2026-2055", not bad, f"max residual {w['conv']:.1e}, max iterations {mit}; bad {bad}")
T = pd.DataFrame(n3); T.to_csv("Data/N3_Review_Trace_M24p.csv", index=False, float_format="%.10g")
chk("N1", "independent replay of the N3 review = engine decision and rate", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)}")
x = T.pivot(index="year", columns="case", values="decision"); diff = {c: int((x[c] != x.PBXN).sum()) for c in x}
out.append(["N2", "years where the N3 decision differs from PBXN", "RECORD", str(diff), ""])
wr = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); wr.writerow(["id", "check", "status", "value", "note"]); wr.writerows(out)
for r in out: print(r[2], r[0], r[3])
