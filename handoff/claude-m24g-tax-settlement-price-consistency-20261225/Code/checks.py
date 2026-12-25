"""M24g checks and tables.  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md, fixed before the runs)."""
import csv, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n3_trace
R = sys.argv[1]; TOL = 1e-8
cases = {r["case"]: r for r in csv.DictReader(open("Config/Cases.csv", encoding="utf-8"))}
P = lambda c: f"{R}/X_{c}"
rd = lambda c, f: pd.read_csv(f"{P(c)}/{f}.csv")
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, ok if isinstance(ok, str) else ("PASS" if ok else "FAIL"), v, n])
def files(c): return {f for f in os.listdir(P(c)) if f.endswith(".csv")}
def cmp(a, b, skip=()):
    A, B = files(a) - set(skip), files(b) - set(skip)
    return [f for f in sorted(A & B) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()], sorted(A ^ B), len(A & B)
ADD = ("Tax_Audit_Annual.csv", "Tax_Settlement_Annual.csv", "Price_Volume_Annual.csv")
for c, v in cases.items():
    if v["profile"] == "REGRESSION":
        d, x, n = cmp(c, v["reference"]); chk("G1_" + c, f"default OFF = {v['reference']}", not d and not x and n == 85, f"{n-len(d)}/{n} identical")
    elif v["profile"] == "SETTLE_ONLY":
        d, x, n = cmp(c, v["reference"], ADD); chk("G2_" + c, f"recovery-only (register) = {v['reference']} apart from the added records", not d and not x, f"{n-len(d)}/{n} identical {d} {x}")
for k in "QFN":
    d, x, n = cmp("G24B" + k, "G24P" + k, ("Tax_Settlement_Annual.csv",)); chk("G3_" + k, "both = price-only apart from the register", not d and not x, f"{n-len(d)}/{n} identical {d} {x}")
d, x, n = cmp("G24HC2", "G24HC"); chk("G4", "repeat run identical", not d and not x, f"{n-len(d)}/{n} identical")

# ---- tax claim register
mx = dict(T1=0.0, EXT=0.0, T2=0.0, T3=0.0, T4=0.0); t6 = []; t5 = True; regs, fisc = [], []
for c, v in cases.items():
    if v["settle"] != "1": continue
    g = rd(c, "Tax_Settlement_Annual"); g["case"] = c; regs.append(g); key = ["payer", "receiver", "item", "origin_year"]
    mx["T1"] = max(mx["T1"], float((g.opening + g.new_unpaid - g.prior_recovery - g.extinguished - g.closing).abs().max())); mx["EXT"] = max(mx["EXT"], float(g.extinguished.abs().max()))
    cl = rd(c, "Claim_Roll"); cl = cl[cl["type"] != "loan"] if "type" in cl else cl
    a = g.groupby(["year", "payer", "receiver", "item"])[["closing", "new_unpaid", "prior_recovery"]].sum()
    cl = cl[cl["item"].isin(g["item"].unique())]; b = cl.groupby(["year", "debtor", "holder", "item"])[["close", "accrued", "repaid"]].sum(); b.index.names = a.index.names
    j = a.join(b, how="left").fillna(0.0); j2 = b[b.index.get_level_values("holder" if "holder" in b.index.names else "receiver").map(lambda h: h == "GOV" or str(h).startswith("SS"))].join(a, how="left").fillna(0.0)
    for x in (j, j2): mx["T2"] = max(mx["T2"], float((x.closing - x.close).abs().max()), float((x.new_unpaid - x.accrued).abs().max()), float((x.prior_recovery - x.repaid).abs().max()))
    ts_ = rd(c, "Tax_Sources"); tax = g[g.kind == "TAX"].groupby(["year", "item"])[["accrued", "current_cash", "new_unpaid", "prior_recovery"]].sum()
    s = ts_[ts_.source.isin(tax.index.get_level_values("item").unique()) & (ts_.year >= 2027) & (ts_.payee == "GOV")].groupby(["year", "source"])[["accrued", "cash", "unpaid", "old_cash", "noncash"]].sum(); s.index.names = tax.index.names
    q_ = s.reindex(tax.index).fillna(0.0)
    mx["T3"] = max(mx["T3"], float((tax.accrued - (q_.accrued - q_.noncash)).abs().max()), float((tax.current_cash - q_.cash).abs().max()),
                   float((tax.new_unpaid - q_.unpaid).abs().max()), float((tax.prior_recovery - q_.old_cash).abs().max()))
    cum = g.sort_values("year").groupby(key)[["new_unpaid", "prior_recovery"]].cumsum()
    mx["T4"] = max(mx["T4"], float((cum.prior_recovery - cum.new_unpaid).max()), float((-g.closing).max()))
    t5 &= bool((g[g.prior_recovery > 1e-12].origin_year < g[g.prior_recovery > 1e-12].year).all())
    ca = rd(c, "Cash_Annual").set_index("year")
    old = g[(g.kind == "TAX") & (g.origin_year < g.year) & (g.closing > 1e-8)].groupby(["year", "payer"]).closing.sum()
    for (y, payer), x in old.items():
        dep = float(ca.loc[y, "dep_" + payer]) if "dep_" + payer in ca else float("nan")
        if dep > 1e-6: t6.append(dict(case=c, year=int(y), payer=payer, deposit=dep, old_tax_claims=x))
    # fiscal connection
    fk = rd(c, "Native_Government_Scopes"); fk = fk[fk.scope.isin(["CENTRAL", "LOCAL"])].groupby("year")[["balance", "net_issuance", "funding_uncovered", "unallocated_cash", "realized_old_cash_net"]].sum()
    gv = rd(c, "Claim_Roll"); gv = gv[gv.debtor == "GOV"].groupby("year")[["accrued", "repaid", "close"]].sum().add_prefix("gov_bills_")
    tt = g[g.kind == "TAX"].groupby("year")[["accrued", "current_cash", "new_unpaid", "prior_recovery", "total_cash", "closing"]].sum().add_prefix("tax_")
    f = tt.join(fk).join(gv); f.insert(0, "case", c); fisc.append(f.reset_index())
chk("T1", "opening + new - prior recovery - extinguished = closing, and extinguished = 0", mx["T1"] <= TOL and mx["EXT"] <= TOL, f"roll {mx['T1']:.1e}, extinguished {mx['EXT']:.1e}")
chk("T2", "register = Claim_Roll (closing, new, recovered)", mx["T2"] <= TOL, f"max {mx['T2']:.1e}")
chk("T3", "accrued - current cash = new unpaid; register = Tax_Sources", mx["T3"] <= TOL, f"max {mx['T3']:.1e}")
chk("T4", "no double recovery, no negative balance", mx["T4"] <= TOL, f"max {mx['T4']:.1e}")
chk("T5", "recovery applies to earlier years only", t5, str(t5))
chk("T6", "no payer with old tax claims ends a year with free deposits above 1e-6", not t6, f"{len(t6)} case-years", "listed in Data/Tax_Free_Cash_With_Old_Claims_M24g.csv")
pd.DataFrame(t6, columns=["case", "year", "payer", "deposit", "old_tax_claims"]).to_csv("Data/Tax_Free_Cash_With_Old_Claims_M24g.csv", index=False, float_format="%.10g")
G = pd.concat(regs); G[["case"] + [c for c in G.columns if c != "case"]].to_csv("Data/Tax_Claim_Register_M24g.csv", index=False, float_format="%.10g")
G.groupby(["case", "year", "kind", "item", "payer", "receiver"])[["opening", "accrued", "current_cash", "new_unpaid", "prior_recovery", "total_cash", "extinguished", "closing"]].sum().reset_index().to_csv("Data/Tax_Claims_By_Year_Payer_M24g.csv", index=False, float_format="%.10g")
cum = G.groupby(["case", "kind", "item"])[["accrued", "current_cash", "new_unpaid", "prior_recovery", "total_cash"]].sum()
cum["closing_2055"] = G[G.year == 2055].groupby(["case", "kind", "item"]).closing.sum(); cum.fillna(0).reset_index().to_csv("Data/Tax_Claims_Cumulative_M24g.csv", index=False, float_format="%.8g")
pd.concat(fisc).to_csv("Data/Fiscal_Cash_Link_M24g.csv", index=False, float_format="%.10g")

# ---- price rule
p1 = p2 = p3 = p4 = 0.0
for c, v in cases.items():
    if v["profile"] == "REGRESSION": continue
    q = rd(c, "Price_Volume_Annual"); a = rd(c, "Tax_Audit_Annual").set_index("year").loc[q.year]; k = rd(c, "Kernel_ON_Annual").set_index("year").loc[q.year]
    exp = q.money_target * (q.price_factor if v["rule"] == "" else 1.0)
    p2 = max(p2, float((q.desired_nominal - exp).abs().max()), float((q.financed_nominal - q.desired_nominal).max()), float((q.financed_nominal.values - k.HH_fund.values).max()))
    t = rd(c, "Transactions"); hh = t[(t.payer == "HH") & t["item"].isin(["consumption_incl_vat", "consumption_incl_vat_import_content"])].groupby("year").amount_nominal_trn.sum()
    p4 = max(p4, float(((q.market_nominal.values - hh.loc[q.year].values) / q.market_nominal.values).__abs__().max()), float((q.cpi_index - q.deflator * q.price_factor).abs().max()))
    s = a.rate_std / (1 + a.rate_std); f = a.rate_food / (1 + a.rate_food)
    p3 = max(p3, float((a.gross * (.75 * s + .25 * f) + a.held + a.base_adjust + a.medical_net.clip(lower=0) - a.accrued).abs().max()))
# static: the engine's consumption() on one fixed state, three price factors
sys.path.insert(0, "/home/claude/m22w/run-x/stages/bank_cb")
import copy, HouseholdPrice as hp
from NativeHousehold import consumption
rows = []
for rule_ in ("", "NOMINAL_BUDGET"):
    os.environ["SPE_HH_PRICE_RULE"] = rule_
    for pf in (0.96, 1.0, 1.04):
        target, financed, avail, _ = consumption(copy.deepcopy({}), 300.0, 0.0, 800.0, 20.0, 0.9, 30.0)
        fac = hp.budget_factor(pf); des = target * fac; lim = min(avail, financed * fac)
        rows.append(dict(rule=rule_ or "REAL_QUANTITY", price_factor=pf, money_target=target, desired_nominal=des, limit_nominal=lim, available_cash=avail, quantity=des / pf))
os.environ.pop("SPE_HH_PRICE_RULE")
S = pd.DataFrame(rows); S.to_csv("Data/Price_Static_Test_M24g.csv", index=False, float_format="%.12g")
cur, nb = S[S.rule == "REAL_QUANTITY"], S[S.rule == "NOMINAL_BUDGET"]
p1 = max(float(cur.quantity.max() - cur.quantity.min()), float(nb.desired_nominal.max() - nb.desired_nominal.min()))
chk("P1", "static, fixed money target: current rule holds quantity, candidate holds nominal; limit <= available cash", p1 <= 1e-9 and bool((S.limit_nominal <= S.available_cash + 1e-9).all()), f"max {p1:.1e}")
chk("P2", "dynamic: desired = target x price factor (current) / target (candidate); financed <= desired and fund", p2 <= 1e-9, f"max {p2:.1e}")
chk("P3", "consumption tax = one formula on tax-inclusive purchases", p3 <= TOL, f"max {p3:.1e}")
chk("P4", "recorded market purchases = ledger; CPI = deflator x factor", p4 <= 1e-8, f"max {p4:.1e}")
pv = []
for c, v in cases.items():
    if v["profile"] == "REGRESSION": continue
    q = rd(c, "Price_Volume_Annual"); q.insert(0, "case", c); pv.append(q)
pd.concat(pv).to_csv("Data/Price_Volume_Annual_M24g.csv", index=False, float_format="%.10g")

# ---- N3 replay under the new switches
tr = []
for c, v in cases.items():
    if v["policy"] == "N3" and v["profile"] != "REGRESSION": tr += n3_trace.replay(P(c), c)
T = pd.DataFrame(tr); T.to_csv("Data/N3_Review_Trace_M24g.csv", index=False, float_format="%.10g")
chk("N1", "independent replay of N3 review = engine decision and rate", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)}")

# ---- standing identities
z = [0] * 5; bad = []; mit = 0; mre = 0
for c in cases:
    cl = rd(c, "Claim_Roll"); z[0] = max(z[0], float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max()))
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]; z[1] = max(z[1], float((ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max()))
    gm = rd(c, "Government_Market"); z[2] = max(z[2], float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())); z[3] = max(z[3], float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    z[4] = max(z[4], float(rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max()))
    it = rd(c, "Iterations"); it = it[pd.to_numeric(it.year, errors="coerce").notna()]; la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max()); ni = int(it.groupby("year").iteration.max().max() + 1); ys = sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()); mit = max(mit, ni); mre = max(mre, er)
    if er > TOL or ni >= 1800 or ys != list(range(2026, 2056)): bad.append(c)
for i, d_, v_, t_ in zip("abcd", ("claim roll, no forced extinguishment", "cash conservation", "issue identity", "BOJ underwriting / reserves / BOP financing = 0"), z, (TOL, 1e-6, TOL, 0)): chk("I1" + i, f"{d_}, {len(cases)} runs", v_ <= t_, f"{v_:.1e}")
chk("I1e", "ROW deposit roll", z[4] < TOL, f"{z[4]:.1e}"); chk("I1f", "convergence 1e-8, iterations < 1800, 2026-2055", not bad, f"max residual {mre:.1e}, max iterations {mit}; bad {bad}")
w = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["id", "check", "status", "value", "note"]); w.writerows(out)
for r in out: print(r[2], r[0], r[3])
