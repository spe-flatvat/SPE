"""M24o standing checks (M24o checks reused).  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md, recorded before the batch)."""
import csv, os, sys
import pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import n3_trace
from common import PURCHASES, Y, read, rd as _rd, cases, switches, is_run, NC
R = sys.argv[1]; TOL = 1e-8
new, old, ALL = cases()
P = lambda c: f"{R}/X_{c}"
rd = lambda c, f: _rd(R, c, f)
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
def files(c): return {f for f in os.listdir(P(c)) if f.endswith(".csv")}
for c, v in new.items():
    if v["profile"] in ("REGRESSION", "PRESERVE"):
        a, b = c, v["reference"]; A, B = files(a), files(b)
        d = [f for f in sorted(A & B) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()]; x = sorted(A ^ B)
        gid = ("G1_" if v["profile"] == "REGRESSION" else "P1_") + c
        chk(gid, f"{c} = {b} (all CSVs byte identical)", not d and not x and (v["profile"] != "REGRESSION" or len(A & B) == len(A) >= 85), f"{len(A & B) - len(d)}/{len(A & B)} identical", f"differs {d} only-in-one {x}" if d or x else "")
runs = [c for c, v in ALL.items() if is_run(v)]
def years(c):
    k = rd(c, "Kernel_ON_Annual"); return k[k.year >= 2027].set_index("year")

# ---- investment funds, capital, accounts
m = dict(l1=0.0, l1b=0.0, b1=0.0, b2=0.0, b2r=0.0, b3=0.0, k0=0.0, k0b=0.0, e1=0.0, e2=0.0, e2b=0.0, e3=0.0, x1=0.0, m9=0.0, v4=0.0, cap=0.0, k1=0.0, f1=0.0); ln = bn = fn = 0
unbacked = []
path = {int(r["year"]): float(r["real_volume"]) for r in read("Config/Export_Path_M24j_SQ.csv")}
for c in runs:
    v = ALL[c]; k = years(c); ex_, mt = switches(v)
    p = rd(c, "Corporate_Funding_Plan").set_index("year").reindex(Y); L = rd(c, "ledger"); L = L[L.year >= 2027]; n = rd(c, "noncash")
    sh = k.D_business_share; ro = k.F_fin_repl * sh; eo = k.F_fin_exp * sh
    floor = {"": 0.0, "DOMESTIC": 1.0, "ALL": 1.0}[mt] * p.maintenance_demand * ((1.0 - k.capital_import_share) if mt == "DOMESTIC" else 1.0)
    cap_ = pd.concat([p.investment_budget, floor], axis=1).max(axis=1)
    m["b1"] = max(m["b1"], float((ro + eo - cap_).max())); m["b3"] = max(m["b3"], float((eo - (p.investment_budget - ro).clip(lower=0.0)).max()))
    ex_cred = p.credit_executed; over = (k.F_borrow_plan - ex_cred).clip(lower=0.0)
    unbacked.append(dict(case=c, policy=v["policy"], legacy_room_excluded=int("LEGACY_ROOM" in ex_), planned_borrowing=float(k.F_borrow_plan.sum()), executed_credit=float(ex_cred.sum()), planned_above_executed=float(over.sum()), unapproved_room=float(p.legacy_room.sum())))
    if "LEGACY_ROOM" in ex_:
        ln += 1; m["l1"] = max(m["l1"], float(p.legacy_room.abs().max())); m["l1b"] = max(m["l1b"], float(over.max()))
    if ex_ or mt:
        bn += 1
        mine = L[(L.payer == "NFC") & ~L["item"].str.startswith(PURCHASES)].groupby("year")[["accrued", "paid"]].sum().reindex(Y).fillna(0.0); ret = mine.accrued - mine.paid
        non = n[n.payee == "NFC"].groupby("year").amount.sum().reindex(Y).fillna(0.0) - n[n.payer == "NFC"].groupby("year").amount.sum().reindex(Y).fillna(0.0)
        m["b2r"] = max(m["b2r"], float((k.INV_retained_unpaid - ret).abs().max()), float((k.INV_noncash_receipts - non).abs().max()))
        want = k.F_IF + k.INV_cash_gap_ledger - (ret if "RETAINED" in ex_ else 0.0) - (non if "NONCASH" in ex_ else 0.0)
        m["b2"] = max(m["b2"], float((p.operating_cash - want).abs().max()))
    m["k0"] = max(m["k0"], float((k.capital_open - k.capital_close.shift(1)).abs().max()))
    m["k0b"] = max(m["k0b"], float((k.capital_close - (k.capital_open + k.capital_formation_gross_real - k.b10_depreciation - k.b10_damage + k.b10_repair)).abs().max()))
    # ROW cash, export claims, export path
    X = rd(c, "ROW_Capacity_Transactions"); cr = rd(c, "ROW_Capacity").set_index("year").reindex(Y); cl = rd(c, "Claim_Roll"); ce = cl[(cl.debtor == "ROW") & (cl["item"] == "exports")]; ce = ce.assign(origin=ce.origin.astype(int))
    m["e1"] = max(m["e1"], float(cr.cash_reconciliation_residual.abs().max())); m["e3"] = max(m["e3"], float((cr.clearing_payment - cr.eligible_opening - cr.eligible_cash).max()))
    byo = ce.groupby("origin")[["accrued", "repaid", "acquired", "transferred"]].sum(); last = ce[ce.year == 2055].groupby("origin").close.sum(); bond_o = byo.transferred - byo.acquired
    m["e2"] = max(m["e2"], float((byo.accrued - byo.repaid - bond_o - last.reindex(byo.index).fillna(0.0)).abs().max())); m["e2b"] = max(m["e2b"], float((byo.repaid + bond_o - byo.accrued).max()), float(-ce.close.min()))
    exl = L[(L.payer == "ROW") & (L.payee == "NFC") & (L["item"] == "exports")].groupby("year").accrued.sum().reindex(Y).fillna(0.0)
    order = k.EX_order_nominal if "EX_order_nominal" in k else exl
    m["x1"] = max(m["x1"], float((order / k.defl - pd.Series(path).loc[Y]).abs().max()))
    if v["base_run"].startswith("MLF") or (c.startswith("MLF")):
        f = rd(c, "ROW_Funding").set_index("year"); fn += 1
        m["f1"] = max(m["f1"], float((f.hh_cash_debit - f.nfc_cash_credit).abs().max()), float((f.issue - f.in_kind - f.hh_cash_debit).abs().max()))
    z = lambda col: k[col].fillna(0.0) if col in k else pd.Series(0.0, index=Y)
    q = L[(L.payee == "ROW") & L["item"].str.contains("import_content")].groupby("year").accrued.sum().reindex(Y).fillna(0.0); m["m9"] = max(m["m9"], float((q - k.M).abs().max()))
    comp = k.owner_service + k.HH_market_consumption + k.C_npish + k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish + k.G_cash + k.G_noncash_cfc + k.X - k.M - z("cash_delivery_unpaid_domestic_orders")
    m["v4"] = max(m["v4"], float((k.gdp_nominal - comp).abs().max())); m["cap"] = max(m["cap"], float((k.real_gdp - k.capacity).max()))
    ip = rd(c, "Investment_Price_Annual").set_index("year").reindex(Y)
    m["k1"] = max(m["k1"], float((ip.nominal_formation - (k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish - z("cash_delivery_unpaid_capital_orders"))).abs().max()))
pd.DataFrame(unbacked).to_csv("Results/Unbacked_Borrowing.csv", index=False, float_format="%.8g")
chk("L1", "unapproved borrowing room excluded: room = 0 and planned borrowing <= executed credit", ln > 0 and m["l1"] <= TOL and m["l1b"] <= TOL, f"{ln} runs, room {m['l1']:.1e}, above executed {m['l1b']:.1e}")
chk("B1", "firm orders <= max(investment budget, replacement floor), all runs", m["b1"] <= TOL, f"max excess {m['b1']:.1e}")
chk("B3", "expansion orders <= budget left after replacement, all runs", m["b3"] <= TOL, f"max excess {m['b3']:.1e}")
chk("B2", "operating cash = internal funds + cash gap - excluded unpaid bills - excluded non-cash receipts", bn > 0 and m["b2"] <= TOL, f"{bn} runs, {m['b2']:.1e}")
chk("B2r", "retained unpaid and non-cash amounts = recomputed from ledger and non-cash files", bn > 0 and m["b2r"] <= TOL, f"{m['b2r']:.1e}")
chk("K0", "capital continuity: open(t) = close(t-1)", m["k0"] <= TOL, f"{m['k0']:.1e}")
chk("K0b", "close = open + gross formation - depreciation (- damage + repair)", m["k0b"] <= TOL, f"{m['k0b']:.1e}")
chk("E1", "ROW deposit roll (cash reconciliation)", m["e1"] <= TOL, f"{m['e1']:.1e}")
chk("E2", "export claims by vintage: new unpaid = recovered + outstanding (all holders)", m["e2"] <= TOL, f"{m['e2']:.1e}")
chk("E2b", "no vintage recovered beyond its unpaid amount; no negative claim", m["e2b"] <= TOL, f"{m['e2b']:.1e}")
chk("E3", "ROW payments <= unrestricted opening + eligible receipts", m["e3"] <= TOL, f"max excess {m['e3']:.1e}")
chk("X1", "common export path: demand order / deflator = path", m["x1"] <= 1e-9, f"{m['x1']:.1e}")
out.append(["F1", "ROW bond: household payment = firm receipt = cash issue", "PASS" if m["f1"] <= TOL else "FAIL", f"{fn} runs, {m['f1']:.1e}"] + [""]) if fn else out.append(["F1", "ROW bond: household payment = firm receipt = cash issue", "N/A", "no run uses the ROW-bond route", ""])
chk("M9", "GDP imports = sum of all import-content payments in the ledger", m["m9"] <= TOL, f"{m['m9']:.1e}")
chk("V4", "GDP components close", m["v4"] <= TOL, f"{m['v4']:.1e}")
chk("C2", "real GDP <= production capacity", m["cap"] <= TOL, f"max excess {m['cap']:.1e}")
chk("K1", "capital formation identity (unpaid investment orders make no capital)", m["k1"] <= TOL, f"{m['k1']:.1e}")

# ---- tax claims and recovery
r8 = dict(roll=0.0, ext=0.0, claim=0.0, dbl=0.0); r8b = True; r10 = []
for c in runs:
    g = rd(c, "Tax_Settlement_Annual")
    r8["roll"] = max(r8["roll"], float((g.opening + g.new_unpaid - g.prior_recovery - g.extinguished - g.closing).abs().max())); r8["ext"] = max(r8["ext"], float(g.extinguished.abs().max()))
    cl = rd(c, "Claim_Roll"); b = cl[cl["item"].isin(g["item"].unique())].groupby(["year", "debtor", "holder", "item"])[["close", "repaid"]].sum(); b.index.names = ["year", "payer", "receiver", "item"]
    a = g.groupby(["year", "payer", "receiver", "item"])[["closing", "prior_recovery"]].sum(); j = a.join(b, how="outer").fillna(0.0)
    j = j[j.index.get_level_values("receiver").map(lambda h: h == "GOV" or str(h).startswith("SS"))]
    r8["claim"] = max(r8["claim"], float((j.closing - j.close).abs().max()), float((j.prior_recovery - j.repaid).abs().max()))
    cum = g.sort_values("year").groupby(["payer", "receiver", "item", "origin_year"])[["new_unpaid", "prior_recovery"]].cumsum(); r8["dbl"] = max(r8["dbl"], float((cum.prior_recovery - cum.new_unpaid).max()))
    r8b &= bool((g[g.prior_recovery > 1e-12].origin_year < g[g.prior_recovery > 1e-12].year).all())
    up = rd(c, "unpaid_lines"); rp = rd(c, "repayments"); ca = rd(c, "Cash_Annual").set_index("year")
    open_ = {}
    ug = {y: d for y, d in up.groupby("year")}; rg = {y: d for y, d in rp.groupby("year")}
    for y in range(2026, 2056):
        for r in ug.get(y, up.iloc[:0]).itertuples(index=False): kk = (r.payer, r.payee, r.item, y); open_[kk] = open_.get(kk, 0.0) + r.unpaid
        for r in rg.get(y, rp.iloc[:0]).itertuples(index=False):
            kk = (r.payer, r.payee, r.item, r.origin_year)
            if kk in open_: open_[kk] -= r.paid
        if y >= 2027:
            for payer in {kk[0] for kk, v_ in open_.items() if v_ > 1e-6 and kk[3] < y}:
                col = "dep_" + payer
                if payer in ("ROW", "CLR", "UNID", "HH") or col not in ca: continue
                if ca.loc[y, col] > 1e-6: r10.append(dict(case=c, year=y, payer=payer, deposit=ca.loc[y, col]))
chk("R8", "tax register closes, nothing extinguished, = Claim_Roll, no double recovery, earlier years only", max(r8.values()) <= TOL and r8b, ", ".join(f"{k} {v:.1e}" for k, v in r8.items()))
chk("R10", "no payer with old claims keeps free deposits above 1e-6 at year end", not r10, f"{len(r10)} case-years", str(r10[:5]) if r10 else "")
other = []
for x in r10:
    c, y, payer = x["case"], x["year"], x["payer"]
    if payer == "FIN":
        up = rd(c, "unpaid_lines"); rp = rd(c, "repayments")
        o_ = up[(up.payer == "FIN") & (up.year < y)].groupby("item").unpaid.sum().sub(rp[(rp.payer == "FIN") & (rp.year <= y) & (rp.origin_year < y)].groupby("item").paid.sum(), fill_value=0.0)
        if set(o_[o_ > 1e-6].index) == {"profit_linked_dividend"}: x["class"] = "FIN_DIVIDEND_LIMIT"
        else: x["class"] = "OTHER"
    elif payer == "NFC" and (ALL[c]["base_run"].startswith("MLF") or c.startswith("MLF")) and x["deposit"] <= float(rd(c, "ROW_Funding").set_index("year").nfc_cash_credit.get(y, 0.0)) + 1e-6: x["class"] = "NFC_BOND_CASH_AFTER_RECOVERY_PASS"
    else: x["class"] = "OTHER"
    if x["class"] == "OTHER": other.append(x)
pd.DataFrame(r10, columns=["case", "year", "payer", "deposit", "class"]).to_csv("Results/R10_Violations.csv", index=False)
cnt = pd.DataFrame(r10, columns=["case", "year", "payer", "deposit", "class"])["class"].value_counts().to_dict()
chk("R10b", "(after the fact) every R10 violation is the FIN dividend limit or ROW-bond cash received after the recovery pass", not other, f"{cnt}", str(other[:3]) if other else "")
tr = []
for c, v in ALL.items():
    if v["policy"] == "N3" and is_run(v): tr += n3_trace.replay(P(c), c, True)
T = pd.DataFrame(tr); T.to_csv("Data/N3_Review_Trace_M24o.csv", index=False, float_format="%.10g")
chk("N1", "independent replay of the N3 review = engine decision and rate", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)}")

# ---- standing identities (new runs)
z = [0] * 5; bad = []; mit = 0; mre = 0; solver = []
for c in new:
    if c in NC:
        it = rd(c, "Iterations"); la = it.groupby("year").tail(1); bad.append(c)
        solver.append(dict(case=c, max_main_loop_iteration=int(it.iteration.max()), year_of_max=int(it.year.max()), years_over_400=None, auxiliary_solve_rows=None, max_final_residual=float(la[la.year == it.year.max()][[x for x in it if x.endswith("_residual")]].abs().max().max())))
        continue
    cl = rd(c, "Claim_Roll"); z[0] = max(z[0], float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max()))
    ca = rd(c, "Cash_Annual"); z[1] = max(z[1], float((ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max()))
    gm = rd(c, "Government_Market"); z[2] = max(z[2], float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())); z[3] = max(z[3], float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    z[4] = max(z[4], float(rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max()))
    it = rd(c, "Iterations"); la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max())
    main = it[it.phase.isna()] if "phase" in it else it; aux = len(it) - len(main); ni = int(main.groupby("year").iteration.max().max()); ys = sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()); mit = max(mit, ni); mre = max(mre, er)
    per = main.groupby("year").iteration.max(); solver.append(dict(case=c, max_main_loop_iteration=ni, year_of_max=int(per.idxmax()), years_over_400=int((per > 400).sum()), auxiliary_solve_rows=aux, max_final_residual=er))
    if er > TOL or ni >= 1800 or ys != list(range(2026, 2056)): bad.append(c)
for i, d_, v_, t_ in zip("abcd", ("claim roll, no forced extinguishment", "cash conservation", "issue identity", "BOJ underwriting / reserves / BOP financing = 0"), z, (TOL, 1e-6, TOL, 0)): chk("I1" + i, f"{d_}, {len(new)} new runs", v_ <= t_, f"{v_:.1e}")
chk("I1e", "ROW deposit roll", z[4] < TOL, f"{z[4]:.1e}"); chk("I1f", "convergence 1e-8, main-loop iterations < 1800, 2026-2055", not bad, f"max residual {mre:.1e}, max iterations {mit}; bad {bad}")
pd.DataFrame(solver).to_csv("Results/Solver_Effort.csv", index=False)
w = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["id", "check", "status", "value", "note"]); w.writerows(out)
for r in out: print(r[2], r[0], r[3])
