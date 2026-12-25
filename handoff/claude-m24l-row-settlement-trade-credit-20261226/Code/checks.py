"""M24l checks and tracking tables.  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md, fixed before the batch)."""
import csv, os, sys
import pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import n3_trace
R = sys.argv[1]; TOL = 1e-8
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
new = {r["case"]: r for r in read("Config/Cases.csv")}; old = {r["case"]: r for r in read("Config/Reused_Cases.csv")}; ALL = {**old, **new}
P = lambda c: f"{R}/X_{c}"
_c = {}
def rd(c, f):
    if (c, f) not in _c:
        d = pd.read_csv(f"{P(c)}/{f}.csv", low_memory=False)
        if "year" in d.columns:
            d = d[pd.to_numeric(d.year, errors="coerce").notna()].copy(); d["year"] = d.year.astype(int)
        _c[c, f] = d
    return _c[c, f]
out = []
def chk(i, d, ok, v, n=""): out.append([i, d, "PASS" if ok else "FAIL", v, n])
def files(c): return {f for f in os.listdir(P(c)) if f.endswith(".csv")}
for c, v in new.items():
    if v["profile"] in ("REGRESSION", "PRESERVE", "REPEAT"):
        a, b = c, v["reference"]; A, B = files(a), files(b)
        d = [f for f in sorted(A & B) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()]; x = sorted(A ^ B)
        gid = dict(REGRESSION="G1_", PRESERVE="G5_" if b.startswith("K24C") else "G6_", REPEAT="G3_")[v["profile"]] + c
        chk(gid, f"{c} = {b} (all CSVs byte identical)", not d and not x and (v["profile"] != "REGRESSION" or len(A & B) == 85), f"{len(A & B) - len(d)}/{len(A & B)} identical", f"differs {d} only-in-one {x}" if d or x else "")
runs = [c for c, v in ALL.items() if v["profile"] not in ("REGRESSION", "PRESERVE", "REPEAT")]
def years(c):
    k = rd(c, "Kernel_ON_Annual"); return k[k.year >= 2027].set_index("year")
Y = list(range(2027, 2056))

# ---- per-run tables
row_rows, vint_rows, trade_rows, firm_rows, gdp_rows = [], [], [], [], []
m = dict(e1=0.0, e2=0.0, e2b=0.0, e2n=0.0, e3=0.0, t1=0.0, t1d=0.0, x1=0.0, x2=0.0, c1=0.0, f1=0.0, m9=0.0, v4=0.0, cap=0.0, k1=0.0); a1 = []; a1n = 0; tn = 0; fn = 0
path = {int(r["year"]): float(r["real_volume"]) for r in read("Config/Export_Path_M24j_SQ.csv")}
for c in runs:
    v = ALL[c]; k = years(c); L = rd(c, "ledger"); L = L[L.year >= 2027]; X = rd(c, "ROW_Capacity_Transactions"); cr = rd(c, "ROW_Capacity").set_index("year").reindex(Y)
    cl = rd(c, "Claim_Roll"); ce = cl[(cl.debtor == "ROW") & (cl["item"] == "exports")]
    ce = ce.assign(origin=ce.origin.astype(int))     # the column is text in Claim_Roll (other items carry UNKNOWN)
    ex = L[(L.payer == "ROW") & (L.payee == "NFC") & (L["item"] == "exports")].groupby("year")[["accrued", "paid"]].sum().reindex(Y).fillna(0.0)
    z = lambda n: k[n].fillna(0.0) if n in k else pd.Series(0.0, index=Y)
    # ROW cash and export claims
    m["e1"] = max(m["e1"], float(cr.cash_reconciliation_residual.abs().max()))
    m["e3"] = max(m["e3"], float((cr.clearing_payment - cr.eligible_opening - cr.eligible_cash).max()))
    byo = ce.groupby("origin")[["accrued", "repaid", "acquired", "transferred"]].sum(); last = ce[ce.year == 2055].groupby("origin").close.sum()
    bond_o = byo.transferred - byo.acquired     # paid with ROW-bond cash (assignments between holders net to zero)
    bond_y = ce.groupby("year")[["transferred", "acquired"]].sum(); bond_y = (bond_y.transferred - bond_y.acquired).reindex(Y).fillna(0.0)
    want_y = rd(c, "ROW_Funding").set_index("year").nfc_cash_credit.reindex(Y).fillna(0.0) if v["row_bond"] == "CASH" else 0.0 * bond_y
    m["e2"] = max(m["e2"], float((byo.accrued - byo.repaid - bond_o - last.reindex(byo.index).fillna(0.0)).abs().max()), float((bond_y - want_y).abs().max()))
    m["e2b"] = max(m["e2b"], float((byo.repaid + bond_o - byo.accrued).max()), float(-ce.close.min()))
    nu = ce.groupby("year").accrued.sum().reindex(Y).fillna(0.0); m["e2n"] = max(m["e2n"], float((nu - (ex.accrued - ex.paid)).abs().max()))
    nfc = ce[ce.holder == "NFC"].groupby("year").close.sum(); bank = ce[ce.holder != "NFC"].groupby("year").close.sum()
    E = nfc.reindex([y - 1 for y in Y]).fillna(0.0); E.index = Y
    old_cash = X[(X.payer == "ROW") & (X["item"] == "exports") & (X.stage != "CURRENT_CLEARING")].groupby("year").cash.sum().reindex(Y).fillna(0.0)
    cur_cash = X[(X.payer == "ROW") & (X["item"] == "exports") & (X.stage == "CURRENT_CLEARING")].groupby("year").cash.sum().reindex(Y).fillna(0.0)
    k_cr = v["credit_years"]; capun = z("RAT_unrealised_X")
    demand_order = k.EX_credit_order if k_cr != "NONE" else (k.EX_order_nominal if "EX_order_nominal" in k else ex.accrued)
    after_credit = k.EX_order_nominal if "EX_order_nominal" in k else ex.accrued
    credit_un = demand_order - after_credit
    if k_cr != "NONE":
        tn += 1
        want = (float(k_cr) * k.EX_credit_order - E).clip(lower=0.0); want = want.where(want < k.EX_credit_order, k.EX_credit_order)
        m["t1"] = max(m["t1"], float((after_credit - want).abs().max()), float((k.EX_exposure_open - E).abs().max())); m["t1d"] = max(m["t1d"], float((ex.accrued - after_credit).max()))
    if v["export_demand"] == "PATH":
        m["x1"] = max(m["x1"], float((demand_order / k.defl - pd.Series(path).loc[Y]).abs().max()))
    if "EX_order_nominal" in k:
        m["x2"] = max(m["x2"], float((ex.accrued - (after_credit - capun)).abs().max()))
    # settlement order
    cur = X[(X.payer == "ROW") & (X.stage == "CURRENT_CLEARING")]; short = (cur.accrued - cur.cash).groupby(cur.year).sum().reindex(Y).fillna(0.0)
    oldp = X[(X.payer == "ROW") & (X.stage == "OLD_CLEARING")].groupby("year").cash.sum().reindex(Y).fillna(0.0)
    if v["row_allocation"] == "CURRENT_FIRST":
        a1n += 1; bad = [y for y in Y if short[y] > 1e-6 and oldp[y] > 1e-6]
        if bad: a1.append((c, bad[:5]))
    if v["clr_lineage"] == "1": m["c1"] = max(m["c1"], float((cr.lin_release - cr.lin_domestic_origin_in).max()))
    if v["row_bond"] == "CASH":
        f = rd(c, "ROW_Funding").set_index("year"); fn += 1
        m["f1"] = max(m["f1"], float((f.hh_cash_debit - f.nfc_cash_credit).abs().max()), float((f.issue - f.in_kind - f.hh_cash_debit).abs().max()), float((f.row_bond_face.diff().fillna(f.row_bond_face.iloc[0]) - f.issue + f.principal_paid).abs().max()))
    # ROW funds
    def recv(mask): return X[(X.payee == "ROW") & mask].groupby("year").cash.sum().reindex(Y).fillna(0.0)
    def paid(mask): return X[(X.payer == "ROW") & mask].groupby("year").cash.sum().reindex(Y).fillna(0.0)
    imp = X["item"].str.contains("import_content"); isex = X["item"] == "exports"; old_ = X.stage != "CURRENT_CLEARING"; bond = X["item"].str.startswith("ROW_")
    cur_items = X[(X.payer == "ROW") & (X.stage == "CURRENT_CLEARING")].groupby("year").accrued.sum().reindex(Y).fillna(0.0)
    row_claims = cl[cl.debtor == "ROW"].groupby("year").close.sum().reindex(Y).fillna(0.0)
    lin = cr.lin_release if "lin_release" in cr else pd.Series(0.0, index=Y)
    bond_in = recv(X["item"] == "ROW_bond_issue")
    row_rows.append(pd.DataFrame(dict(case=c, policy=v["policy"], year=Y, row_bond_cash_in=bond_in, opening_deposit=cr.opening_actual, restricted_opening=cr.restriction_open, eligible_opening=cr.eligible_opening, eligible_cash=cr.eligible_cash, clr_lineage_release=lin,
        excluded_cash_restricted=cr.excluded_cash, receipts_import_payments=recv(imp), receipts_other=recv(~imp & (X["item"] != "ROW_bond_issue")), payments_total=cr.clearing_payment, current_items_due=cur_items, current_items_unpaid=short, paid_export_current=cur_cash, paid_export_old=old_cash,
        paid_other_current=paid((X.stage == "CURRENT_CLEARING") & ~isex & ~bond), paid_other_old=paid(old_ & ~isex & ~bond), paid_row_bond_service=paid(bond), close_deposit=cr.close_actual, restricted_close=cr.restriction_close, row_claims_all_holders=row_claims), index=Y))
    rt = row_rows[-1]
    m["e4"] = max(m.get("e4", 0.0), float((rt.opening_deposit + rt.receipts_import_payments + rt.receipts_other + rt.row_bond_cash_in - rt.paid_export_current - rt.paid_export_old - rt.paid_other_current - rt.paid_other_old - rt.paid_row_bond_service - rt.close_deposit).abs().max()))
    # export vintages
    g_ = ce.groupby(["origin", "year"])[["repaid", "transferred", "acquired"]].sum(); rep = g_.repaid + g_.transferred - g_.acquired
    bondpaid = g_.transferred.groupby(level=0).sum() - g_.acquired.groupby(level=0).sum()
    for o_ in range(2027, 2056):
        acc = float(ex.accrued[o_]); un = float(acc - ex.paid[o_]); r_ = {y: float(rep.get((o_, y), 0.0)) for y in range(o_, 2056)}
        cum = lambda h: (acc - un + sum(a for y, a in r_.items() if y <= o_ + h)) / acc if acc > 0 and o_ + h <= 2055 else float("nan")
        vint_rows.append(dict(case=c, policy=v["policy"], vintage=o_, export_accrued=acc, paid_in_year=acc - un, unpaid_new=un, collected_later_to_2055=sum(r_.values()), of_which_paid_with_row_bond_cash=float(bondpaid.get(o_, 0.0)), outstanding_2055=float(last.get(o_, 0.0)),
                              collect_share_year0=cum(0), collect_share_by_1y=cum(1), collect_share_by_3y=cum(3), collect_share_by_5y=cum(5), collect_share_by_10y=cum(10)))
    trade_rows.append(pd.DataFrame(dict(case=c, policy=v["policy"], year=Y, export_demand_order=demand_order, export_unfilled_credit=credit_un, export_unfilled_supply=capun, export_delivered=ex.accrued, export_cash_current=cur_cash,
        export_cash_old=old_cash, export_cash_total=cur_cash + old_cash, nfc_claims_open=E, nfc_claims_close=nfc.reindex(Y).fillna(0.0), bank_claims_close=bank.reindex(Y).fillna(0.0), deflator=k.defl), index=Y))
    # domestic firm cash
    ca = rd(c, "Cash_Annual").set_index("year").reindex(Y); crd = rd(c, "Credit_Annual").set_index("year").reindex(Y); P_ = rd(c, "repayments"); U = rd(c, "unpaid_lines")
    def lp(mask): return L[mask].groupby("year").paid.sum().reindex(Y).fillna(0.0)
    paid_ = lambda names: lp((L.payer == "NFC") & L["item"].isin(names))
    wage_un = U[(U.payer == "NFC") & U["item"].isin(["wage", "employer_contribution"])].groupby("year").unpaid.sum().reindex(Y).fillna(0.0)
    tax_items = ["corporate_tax", "consumption_tax", "other_production_tax", "import_consumption_tax"]
    cin = lp(L.payee == "NFC"); cout = lp(L.payer == "NFC"); rin = P_[P_.payee == "NFC"].groupby("year").paid.sum().reindex(Y).fillna(0.0); rout = P_[P_.payer == "NFC"].groupby("year").paid.sum().reindex(Y).fillna(0.0)
    dep_open = ca.dep_NFC.shift(1); dep_open.iloc[0] = float(rd(c, "Cash_Annual").set_index("year").dep_NFC.get(2026, float("nan")))
    opt = lambda d, n: d[n] if n in d else pd.Series(0.0, index=Y)
    firm_rows.append(pd.DataFrame(dict(case=c, policy=v["policy"], year=Y, nfc_deposit_open=dep_open, cash_in_current=cin, of_which_export_current=cur_cash, cash_in_old_recovery=rin, cash_out_current=cout, cash_out_old=rout,
        paid_wages_contrib=paid_(["wage", "employer_contribution"]), paid_taxes=paid_(tax_items), paid_dividends=paid_(["profit_linked_dividend"]), paid_import_content=lp((L.payer == "NFC") & L["item"].str.contains("import_content")),
        financing_and_other_net=ca.dep_NFC - dep_open - (cin - cout + rin - rout), nfc_deposit_close=ca.dep_NFC, nfc_unpaid_new=opt(ca, "unpaid_NFC").fillna(0.0), of_which_unpaid_wages=wage_un, nfc_loans_close=crd.loans_nfc_close, credit_demand=crd.demand_nfc,
        credit_approved=crd.approved_nfc, principal_repaid=crd.principal_nfc, bank_liquidity_cap=crd.cap_liquidity, bank_liquidity_ratio=crd.liquidity_ratio, fin_deposit=ca.dep_FIN, firm_investment=k.I_firm, investment_unfunded=z("F_unfunded"), investment_budget=z("D_nfc_investment_budget")), index=Y))
    # GDP composition / imports
    q = L[(L.payee == "ROW") & L["item"].str.contains("import_content")].groupby("year").accrued.sum().reindex(Y).fillna(0.0); m["m9"] = max(m["m9"], float((q - k.M).abs().max()))
    comp = k.owner_service + k.HH_market_consumption + k.C_npish + k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish + k.G_cash + k.G_noncash_cfc + k.X - k.M - z("cash_delivery_unpaid_domestic_orders")
    m["v4"] = max(m["v4"], float((k.gdp_nominal - comp).abs().max())); m["cap"] = max(m["cap"], float((k.real_gdp - k.capacity).max()))
    ip = rd(c, "Investment_Price_Annual").set_index("year").reindex(Y)
    m["k1"] = max(m["k1"], float((ip.nominal_formation - (k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish - z("cash_delivery_unpaid_capital_orders"))).abs().max()))
    vm = rd(c, "Volume_Measure_Annual").set_index("year").reindex(Y)
    gdp_rows.append(pd.DataFrame(dict(case=c, policy=v["policy"], year=Y, gdp_nominal=k.gdp_nominal, deflator=k.defl, real_gdp_constant_price=vm.real_gdp_constant_price, real_gdp_current=k.gdp_nominal / k.defl, capacity=k.capacity,
        owner_service=k.owner_service, market_consumption_nominal=k.HH_market_consumption, npish_consumption_nominal=k.C_npish, HH_housing_inv=k.HH_housing_inv, I_firm=k.I_firm, I_gg=k.I_gg, I_npish=k.I_npish, X=k.X, M=k.M, net_exports=k.X - k.M, government_consumption=k.G_cash + k.G_noncash_cfc, undelivered_adjustment=z("cash_delivery_unpaid_domestic_orders"), capital_close=k.capital_close, fill_ratio=k.RAT_scale), index=Y))
for name, t in (("ROW_Funds_Annual", row_rows), ("Export_Trade_Credit_Annual", trade_rows), ("Domestic_Firm_Cash_Annual", firm_rows), ("GDP_Composition_Annual", gdp_rows)):
    pd.concat(t).to_csv(f"Data/{name}_M24l.csv", index=False, float_format="%.10g")
vt = pd.DataFrame(vint_rows); gap = float((vt.paid_in_year + vt.collected_later_to_2055 + vt.outstanding_2055 - vt.export_accrued).abs().max())
chk("E2c", "vintage table rows close: accrued = paid in year + collected later + outstanding 2055", gap <= 1e-6, f"{gap:.1e}")
pd.DataFrame(vint_rows).to_csv("Data/Export_Claim_Vintages_M24l.csv", index=False, float_format="%.10g")
chk("E1", "ROW deposit roll (cash reconciliation)", m["e1"] <= TOL, f"{m['e1']:.1e}")
chk("E2", "export claims by vintage: new unpaid = recovered + outstanding (all holders); transfers net to zero", m["e2"] <= TOL, f"{m['e2']:.1e}")
chk("E2b", "no vintage recovered beyond its unpaid amount; no negative claim", m["e2b"] <= TOL, f"{m['e2b']:.1e}")
chk("E2n", "claim roll new export claims = ledger accrued - paid in year", m["e2n"] <= TOL, f"{m['e2n']:.1e}")
chk("E4", "ROW tracking table rolls: opening + receipts + bond cash - payments = closing deposit", m["e4"] <= TOL, f"{m['e4']:.1e}")
chk("E3", "ROW payments <= unrestricted opening + eligible receipts", m["e3"] <= TOL, f"max excess {m['e3']:.1e}")
chk("T1", "credit limit: delivery order = min(order, max(0, k*order - NFC claims at prior year end)), recomputed", tn > 0 and m["t1"] <= TOL and m["t1d"] <= TOL, f"{tn} runs, rule {m['t1']:.1e}, delivered above order {m['t1d']:.1e}")
chk("X1", "common export path runs: demand order / deflator = path", m["x1"] <= 1e-9, f"{m['x1']:.1e}")
chk("X2", "ledger export accrual = order after credit - unfilled supply", m["x2"] <= TOL, f"{m['x2']:.1e}")
chk("A1", "current-first: no old claim is paid while a current ROW item is short", a1n > 0 and not a1, f"{a1n} runs, violations {a1}")
chk("C1", "CLR lineage release <= domestic-origin receipts of CLR", m["c1"] <= TOL, f"max excess {m['c1']:.1e}")
chk("F1", "ROW bond: household payment = firm receipt = cash issue; face roll", fn > 0 and m["f1"] <= TOL, f"{fn} runs, {m['f1']:.1e}")
chk("M9", "GDP imports = sum of all import-content payments in the ledger", m["m9"] <= TOL, f"{m['m9']:.1e}")
chk("V4", "GDP components close", m["v4"] <= TOL, f"{m['v4']:.1e}")
chk("C2", "real GDP <= production capacity", m["cap"] <= TOL, f"max excess {m['cap']:.1e}")
chk("K1", "capital formation identity", m["k1"] <= TOL, f"{m['k1']:.1e}")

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
    elif payer == "NFC" and ALL[c]["row_bond"] == "CASH" and x["deposit"] <= float(rd(c, "ROW_Funding").set_index("year").nfc_cash_credit.get(y, 0.0)) + 1e-6: x["class"] = "NFC_BOND_CASH_AFTER_RECOVERY_PASS"
    else: x["class"] = "OTHER"
    if x["class"] == "OTHER": other.append(x)
pd.DataFrame(r10, columns=["case", "year", "payer", "deposit", "class"]).to_csv("Results/R10_Violations.csv", index=False)
cnt = pd.DataFrame(r10, columns=["case", "year", "payer", "deposit", "class"])["class"].value_counts().to_dict()
chk("R10b", "(after the fact) every R10 violation is the FIN dividend limit or ROW-bond cash received after the recovery pass", not other, f"{cnt}", str(other[:3]) if other else "")
tr = []
for c, v in ALL.items():
    if v["policy"] == "N3" and v["profile"] not in ("REGRESSION", "PRESERVE", "REPEAT"): tr += n3_trace.replay(P(c), c, True)
T = pd.DataFrame(tr); T.to_csv("Data/N3_Review_Trace_M24l.csv", index=False, float_format="%.10g")
chk("N1", "independent replay of the N3 review = engine decision and rate", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)}")

# ---- standing identities (new runs)
z = [0] * 5; bad = []; mit = 0; mre = 0; solver = []
for c in new:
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
