"""M24k checks and tracking tables.  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md, fixed before the runs)."""
import csv, math, os, sys
import pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import n3_trace
R = sys.argv[1]; TOL = 1e-8; XTOL = 1e-6
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
new = {r["case"]: r for r in read("Config/Cases.csv")}; old = {r["case"]: r for r in read("Config/Reused_Cases.csv")}; ALL = {**old, **new}
P = lambda c: f"{R}/X_{c}"
_c = {}
def rd(c, f):
    if (c, f) not in _c: _c[c, f] = pd.read_csv(f"{P(c)}/{f}.csv")
    return _c[c, f]
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
def files(c): return {f for f in os.listdir(P(c)) if f.endswith(".csv")}
def cmp(a, b):
    A, B = files(a), files(b)
    return [f for f in sorted(A & B) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()], sorted(A ^ B), len(A & B)
for c, v in new.items():
    if v["profile"] in ("REGRESSION", "PRESERVE", "REPEAT"):
        gid = dict(REGRESSION="G1_", PRESERVE="G5_", REPEAT="G3_")[v["profile"]] + c
        d, x, n = cmp(c, v["reference"]); ok = not d and not x and (v["profile"] != "REGRESSION" or n == 85)
        chk(gid, f"{c} = {v['reference']} (all CSVs byte identical)", ok, f"{n - len(d)}/{n} identical", f"differs {d} only-in-one {x}" if d or x else "")
runs = [c for c, v in ALL.items() if v["profile"] not in ("REGRESSION", "PRESERVE")]
def years(c):
    k = rd(c, "Kernel_ON_Annual"); return k[k.year >= 2027].set_index("year")

def volume(c):
    k = years(c); a = rd(c, "Tax_Audit_Annual").set_index("year").loc[k.index]
    C = k.HH_market_consumption; pf = a.price_factor; g = k.gdp_nominal
    wedge = C * (1 - 1 / pf); npw = k.C_npish * (1 - 1 / pf)   # all runs here separate household and NPISH imports
    z = lambda n: k[n].fillna(0.0) if n in k else 0.0
    comp = k.owner_service + C + k.C_npish + k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish + k.G_cash + k.G_noncash_cfc + k.X - k.M - z("cash_delivery_unpaid_domestic_orders")
    return pd.DataFrame(dict(gdp_nominal=g, deflator=k.defl, price_factor=pf, real_gdp_current=g / k.defl, real_gdp_constant_price=(g - wedge) / k.defl,
        real_gdp_constant_price_incl_npish=(g - wedge - npw) / k.defl, capacity=k.capacity, market_consumption_nominal=C, npish_consumption_nominal=k.C_npish,
        HH_housing_inv=k.HH_housing_inv, I_firm=k.I_firm, I_gg=k.I_gg, I_npish=k.I_npish, G_cash=k.G_cash, X=k.X, M=k.M, net_exports=k.X - k.M,
        export_volume=k.X / k.defl, capital_close=k.capital_close, RAT_scale=k.RAT_scale, components_residual=g - comp), index=k.index)
V = {c: volume(c) for c in runs}
pd.concat([d.assign(case=c, policy=ALL[c]["policy"]) for c, d in V.items()]).reset_index().to_csv("Data/GDP_Composition_Annual_M24k.csv", index=False, float_format="%.10g")
res = max(float(d.components_residual.abs().max()) for d in V.values()); nat = 0.0
for c in runs:
    a = rd(c, "Volume_Measure_Annual").set_index("year"); b = V[c]
    for col in ("real_gdp_current", "real_gdp_constant_price"): nat = max(nat, float((a[col] - b[col]).abs().max()))
    nat = max(nat, float(a.gdp_components_residual.abs().max()))
chk("V4", "GDP components close; native constant-price record = recomputed", max(res, nat) <= TOL, f"components {res:.1e}, native {nat:.1e}")
c1 = max(float((years(c).real_gdp - years(c).capacity).max()) for c in runs)
chk("C1", "real GDP <= production capacity, every run and year", c1 <= TOL, f"max excess {c1:.1e}")

# ---- imports: GDP M = ledger
m9 = 0.0
for c in runs:
    L = rd(c, "ledger"); L = L[L.year >= 2027]; k = years(c)
    q = L[(L.payee == "ROW") & L["item"].str.contains("import_content")].groupby("year").accrued.sum().reindex(k.index).fillna(0.0)
    m9 = max(m9, float((q - k.M).abs().max()))
chk("M9", "GDP imports = sum of all import-content payments in the ledger", m9 <= TOL, f"max {m9:.1e}")

# ---- export orders, supply sharing, ROW settlement
path = {int(r["year"]): float(r["real_volume"]) for r in read("Config/Export_Path_M24j_SQ.csv")}
x_ratio = None
x1 = x2 = xs = 0.0; neg = 0; clamp = 0; ex_rows = []
for c in runs:
    v = ALL[c]; k = years(c); L = rd(c, "ledger"); L = L[L.year >= 2027]
    ex = L[(L.payer == "ROW") & (L.payee == "NFC") & (L["item"] == "exports")].groupby("year")[["accrued", "paid"]].sum().reindex(k.index).fillna(0.0)
    cand = v["export_demand"] != "NOMINAL_GDP"
    un = k.RAT_unrealised_X.fillna(0.0) if "RAT_unrealised_X" in k else k.X * 0
    order = k.EX_order_nominal if cand else ex.accrued
    if cand:
        if v["export_demand"] == "PATH": want = pd.Series(path).loc[k.index]
        else:
            g = float(v["export_growth"]); q = k.EX_real_orders / (1 + g) ** (k.index.to_series() - 2026)
            x_ratio = float(q.iloc[0] / 580.0) if x_ratio is None else x_ratio
            want = x_ratio * 580.0 * (1 + g) ** (k.index.to_series() - 2026)
        x1 = max(x1, float((k.EX_real_orders - want).abs().max()), float((k.EX_order_nominal / k.defl - k.EX_real_orders).abs().max()))
        x2 = max(x2, float((ex.accrued - (order - un)).abs().max()))
        neg += int((un < -TOL).sum()) + int(((un > TOL) & (k.EX_private_only_scale >= 1 - 1e-12) if "EX_private_only_scale" in k else un > TOL).sum())  # 1e-8 as preregistered
        if v["export_supply"] == "SHARED":
            clamp += int(k.EX_supply_clamp.sum()); xs = max(xs, float(((order - un) / order - k.RAT_scale).abs().max()))
    cl = rd(c, "Claim_Roll"); claim = cl[(cl.debtor == "ROW") & (cl.holder == "NFC")].groupby("year").close.sum().reindex(k.index).fillna(0.0)
    cr = rd(c, "ROW_Capacity"); cr = cr.set_index("year").reindex(k.index)
    ex_rows.append(pd.DataFrame(dict(case=c, policy=v["policy"], year=k.index, export_order_nominal=order, export_order_real=order / k.defl, export_unfilled_supply=un,
        export_delivered_accrued=ex.accrued, export_delivered_real=ex.accrued / k.defl, export_cash_current=ex.paid, export_unpaid_current=ex.accrued - ex.paid,
        nfc_claims_on_row_close=claim, row_incoming_cash=cr.incoming_cash, row_outgoing_cash=cr.outgoing_cash, row_deposit_close=cr.close_actual, row_restricted_close=cr.restriction_close,
        deflator=k.defl, fill_ratio=k.RAT_scale)))
pd.concat(ex_rows).to_csv("Data/Export_ROW_Annual_M24k.csv", index=False, float_format="%.10g")
chk("X1", "candidate real export orders = the policy-common path; nominal = real x deflator", x1 <= 1e-9, f"max {x1:.1e}; base ratio {x_ratio:.9f}")
chk("X2", "ledger export accrual = order - unfilled supply; unfilled >= 0 and only when capacity binds", x2 <= TOL and neg == 0, f"max {x2:.1e}, {neg} violations")
chk("X2s", "shared supply: delivered / order = the common fill ratio; no clamp", xs <= 1e-9 and clamp == 0, f"max {xs:.1e}, clamps {clamp}")
w = 0.0
for col in ("gdp_nominal", "real_gdp_constant_price", "X", "M"): w = max(w, float((V["MKEPQ"][col] - V["K24CQ"][col]).abs().max()))
chk("X3", "SQ with the SQ common export path reproduces K24CQ (GDP, real GDP, X, M) within 1e-6", w <= XTOL, f"max {w:.1e}")

# ---- shift, NPISH investment, capital formation
s1 = 0.0; n2 = 0.0; k1 = 0.0; q0 = None; inv_rows = []
for c in runs:
    v = ALL[c]; k = years(c); ip = rd(c, "Investment_Price_Annual").set_index("year").loc[k.index]
    if v["shift"] == "NONE": s1 = max(s1, float(k.native_replacement_transfer.abs().max()))
    if v["npish_investment"] == "VOLUME":
        q = k.I_npish / ip.investment_price; q0 = float(q.iloc[0]) if q0 is None else q0
        n2 = max(n2, float((q - q0).abs().max()))
    z = k.cash_delivery_unpaid_capital_orders.fillna(0.0) if "cash_delivery_unpaid_capital_orders" in k else 0.0
    k1 = max(k1, float((ip.nominal_formation - (k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish - z)).abs().max()))
    col = lambda n: k[n] if n in k else k.X * float("nan")
    inv_rows.append(pd.DataFrame(dict(case=c, policy=v["policy"], year=k.index, consumption_desired=col("HH_C_desired"), consumption_financed=col("HH_C_financed"), consumption_delivered_market=k.HH_market_consumption,
        consumption_unrealised=col("RAT_unrealised_C_hh"), housing_investment=k.HH_housing_inv, firm_replacement_wanted=col("F_repl_wanted"), firm_expansion_wanted=col("F_exp_wanted"),
        firm_funding_available=col("F_fund"), firm_orders_financed_replacement=col("F_fin_repl"), firm_orders_financed_expansion=col("F_fin_exp"), firm_unfunded=col("F_unfunded"),
        shift_to_replacement=col("native_replacement_transfer"), firm_investment_delivered=k.I_firm, firm_undelivered=col("RAT_unrealised_I_firm"), firm_borrow_plan=col("F_borrow_plan"),
        npish_investment=k.I_npish, npish_investment_volume=k.I_npish / ip.investment_price, government_investment=k.I_gg, investment_price=ip.investment_price,
        nominal_capital_formation=ip.nominal_formation, real_capital_formation=ip.realised_formation, capital_close=ip.capital_close, capacity=k.capacity, fill_ratio=k.RAT_scale, capital_import_share=col("capital_import_share"), import_leak_share=col("import_leak_share"), imports_total=k.M)))
pd.concat(inv_rows).to_csv("Data/Consumption_Investment_Capital_Annual_M24k.csv", index=False, float_format="%.10g")
chk("S1", "no-shift control: shifted amount 0", s1 <= 1e-12, f"max {s1:.1e}")
chk("N2", "NPISH investment candidate = constant real volume x investment price", n2 <= TOL and q0 is not None, f"max {n2:.1e}; base volume {q0:.9f}")
chk("K1", "recorded nominal capital formation = housing + firm + government + NPISH investment - unpaid capital orders", k1 <= TOL, f"max {k1:.1e}")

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
    for y in range(2026, 2056):
        for r in up[up.year == y].itertuples(index=False): kk = (r.payer, r.payee, r.item, y); open_[kk] = open_.get(kk, 0.0) + r.unpaid
        for r in rp[rp.year == y].itertuples(index=False):
            kk = (r.payer, r.payee, r.item, r.origin_year)
            if kk in open_: open_[kk] -= r.paid
        if y >= 2027:
            for payer in {kk[0] for kk, v_ in open_.items() if v_ > 1e-6 and kk[3] < y}:
                col = "dep_" + payer
                if payer in ("ROW", "CLR", "UNID", "HH") or col not in ca: continue
                if ca.loc[y, col] > 1e-6: r10.append(dict(case=c, year=y, payer=payer, deposit=ca.loc[y, col]))
chk("R8", "tax register closes, nothing extinguished, = Claim_Roll, no double recovery, earlier years only", max(r8.values()) <= TOL and r8b, ", ".join(f"{k} {v:.1e}" for k, v in r8.items()))
chk("R10", "no payer with old claims keeps free deposits above 1e-6 at year end", not r10, f"{len(r10)} case-years")

# ---- N3 replay
tr = []
for c, v in ALL.items():
    if v["policy"] == "N3" and v["profile"] not in ("REGRESSION", "PRESERVE"): tr += n3_trace.replay(P(c), c, v["profile"] != "REBATE")
T = pd.DataFrame(tr); T.to_csv("Data/N3_Review_Trace_M24k.csv", index=False, float_format="%.10g")
chk("N1", "independent replay of the N3 review = engine decision and rate", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)}")

# ---- standing identities (new runs)
z = [0] * 5; bad = []; mit = 0; mre = 0; solver = []
for c in new:
    cl = rd(c, "Claim_Roll"); z[0] = max(z[0], float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max()))
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]; z[1] = max(z[1], float((ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max()))
    gm = rd(c, "Government_Market"); z[2] = max(z[2], float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())); z[3] = max(z[3], float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    z[4] = max(z[4], float(rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max()))
    it = rd(c, "Iterations"); it = it[pd.to_numeric(it.year, errors="coerce").notna()]; la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max())
    # main-loop iterations only: rows of the auxiliary wedge solve (column `phase`) carry a running row number, not a loop count
    main = it[it.phase.isna()] if "phase" in it else it; aux = len(it) - len(main); ni = int(main.groupby("year").iteration.max().max()); ys = sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()); mit = max(mit, ni); mre = max(mre, er)
    per = main.groupby("year").iteration.max(); solver.append(dict(case=c, max_main_loop_iteration=ni, year_of_max=int(per.idxmax()), years_over_400=int((per > 400).sum()), auxiliary_solve_rows=aux, max_final_residual=er))
    if er > TOL or ni >= 1800 or ys != list(range(2026, 2056)): bad.append(c)
for i, d_, v_, t_ in zip("abcd", ("claim roll, no forced extinguishment", "cash conservation", "issue identity", "BOJ underwriting / reserves / BOP financing = 0"), z, (TOL, 1e-6, TOL, 0)): chk("I1" + i, f"{d_}, {len(new)} new runs", v_ <= t_, f"{v_:.1e}")
chk("I1e", "ROW deposit roll", z[4] < TOL, f"{z[4]:.1e}"); chk("I1f", "convergence 1e-8, main-loop iterations < 1800, 2026-2055", not bad, f"max residual {mre:.1e}, max iterations {mit}; bad {bad}")
pd.DataFrame(solver).to_csv("Results/Solver_Effort.csv", index=False)
w = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["id", "check", "status", "value", "note"]); w.writerows(out)
for r in out: print(r[2], r[0], r[3])
