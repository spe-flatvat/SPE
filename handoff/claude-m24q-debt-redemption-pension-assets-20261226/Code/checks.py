"""M24q checks.  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md).  Raw run CSVs, tolerance 1e-8."""
import csv, os, sys
import pandas as pd
R = sys.argv[1]; TOL = 1e-8; POOL = 260.0757 * 0.2691
CASES = {r["case"]: r for r in csv.DictReader(open("Config/Cases.csv", encoding="utf-8"))}
P = lambda c: f"{R}/X_{c}"
rd = lambda c, f: pd.read_csv(f"{P(c)}/{f}.csv", low_memory=False)
files = lambda c: {f for f in os.listdir(P(c)) if f.endswith(".csv")}
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
def differing(a, b): return [f for f in sorted(files(a) & files(b)) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()]
for a in ("HRGQ", "HRGF", "HRGN"):
    b = CASES[a]["reference"]; d = differing(a, b)
    chk("Q1", f"all M24q switches OFF: {a} = {b}, all CSVs byte identical", not d and files(a) == files(b) and len(files(a)) >= 85, f"{len(files(a)) - len(d)}/{len(files(a))}", str(d) if d else "")
for a, b in (("HDRF", "PBXF"), ("HINQ", "HPDQ"), ("HINN", "HPDN")):
    d = differing(a, b); extra = sorted(files(a) - files(b))
    chk("Q2", f"roll ledger changes no existing CSV: {a} vs {b}", not d and extra == ["Debt_Roll_Annual.csv", "Debt_Roll_Entries.csv"] and not (files(b) - files(a)), f"{len(files(a) & files(b)) - len(d)} identical, {len(extra)} new", str(d) if d else "")
res = cash = gross = ent = tie = 0.0
for c in ("HDRF", "HPDF", "HINQ", "HINF", "HINN"):
    d = rd(c, "Debt_Roll_Annual"); t = d[d.holder == "TOTAL"].set_index("year"); h = d[d.holder != "TOTAL"]
    res = max(res, h.identity_residual.abs().max()); cash = max(cash, t.cash_from_roll.abs().max())
    gross = max(gross, (t.gross_issue - t.maturity_redemption - t.extra_redemption - (t.gov_liability_close - t.gov_liability_open)).abs().max())
    e = rd(c, "Debt_Roll_Entries"); g = e.groupby(["year", "kind", "holder", "side"]).delta.sum().unstack().fillna(0.0); ent = max(ent, (g["A"] - g["L"]).abs().max())
    tie = max(tie, (t.fiscal_debt_close - t.gov_liability_close).abs().max())
chk("Q2a", "holder stock identity (close = open + new + secondary - extra redemption), 5 runs", res <= TOL, f"{res:.1e}")
chk("Q2b", "maturity redemption = refunding: cash from roll 0", cash <= TOL, f"{cash:.1e}")
chk("Q2c", "gross issue - redemption = change in government bond liability", gross <= TOL, f"{gross:.1e}")
chk("Q2d", "roll entries balance (assets = liabilities) per year, leg and holder", ent <= TOL, f"{ent:.1e}")
chk("Q2e", "fiscal debt (central+local) = ledger government bond liability", tie <= 1e-6, f"{tie:.1e}")
for c in ("HRBF", "HRPF", "HINF"):
    r = rd(c, "F_Rebate_Annual")
    used = r.rebate_paid + (r.repayment_paid if "repayment_paid" in r else 0.0)
    chk("Q3", f"{c}: rebate + repayment paid <= positive unallocated cash (no double use, no forced payment)", bool((used <= r.available_cash.clip(lower=0) + TOL).all()),
        f"paid {used.sum():.6g}; repayment entitled {r.repayment_leg.sum():.3f}; max cash {r.available_cash.max():.3f}")
d = differing("HRPF", "HRBF")
chk("Q3a", "repayment ON = OFF except the trace columns (actual repayment 0)", d in ([], ["F_Rebate_Annual.csv"]), str(d))
for c, base in (("HPDQ", "PBXQ"), ("HPDF", "PBXF"), ("HPDN", "PBXN"), ("HINQ", "PBXQ"), ("HINF", "HRPF"), ("HINN", "PBXN")):
    q = rd(c, "Pension_Draw_Annual").set_index("year"); cum = q.draw.cumsum()
    lim = q[["pen_arrears_open", "pool_open", "bank_liquidity_limit", "bank_capital_limit"]].min(axis=1)
    over = max((q.draw - lim).max(), cum.max() - POOL, -q.draw.min())
    bs = rd(c, "Balance_Sheets"); b0 = rd(base, "Balance_Sheets")
    col = lambda x, sec, ins, k: x[(x.sector == sec) & (x.instrument == ins) & (x.year >= 2027)].set_index("year")[k]
    ss_other = max((col(bs, "SS", "OTHER", "close_asset") - (col(b0, "SS", "OTHER", "close_asset") - cum)).abs().max(),
                   (col(bs, "SS", "OTHER", "flow") - col(b0, "SS", "OTHER", "flow") + q.draw).abs().max())
    fin_other = (col(bs, "FIN", "OTHER", "flow") - col(b0, "FIN", "OTHER", "flow") - q.draw).abs().max()
    s = rd(c, "Public_SS_Annual"); s = s[s.year >= 2027]
    fin = s[s.scheme != "UNID"].pivot(index="year", columns="scheme", values="financing_existing")
    scheme = max((fin["PEN"] - q.draw).abs().max(), fin[[x for x in fin if x != "PEN"]].abs().max().max())
    pen = s[s.scheme == "PEN"].set_index("year")
    # identified_reserve is already net of the year draw
    left = max((pen.identified_reserve + cum - 260.0757).abs().max(), (s[s.scheme == "UNID"].unassigned_assets - 121.3303).abs().max())
    sc = rd(base, "Native_Government_Scopes"); sc = sc[(sc.scope == "SOCIAL_SECURITY") & (sc.year == 2027)].iloc[0]
    y = sc.interest_received / sc.assets_open      # fiscal SS asset yield of the baseline
    want = y * (cum - q.draw)
    inc = lambda x: x[(x["item"] == "gg_interest_received") & (x.year >= 2027)].pivot(index="year", columns="payee", values="paid")
    d = inc(rd(base, "ledger")) - inc(rd(c, "ledger"))
    cut = max((d["SS_PEN"] - q.income_forgone).abs().max(), d[[x for x in d if x != "SS_PEN"]].abs().max().max(), (q.income_forgone - want).abs().max())
    chk("Q4d", f"{c}: income on sold assets leaves PEN only (= yield x opening cumulative draw)", cut <= TOL, f"{cut:.1e}; 2055 {q.income_forgone.iloc[-1]:.4f}")
    end = int(q.index[q.pool_close <= TOL].min()) if (q.pool_close <= TOL).any() else 0
    chk("Q4a", f"{c}: draw <= min(PEN arrears, pool, bank capacity), cumulative <= pool", over <= TOL, f"cumulative {cum.iloc[-1]:.4f}; pool exhausted {end}")
    chk("Q4b", f"{c}: SS OTHER falls and FIN OTHER rises by exactly the draw (vs {base})", max(ss_other, fin_other) <= 1e-8, f"{max(ss_other, fin_other):.1e}")
    chk("Q4c", f"{c}: cash reaches PEN only; reserve + draws = 260.0757; unidentified 121.3303 untouched", max(scheme, left) <= 1e-6, f"{scheme:.1e} / {left:.1e}")
RUNS = [c for c in CASES if CASES[c]["profile"] in ("SINGLE", "INTEGRATED", "CONTROL", "STRESS")]
w = {}
def up(k, x): w[k] = max(w.get(k, 0.0), float(x))
bad, mit = [], 0
for c in RUNS:
    m = rd(c, "Government_Market").set_index("year").loc[2027:]; k = rd(c, "Kernel_ON_Annual"); k = k[k.year >= 2027].set_index("year")
    up("buyers", (m.fin_actual + m.hh_actual + m.nfc_actual + m.ins_actual + m.unabsorbed - m.offer).abs().max())
    up("need", (m.offer + m.above_frame - m.net_need).abs().max())
    up("boj", max(m.boj_underwriting.abs().max(), m.reserves_added.abs().max(), rd(c, "Cash_Annual").bop_ca_financed.abs().max()))
    up("over", (m.offer - m.frame).max()); up("neg", max(-m.above_frame.min(), -m.unabsorbed.min(), 0.0))
    if c == "HBLF": up("frame", 0.0 if (m.frame == float("inf")).all() else 1.0)
    else: up("frame", (m.frame - .06569993 * k.gdp_nominal).abs().max() / k.gdp_nominal.min())
    cc = rd(c, "Credit_Choice"); g = cc[cc.id == "GOV"]; cp = rd(c, "Capacity_Choice")
    up("bank", max((g.approved - g.requested).max(), -cp.liquidity_after.min(), -cp.capital_after.min(), 0.0))
    up("bankpost", (g.set_index("year").approved.reindex(m.index) - m.fin_actual).abs().max())
    s = rd(c, "Native_Government_Scopes"); s = s[s.year >= 2027]
    for _, x in s.groupby("scope"):
        x = x.set_index("year")
        up("debt", (x.debt_close - x.debt_open - x.net_issuance + x.net_redemption).abs().max()); up("cont", (x.debt_open - x.debt_close.shift(1)).abs().max())
    cen = s[s.scope == "CENTRAL"].set_index("year")
    E = rd(c, "Government_Bond_Entries"); E = E[(E.year >= 2027) & (E.sector == "GOV") & (E.instrument == "BOND") & (E.side == "L")]
    up("journal", (E.groupby("year").delta.sum().reindex(cen.index).fillna(0.0) - cen.net_issuance).abs().max())
    n = rd(c, "Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year").loc[2027:]
    up("govcash", pool.cash_identity.abs().max()); up("negdep", max(0.0, -n.deposits_close.min()))
    cl = rd(c, "Claim_Roll"); up("claims", (cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max() + cl.extinguished.abs().max())
    ca = rd(c, "Cash_Annual"); up("cash", (ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max())
    up("row", rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max())
    it = rd(c, "Iterations"); la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max())
    main = it[it.phase.isna()] if "phase" in it else it; ni = int(main.groupby("year").iteration.max().max()); up("conv", er); mit = max(mit, ni)
    if er > TOL or ni >= 1800 or sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()) != list(range(2026, 2056)): bad.append(c)
for i, d, key, tol in (("G2a", "buyers + unabsorbed = offer", "buyers", TOL), ("G2b", "offer + above frame = need", "need", TOL), ("G2c", "offer <= frame", "over", TOL),
    ("G2d", "no negative shortfall", "neg", TOL), ("G2e", "BOJ underwriting / reserves added / BOP financing = 0", "boj", 0.0), ("G3a", "debt close - open = issuance - redemption", "debt", TOL),
    ("G3b", "debt open = previous close", "cont", TOL), ("G3c", "bond journal = central net issuance", "journal", TOL), ("G3d", "government cash identity", "govcash", TOL),
    ("G3e", "no negative government / fund deposit", "negdep", TOL), ("G6", "frame = 6.57% x nominal GDP (stress: none)", "frame", TOL), ("G7", "claim roll, no forced extinguishment", "claims", TOL),
    ("G8", "cash conservation", "cash", 1e-6), ("G9", "ROW deposit roll", "row", TOL), ("Q5a", "bank: approved <= requested, free liquidity and capital >= 0", "bank", TOL),
    ("Q5b", "bank purchase posted = capacity-screened approval", "bankpost", TOL)):
    chk(i, f"{d}, {len(RUNS)} runs", w[key] <= tol, f"{w[key]:.2e}")
chk("G11", f"convergence 1e-8, iterations < 1800, 2026-2055, {len(RUNS)} runs", not bad, f"max residual {w['conv']:.1e}, max iterations {mit}; bad {bad}")
u = list(csv.DictReader(open("Results/Unit_Tests.csv", encoding="utf-8")))
chk("Q6", "unit tests of the nonzero repayment path", all(r["status"] == "PASS" for r in u), f"{sum(r['status'] == 'PASS' for r in u)}/{len(u)}")
g = rd("HBLF", "Credit_Choice"); g = g[g.id == "GOV"]
out.append(["Q5c", "stress: years with partial bank approval of government bonds", "RECORD", f"{int((g.approved < g.requested - TOL).sum())}/{len(g)}", ""])
w_ = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w_.writerow(["id", "check", "status", "value", "note"]); w_.writerows(out)
for r in out: print(r[2], r[0], r[1][:70], r[3])
