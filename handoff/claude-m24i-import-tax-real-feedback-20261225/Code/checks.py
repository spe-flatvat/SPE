"""M24i checks and tables.  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md, fixed before the runs)."""
import csv, math, os, sys
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import n3_trace
R = sys.argv[1]; TOL = 1e-8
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
def cmp(a, b, skip=()):
    A, B = files(a) - set(skip), files(b) - set(skip)
    return [f for f in sorted(A & B) if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()], sorted(A ^ B), len(A & B)
for c, v in new.items():
    if v["profile"] == "REGRESSION":
        d, x, n = cmp(c, v["reference"]); chk("G1_" + c, f"default OFF = {v['reference']}", not d and not x and n == 85, f"{n-len(d)}/{n} identical")
d, x, n = cmp("I24RP", "I24CF"); chk("G3", "repeat run identical", not d and not x, f"{n-len(d)}/{n} identical {d}")
runs = [c for c, v in ALL.items() if v["profile"] != "REGRESSION"]
SEP = lambda c: ALL[c]["imports"] == "1"
FB = lambda c: ALL[c]["feedback"].split(",")

# ---- price / volume for every case (native record for new runs; same formula from accepted columns for reused runs)
def volume(c):
    k = rd(c, "Kernel_ON_Annual"); k = k[k.year >= 2027].set_index("year"); a = rd(c, "Tax_Audit_Annual").set_index("year").loc[k.index]
    z = lambda n: k[n].fillna(0.0) if n in k else 0.0
    C = k.HH_market_consumption; m = k.import_leak_share; pf = a.price_factor; g = k.gdp_nominal
    wedge = (1.0 if SEP(c) else 1 - m) * C * (1 - 1 / pf); real = (g - wedge) / k.defl
    comp = k.owner_service + C + k.C_npish + k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish + k.G_cash + k.G_noncash_cfc + k.X - k.M - z("cash_delivery_unpaid_domestic_orders")
    e = float(ALL[c]["eps"])
    return pd.DataFrame(dict(price_factor=pf, deflator=k.defl, import_share=m, market_consumption_nominal=C, market_imports_nominal=m * C / (pf if SEP(c) else 1.0), gdp_nominal=g,
        price_wedge_in_gdp=wedge, real_gdp_current=g / k.defl, real_gdp_constant_price=real, gdp_deflator_constant_price=g / real, market_price_index=k.defl * pf,
        market_volume_current=C / k.defl, market_volume_constant_price=C / (k.defl * pf), money_target=k.HH_native_target, desired_nominal=k.HH_C_desired,
        financed_nominal=k.HH_C_financed, unmet_nominal=k.HH_C_desired - C, money_target_unspent=k.HH_native_target - k.HH_C_desired, desired_quantity=k.HH_C_desired / pf / k.defl,
        disposable_income=k.HH_disposable, hh_saving=k.HH_saving, hh_fund=k.HH_fund, components_residual=g - comp,
        owner_service=k.owner_service, C_npish=k.C_npish, HH_housing_inv=k.HH_housing_inv, I_firm=k.I_firm, I_gg=k.I_gg, I_npish=k.I_npish, G_cash=k.G_cash, G_noncash_cfc=k.G_noncash_cfc, X=k.X, M=k.M,
        eps=e), index=k.index)
V = {c: volume(c) for c in runs}
pd.concat([d.assign(case=c) for c, d in V.items()]).reset_index().to_csv("Data/Price_Volume_GDP_Annual_M24i.csv", index=False, float_format="%.10g")
res = max(float(d.components_residual.abs().max()) for d in V.values()); iddef = max(float((d.gdp_deflator_constant_price * d.real_gdp_constant_price - d.gdp_nominal).abs().max()) for d in V.values())
one = max([float((d.real_gdp_constant_price - d.real_gdp_current)[(d.price_factor - 1).abs() < 1e-15].abs().max()) for d in V.values() if ((d.price_factor - 1).abs() < 1e-15).any()] or [float("nan")])
nat = 0.0
for c, v in new.items():
    if v["profile"] == "REGRESSION": continue
    a = rd(c, "Volume_Measure_Annual").set_index("year"); b = V[c]
    for col in ("real_gdp_current", "real_gdp_constant_price", "price_wedge_in_gdp", "market_volume_constant_price"): nat = max(nat, float((a[col] - b[col]).abs().max()))
    nat = max(nat, float(a.gdp_components_residual.abs().max()))
chk("V4", "GDP components close; factor 1 gives current = constant price; deflator x real = nominal; native = recomputed", max(res, iddef, one, nat) <= TOL, f"components {res:.1e}, factor-1 {one:.1e}, identity {iddef:.1e}, native {nat:.1e}")
b3 = 0.0
for c, d in V.items():
    b3 = max(b3, float((d.desired_nominal - d.money_target * d.price_factor ** (1 - d.eps)).abs().max()), float((d.market_consumption_nominal - d.desired_nominal).max()),
             float((d.financed_nominal - d.desired_nominal).max()), float((d.financed_nominal - d.hh_fund).max()))
chk("B3", "desired = money target x factor^(1-eps); spent <= desired and <= fund; all cases", b3 <= 1e-9, f"max {b3:.1e}")

# ---- tax claims and recovery
r8 = dict(roll=0.0, ext=0.0, claim=0.0, dbl=0.0); r8b = True; r9 = 0.0; r10 = []; recs = []; nfc = []
for c in runs:
    rc = ALL[c]["recovery"]; g = rd(c, "Tax_Settlement_Annual")
    r8["roll"] = max(r8["roll"], float((g.opening + g.new_unpaid - g.prior_recovery - g.extinguished - g.closing).abs().max())); r8["ext"] = max(r8["ext"], float(g.extinguished.abs().max()))
    cl = rd(c, "Claim_Roll"); b = cl[cl["item"].isin(g["item"].unique())].groupby(["year", "debtor", "holder", "item"])[["close", "repaid"]].sum(); b.index.names = ["year", "payer", "receiver", "item"]
    a = g.groupby(["year", "payer", "receiver", "item"])[["closing", "prior_recovery"]].sum(); j = a.join(b, how="outer").fillna(0.0)
    j = j[j.index.get_level_values("receiver").map(lambda h: h == "GOV" or str(h).startswith("SS"))]
    r8["claim"] = max(r8["claim"], float((j.closing - j.close).abs().max()), float((j.prior_recovery - j.repaid).abs().max()))
    cum = g.sort_values("year").groupby(["payer", "receiver", "item", "origin_year"])[["new_unpaid", "prior_recovery"]].cumsum(); r8["dbl"] = max(r8["dbl"], float((cum.prior_recovery - cum.new_unpaid).max()))
    r8b &= bool((g[g.prior_recovery > 1e-12].origin_year < g[g.prior_recovery > 1e-12].year).all())
    up = rd(c, "unpaid_lines"); rp = rd(c, "repayments"); ca = rd(c, "Cash_Annual").set_index("year")
    open_ = {}
    ukey = up.columns.tolist()
    for y in range(2026, 2056):
        for r in up[up.year == y].itertuples(index=False): k = (r.payer, r.payee, r.item, y); open_[k] = open_.get(k, 0.0) + r.unpaid
        rows = rp[rp.year == y]; paid = {}
        for r in rows.itertuples(index=False):
            if r.payer == "ROW" or (r.payer, r.payee, r.item) == ("HH", "GOV", "income_tax"): continue
            paid[r.payer, r.payee, r.item, r.origin_year] = paid.get((r.payer, r.payee, r.item, r.origin_year), 0.0) + r.paid
        if rc == "PRO_RATA":
            tiers = {}
            for k, v_ in open_.items():
                if k[3] < y and v_ > 1e-9: tiers.setdefault((k[0], k[3]), []).append(k)
            for t, keys in tiers.items():
                tot = math.fsum(open_[k] for k in keys); got = math.fsum(paid.get(k, 0.0) for k in keys)
                if got > 1e-9: r9 = max(r9, max(abs(paid.get(k, 0.0) - got * open_[k] / tot) for k in keys))
        for r in rows.itertuples(index=False):
            k = (r.payer, r.payee, r.item, r.origin_year)
            if k in open_: open_[k] -= r.paid
        if y >= 2027:
            for payer in {k[0] for k, v_ in open_.items() if v_ > 1e-6 and k[3] < y}:
                col = "dep_" + payer
                if payer in ("ROW", "CLR", "UNID", "HH") or col not in ca: continue
                if ca.loc[y, col] > 1e-6: r10.append(dict(case=c, year=y, payer=payer, deposit=ca.loc[y, col]))
    x = rp[rp.year >= 2027].groupby(["payer", "payee", "item"]).paid.sum().reset_index(); x.insert(0, "case", c); recs.append(x)
    ca2 = ca[ca.index >= 2027]; cr = rd(c, "Credit_Annual").set_index("year"); cr = cr[cr.index >= 2027]
    nfc.append(pd.DataFrame(dict(case=c, year=ca2.index, nfc_cash_in=ca2.cash_in_NFC, nfc_cash_out=ca2.cash_out_NFC, nfc_new_unpaid=ca2.get("unpaid_NFC", 0.0), nfc_deposit_close=ca2.dep_NFC,
                                 gov_deposit_close=ca2.dep_GOV, nfc_old_claims_paid=rp[(rp.payer == "NFC") & (rp.year >= 2027)].groupby("year").paid.sum().reindex(ca2.index).fillna(0.0).values,
                                 credit_demand_nfc=cr.demand_nfc.reindex(ca2.index).values, credit_approved_nfc=cr.approved_nfc.reindex(ca2.index).values, credit_binding=cr.binding.reindex(ca2.index).values)))
chk("R8", "tax register closes, nothing extinguished, = Claim_Roll, no double recovery, earlier years only", max(r8.values()) <= TOL and r8b, ", ".join(f"{k} {v:.1e}" for k, v in r8.items()))
chk("R9", "pro rata: within payer and origin year recovery is proportional to the open balance (recomputed)", r9 <= 1e-8, f"max {r9:.1e}")
chk("R10", "no payer with old claims keeps free deposits above 1e-6 at year end", not r10, f"{len(r10)} case-years " + " ".join(sorted({x['case'] + ':' + x['payer'] for x in r10})[:12]))
pd.DataFrame(r10, columns=["case", "year", "payer", "deposit"]).to_csv("Data/Free_Cash_With_Old_Claims_M24i.csv", index=False, float_format="%.10g")
Rc = pd.concat(recs); Rc.to_csv("Data/Recovery_By_Creditor_M24i.csv", index=False, float_format="%.10g")
pd.concat(nfc).to_csv("Data/NFC_Liquidity_Trace_M24i.csv", index=False, float_format="%.10g")

# ---- N3: replay of the engine rule, and a NOT-FED-BACK diagnostic with the basket price in the income deflator
tr, dg = [], []
for c, v in ALL.items():
    if v["policy"] != "N3" or v["profile"] == "REGRESSION": continue
    tr += n3_trace.replay(P(c), c, "N3_INCOME" in FB(c))
    k = rd(c, "Kernel_ON_Annual").set_index("year"); p = rd(c, "Policy_Tax").set_index("year"); a = rd(c, "Tax_Audit_Annual").set_index("year")
    for y in range(2030, 2056):
        if y - 3 < 2027: continue
        g = (k.HH_cash_resource[y - 1] / k.defl[y - 1] / (k.HH_cash_resource[y - 3] / k.defl[y - 3])) ** 0.5 - 1
        g2 = ((k.HH_cash_resource[y - 1] / (k.defl[y - 1] * a.price_factor[y - 1])) / (k.HH_cash_resource[y - 3] / (k.defl[y - 3] * a.price_factor[y - 3]))) ** 0.5 - 1
        cls = lambda x: "SEVERE" if x < n3_trace.SEVERE else "SLOW" if x < n3_trace.FLOOR else "NORMAL"
        dg.append(dict(case=c, year=y, growth_engine_deflator=g, growth_with_basket_price=g2, class_engine=cls(g), class_with_basket_price=cls(g2), engine_decision=p.n3_reason[y]))
T = pd.DataFrame(tr); T.to_csv("Data/N3_Review_Trace_M24i.csv", index=False, float_format="%.10g")
pd.DataFrame(dg).to_csv("Data/N3_Deflator_Diagnostic_M24i.csv", index=False, float_format="%.10g")
chk("N1", "independent replay of N3 review (consumer-price income where connected) = engine decision and rate", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)}")

# ---- M24i: import settlement, import tax, feedback
m1 = m2 = m3 = m5 = m6 = m7 = 0.0; neg = 0; track = []; flows = []; nrate = 0.0
for c in runs:
    L = rd(c, "ledger"); L = L[L.year >= 2027]; d = V[c]
    s_ = lambda f: L[f].groupby("year")[["accrued", "paid"]].sum().reindex(d.index).fillna(0.0)
    hhrow = s_((L.payer == "HH") & (L.payee == "ROW") & (L["item"] == "consumption_incl_vat_import_content"))
    hhnfc = s_((L.payer == "HH") & (L.payee != "ROW") & L["item"].isin(["consumption_incl_vat", "patient_charge_within_consumption"]))
    it_ = s_(L["item"] == "import_consumption_tax"); dom = s_(L["item"] == "consumption_tax"); ref = s_(L["item"] == "consumption_tax_refund")
    imp_all = s_(L["item"].str.contains("import_content") & (L.payee == "ROW"))
    C = d.market_consumption_nominal; pf = d.price_factor; mm = d.import_share
    expect = mm * C / (pf if SEP(c) else 1.0); wedge_paid = hhrow.accrued - mm * C / pf
    m1 = max(m1, float((hhrow.accrued - expect).abs().max()))
    m3 = max(m3, float((hhrow.accrued + hhnfc.accrued - C).abs().max()))
    a = rd(c, "Tax_Audit_Annual").set_index("year").loc[d.index]
    total = it_.accrued + dom.accrued - ref.accrued; m2 = max(m2, float((total - a.accrued).abs().max()))
    if SEP(c):
        rate = (1 + 0.75 * 0.10 + 0.25 * 0.08) * pf - 1
        m2 = max(m2, float((it_.accrued - rate * mm * C / pf).abs().max())); neg += int((ref.accrued > 1e-12).sum()) + int((it_.accrued - total > 1e-9).sum())
        both = (dom.accrued > 1e-9) & (it_.accrued > 1e-9); nrate = max(nrate, float((dom.paid[both] / dom.accrued[both] - it_.paid[both] / it_.accrued[both]).abs().max()))
    else:
        neg += int((it_.accrued.abs() > 0).sum())
    m6 = max(m6, float((it_.paid + dom.paid - ref.paid - a.cash).abs().max()))
    if c in new and new[c]["profile"] != "REGRESSION":
        T_ = rd(c, "Import_Tax_Annual").set_index("year").loc[d.index]
        m7 = max(m7, float((T_.foreign_payment_household - hhrow.accrued).abs().max()), float((T_.consumption_tax_total - total).abs().max()), float((T_.import_tax_assessed - it_.accrued).abs().max()),
                 float((T_.input_credit + T_.domestic_tax_assessed - T_.consumption_tax_total).abs().max()), float((T_.foreign_payment_all_imports - imp_all.accrued).abs().max()))
    k = rd(c, "Kernel_ON_Annual").set_index("year").loc[d.index]; ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()].set_index("year").loc[d.index]
    cl = rd(c, "Claim_Roll"); rowc = cl[cl.holder == "ROW"].groupby("year").close.sum().reindex(d.index).fillna(0.0)
    track.append(pd.DataFrame(dict(case=c, year=d.index, price_factor=pf, household_purchases=C, household_import_payment=hhrow.accrued, household_import_paid=hhrow.paid, ex_tax_value=mm * C / pf,
        tax_wedge_in_foreign_payment=wedge_paid, import_tax_accrued=it_.accrued, import_tax_paid=it_.paid, import_tax_unpaid=it_.accrued - it_.paid, input_credit=it_.accrued - ref.accrued, refund=ref.accrued,
        domestic_tax_accrued=dom.accrued, domestic_tax_paid=dom.paid, domestic_tax_unpaid=dom.accrued - dom.paid, consumption_tax_total=total)))
    col = lambda n: ca[n] if n in ca else 0.0
    flows.append(pd.DataFrame(dict(case=c, year=d.index, gdp_nominal=k.gdp_nominal, imports_M=k.M, exports_X=k.X, net_exports=k.X - k.M, import_payment_accrued=imp_all.accrued, import_payment_cash=imp_all.paid,
        import_unpaid=imp_all.accrued - imp_all.paid, row_claims_on_domestic=rowc, nfc_deposit=ca.dep_NFC, gov_deposit=ca.dep_GOV, row_deposit=col("dep_ROW"), nfc_cash_in=ca.cash_in_NFC, nfc_cash_out=ca.cash_out_NFC, bop_financed=ca.bop_ca_financed)))
chk("M1", "household import payment = ex-tax value when separated, = share x tax-inclusive purchases when not (all cases)", m1 <= TOL, f"max {m1:.1e}")
chk("M2", "import tax = rate x ex-tax value; domestic + import - refund = audited consumption tax", m2 <= TOL, f"max {m2:.1e}")
chk("M3", "household payments to suppliers and ROW = market consumption", m3 <= TOL, f"max {m3:.1e}")
chk("M3b", "no refund, credit never above total tax, no import tax line when not separated", neg == 0, f"{neg} violations")
chk("M4", "current-year payment ratio of import tax = that of domestic tax (no new priority)", nrate <= 1e-9, f"max ratio difference {nrate:.1e}")
chk("M6", "government current consumption-tax cash = sum of posted payments", m6 <= TOL, f"max {m6:.1e}")
chk("M7", "native import record = ledger recomputation", m7 <= TOL, f"max {m7:.1e}")
pd.concat(track).to_csv("Data/Import_Tax_Credit_Unpaid_M24i.csv", index=False, float_format="%.10g")
pd.concat(flows).to_csv("Data/External_Fund_Flow_M24i.csv", index=False, float_format="%.10g")
pd.concat([rd(c, "Tax_Settlement_Annual").query("kind=='TAX' and year>=2027").groupby("year")[["closing"]].sum().reindex(V[c].index).fillna(0.0).assign(case=c) for c in runs]).reset_index()[["case", "year", "closing"]].to_csv("Data/Tax_Receivable_M24i.csv", index=False, float_format="%.10g")
# import transactions of the new runs, all years (household import, tax lines)
tx = [rd(c, "Import_Transactions_Annual").assign(case=c) for c, v in new.items() if v["profile"] != "REGRESSION" and c != "I24RP"]
pd.concat(tx)[["case", "year", "payer", "payee", "item", "accrued", "paid", "unpaid"]].to_csv("Data/Import_Transactions_M24i.csv", index=False, float_format="%.9g")
f2 = 0.0; n2 = 0; over = []
for c in runs:
    k = rd(c, "Kernel_ON_Annual").set_index("year")
    if "F_Yexp_real" not in k: continue
    v_ = V[c].real_gdp_constant_price if "FIRM_DEMAND" in FB(c) else V[c].real_gdp_current
    for y in range(2029, 2056):
        e2 = abs(float(k.F_Yexp_real[y]) - float(v_[y - 1] * v_[y - 1] / v_[y - 2])); f2 = max(f2, e2); n2 += 1
        if e2 > TOL: over.append((c, y, e2))
print("F2 over 1e-8:", over[:20])
chk("F2", "firm expected real demand = last year's level x last growth (constant-base-price volume where connected)", f2 <= TOL and n2 > 0, f"max {f2:.2e}, over 1e-8: {len(over)}/{n2} case-years", "tolerance 1e-8 as pre-registered; level of the quantity is about 500 trn")

# ---- standing identities (new runs)
z = [0] * 5; bad = []; mit = 0; mre = 0
for c in new:
    cl = rd(c, "Claim_Roll"); z[0] = max(z[0], float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max()))
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]; z[1] = max(z[1], float((ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max()))
    gm = rd(c, "Government_Market"); z[2] = max(z[2], float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())); z[3] = max(z[3], float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    z[4] = max(z[4], float(rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max()))
    it = rd(c, "Iterations"); it = it[pd.to_numeric(it.year, errors="coerce").notna()]; la = it.groupby("year").tail(1); er = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max()); ni = int(it.groupby("year").iteration.max().max() + 1); ys = sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()); mit = max(mit, ni); mre = max(mre, er)
    if er > TOL or ni >= 1800 or ys != list(range(2026, 2056)): bad.append(c)
for i, d_, v_, t_ in zip("abcd", ("claim roll, no forced extinguishment", "cash conservation", "issue identity", "BOJ underwriting / reserves / BOP financing = 0"), z, (TOL, 1e-6, TOL, 0)): chk("I1" + i, f"{d_}, {len(new)} new runs", v_ <= t_, f"{v_:.1e}")
chk("I1e", "ROW deposit roll", z[4] < TOL, f"{z[4]:.1e}"); chk("I1f", "convergence 1e-8, iterations < 1800, 2026-2055", not bad, f"max residual {mre:.1e}, max iterations {mit}; bad {bad}")
w = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["id", "check", "status", "value", "note"]); w.writerows(out)
for r in out: print(r[2], r[0], r[3])
