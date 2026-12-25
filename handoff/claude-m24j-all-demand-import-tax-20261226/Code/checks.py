"""M24j checks and tracking tables.  checks.py RUNS   (from the delivery root; criteria in Logs/Expectations.md, fixed before the runs)."""
import csv, math, os, sys
import pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import n3_trace
R = sys.argv[1]; TOL = 1e-8; XTOL = 1e-6
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
new = {r["case"]: r for r in read("Config/Cases.csv")}; old = {r["case"]: r for r in read("Config/Reused_Cases.csv")}; ALL = {**old, **new}
SUP = {r["case"]: r for r in read("Config/Superseded_Cases.csv")}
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
    if v["profile"] in ("REGRESSION", "PRESERVE", "REPEAT", "ROUTES_STOP"):
        gid = dict(REGRESSION="G1_", PRESERVE="G5_", REPEAT="G3_", ROUTES_STOP="G6_")[v["profile"]] + c
        d, x, n = cmp(c, v["reference"]); ok = not d and not x and (v["profile"] != "REGRESSION" or n == 85)
        chk(gid, f"{c} = {v['reference']} (all CSVs byte identical)", ok, f"{n - len(d)}/{n} identical", f"differs {d} only-in-one {x}" if d or x else "")
runs = [c for c, v in ALL.items() if v["profile"] not in ("REGRESSION", "PRESERVE")]
SEP = lambda c: ALL[c]["imports"] == "1"
NP = lambda c: ALL[c]["npish"] == "1"
RT = lambda c: ALL[c]["routes"] == "TEST_UPPER_BOUND"
FB = lambda c: ALL[c]["feedback"].split(",")

def years(c):
    k = rd(c, "Kernel_ON_Annual"); return k[k.year >= 2027].set_index("year")

def volume(c):
    k = years(c); a = rd(c, "Tax_Audit_Annual").set_index("year").loc[k.index]
    C = k.HH_market_consumption; m = k.import_leak_share; pf = a.price_factor; g = k.gdp_nominal
    wedge = (1.0 if SEP(c) else 1 - m) * C * (1 - 1 / pf)
    npw = (1.0 if NP(c) else 1 - m) * k.C_npish * (1 - 1 / pf)
    z = lambda n: k[n].fillna(0.0) if n in k else 0.0
    comp = k.owner_service + C + k.C_npish + k.HH_housing_inv + k.I_firm + k.I_gg + k.I_npish + k.G_cash + k.G_noncash_cfc + k.X - k.M - z("cash_delivery_unpaid_domestic_orders")
    return pd.DataFrame(dict(price_factor=pf, deflator=k.defl, import_share=m, gdp_nominal=g, market_consumption_nominal=C, npish_consumption_nominal=k.C_npish,
        price_wedge_in_gdp=wedge, npish_wedge_in_gdp=npw, real_gdp_current=g / k.defl, real_gdp_constant_price=(g - wedge) / k.defl,
        real_gdp_constant_price_incl_npish=(g - wedge - npw) / k.defl, market_volume_constant_price=C / (k.defl * pf),
        owner_service=k.owner_service, HH_housing_inv=k.HH_housing_inv, I_firm=k.I_firm, I_gg=k.I_gg, I_npish=k.I_npish, G_cash=k.G_cash, G_noncash_cfc=k.G_noncash_cfc,
        X=k.X, M=k.M, net_exports=k.X - k.M, components_residual=g - comp), index=k.index)
V = {c: volume(c) for c in runs}
pd.concat([d.assign(case=c, policy=ALL[c]["policy"]) for c, d in V.items()]).reset_index().to_csv("Data/GDP_Composition_Annual_M24j.csv", index=False, float_format="%.10g")
res = max(float(d.components_residual.abs().max()) for d in V.values())
nat = 0.0
for c, v in new.items():
    if v["profile"] in ("REGRESSION", "PRESERVE"): continue
    a = rd(c, "Volume_Measure_Annual").set_index("year"); b = V[c]
    for col in ("real_gdp_current", "real_gdp_constant_price", "price_wedge_in_gdp"): nat = max(nat, float((a[col] - b[col]).abs().max()))
    nat = max(nat, float(a.gdp_components_residual.abs().max()))
chk("V4", "GDP components close; native constant-price record = recomputed", max(res, nat) <= TOL, f"components {res:.1e}, native {nat:.1e}")
b3 = 0.0
for c in runs:
    k = years(c); pf = V[c].price_factor; e = float(ALL[c]["eps"])
    b3 = max(b3, float((k.HH_C_desired - k.HH_native_target * pf ** (1 - e)).abs().max()), float((k.HH_market_consumption - k.HH_C_desired).max()), float((k.HH_C_financed - k.HH_fund).max()))
chk("B3", "desired = money target x factor^(1-eps); spent <= desired; financed <= fund; all cases", b3 <= 1e-9, f"max {b3:.1e}")

# ---- tax claims and recovery (same definitions as M24i)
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
                                 credit_demand_nfc=cr.demand_nfc.reindex(ca2.index).values, credit_approved_nfc=cr.approved_nfc.reindex(ca2.index).values)))
chk("R8", "tax register closes, nothing extinguished, = Claim_Roll, no double recovery, earlier years only", max(r8.values()) <= TOL and r8b, ", ".join(f"{k} {v:.1e}" for k, v in r8.items()))
chk("R9", "pro rata: within payer and origin year recovery is proportional to the open balance", r9 <= 1e-8, f"max {r9:.1e}")
chk("R10", "no payer with old claims keeps free deposits above 1e-6 at year end", not r10, f"{len(r10)} case-years")
pd.concat(recs).to_csv("Data/Recovery_By_Creditor_M24j.csv", index=False, float_format="%.10g")
pd.concat(nfc).to_csv("Data/NFC_Liquidity_Trace_M24j.csv", index=False, float_format="%.10g")

# ---- N3 replay
tr = []
for c, v in ALL.items():
    if v["policy"] == "N3" and v["profile"] not in ("REGRESSION", "PRESERVE"): tr += n3_trace.replay(P(c), c, "N3_INCOME" in FB(c))
T = pd.DataFrame(tr); T.to_csv("Data/N3_Review_Trace_M24j.csv", index=False, float_format="%.10g")
chk("N1", "independent replay of the N3 review = engine decision and rate", bool(T.replay_matches.all()), f"{int(T.replay_matches.sum())}/{len(T)}")

# ---- routes: every import-content payment, by sector
shares = {r["route"]: float(r["taxable_goods_share"]) for r in read("Config/Import_Routes_TEST_UPPER_BOUND.csv") if r["taxable_goods_share"]}
credit_class = {r["route"]: r["credit_class"] for r in read("Config/Import_Routes.csv")}
def route_of(payer, item):
    if item == "consumption_incl_vat_import_content": return "HH_CONSUMPTION"
    if item == "consumption_import_content": return "NPISH_CONSUMPTION"
    if item == "capex_purchase_import_content": return payer + "_CAPEX"
    if item == "gov_supplies_via_producer_aggregate_import_content": return "GOV_SUPPLIES"
    if item == "import_content_of_exports": return "EXPORT_CONTENT"
    if item == "ss_inkind_market_purchases_import_content": return "SS_INKIND_MARKET"
    if item == "ss_inkind_nonmarket_provision_via_producer_aggregate_import_content": return "SS_INKIND_NONMARKET"
    return "UNMAPPED:" + payer + ":" + item
def _r0(c):
    k = years(c); L = rd(c, "ledger"); q = L[(L.payer == "NPISH") & (L["item"] == "consumption_import_content")].groupby("year").accrued.sum().reindex(k.index)
    return (k.C_npish - q / k.import_leak_share) / k.G_noncash_cfc
_q = pd.concat([_r0("K24R" + x) for x in "QFN"]); r0 = float(_q.mean())
chk("M0", "NPISH non-cash CFC / government CFC is one constant in the current-booking runs (identifies NPISH order amount)", float((_q - r0).abs().max()) <= 1e-12, f"r0 {r0:.12f}, spread {float((_q - r0).abs().max()):.1e}", "post-hoc definition")
m1 = m2 = m3 = m6 = m7 = m8 = m9 = 0.0; neg = 0; nrate = 0.0; unmapped = set(); routes = []; track = []; flows = []; indirect = []
for c in runs:
    L = rd(c, "ledger"); L = L[L.year >= 2027]; d = V[c]; k = years(c); pt = rd(c, "Policy_Tax").set_index("year").loc[d.index]
    s_ = lambda f: L[f].groupby("year")[["accrued", "paid"]].sum().reindex(d.index).fillna(0.0)
    hhrow = s_((L.payer == "HH") & (L["item"] == "consumption_incl_vat_import_content"))
    hhnfc = s_((L.payer == "HH") & (L.payee != "ROW") & L["item"].isin(["consumption_incl_vat", "patient_charge_within_consumption"]))
    nprow = s_((L.payer == "NPISH") & (L["item"] == "consumption_import_content")); npnfc = s_((L.payer == "NPISH") & (L["item"] == "consumption"))
    it_ = s_(L["item"] == "import_consumption_tax"); dom = s_(L["item"] == "consumption_tax"); ref = s_(L["item"] == "consumption_tax_refund")
    imp = L[(L.payee == "ROW") & L["item"].str.contains("import_content")]
    C = d.market_consumption_nominal; pf = d.price_factor; mm = d.import_share; npw = d.npish_consumption_nominal * (1 - 1 / pf)
    N = C * 0.0 + k.C_npish - r0 * k.G_noncash_cfc
    m1 = max(m1, float((hhrow.accrued - mm * C / (pf if SEP(c) else 1.0)).abs().max()))
    m3 = max(m3, float((hhrow.accrued + hhnfc.accrued - C).abs().max()))
    m8 = max(m8, float((nprow.accrued - mm * (N - (npw if NP(c) else 0.0))).abs().max()))
    impsum = imp.groupby("year").accrued.sum().reindex(d.index).fillna(0.0); m9 = max(m9, float((impsum - d.M).abs().max()))
    a = rd(c, "Tax_Audit_Annual").set_index("year").loc[d.index]
    total = it_.accrued + dom.accrued - ref.accrued; m2 = max(m2, float((total - a.accrued).abs().max()))
    basket = (1 + 0.75 * 0.10 + 0.25 * 0.08) * pf - 1
    paid_ratio = (it_.paid / it_.accrued.where(it_.accrued > 0)).fillna(1.0)
    rg = imp.assign(route=[route_of(p, i) for p, i in zip(imp.payer, imp["item"])]).groupby(["route", "year"])[["accrued", "paid"]].sum()
    rvals = {}
    for rt in rg.index.get_level_values(0).unique():
        if rt.startswith("UNMAPPED"): unmapped.add(rt); continue
        x = rg.loc[rt].reindex(d.index).fillna(0.0); rvals[rt] = x
        price_linked = rt in ("HH_CONSUMPTION", "NPISH_CONSUMPTION")
        separated = SEP(c) and (rt == "HH_CONSUMPTION" or (rt == "NPISH_CONSUMPTION" and NP(c)))
        wedge_full = C * (1 - 1 / pf) if rt == "HH_CONSUMPTION" else npw
        wedge_paid = (0.0 * pf) if separated or not price_linked else mm * wedge_full
        if separated: tax = basket * x.accrued; status = "NATIVE_SEPARATED"
        elif RT(c) and rt in shares: tax = pt.rate_standard * shares[rt] * x.accrued; status = "NATIVE_TEST_UPPER_BOUND"
        else: tax = 0.0 * pf; status = "NOT_POSTED_HH_ONLY_SCOPE" if price_linked else "STOP_SHARE_UNIDENTIFIED" if credit_class.get(rt) == "SUPPLIER_CREDITABLE" else "STOP_IMPORTER_AND_USE_UNIDENTIFIED"
        bound = 0.0 * pf if separated else pt.rate_standard * x.accrued
        routes.append(pd.DataFrame(dict(case=c, policy=ALL[c]["policy"], year=d.index, route=rt,
            credit_class="SUPPLIER_CREDITABLE" if price_linked else credit_class.get(rt, ""), price_linked=int(price_linked), status=status,
            foreign_payment_accrued=x.accrued, foreign_payment_paid=x.paid, foreign_payment_unpaid=x.accrued - x.paid, tax_wedge_in_foreign_payment=wedge_paid,
            import_tax_posted=tax, input_credit=tax, import_tax_paid=tax * paid_ratio, import_tax_unpaid=tax * (1 - paid_ratio), unposted_upper_bound_tax=bound if status.startswith(("STOP", "NOT_POSTED")) else 0.0 * pf)))
    expect = 0.0 * pf
    if SEP(c): expect = basket * mm * C / pf
    if NP(c): expect = expect + basket * mm * (N - npw)
    if RT(c): expect = expect + sum(pt.rate_standard * shares[rt] * rvals[rt].accrued for rt in shares)
    m2 = max(m2, float((it_.accrued - expect).abs().max()))
    if SEP(c):
        neg += int((ref.accrued > 1e-12).sum()) + int((it_.accrued - total > 1e-9).sum())
        both = (dom.accrued > 1e-9) & (it_.accrued > 1e-9); nrate = max(nrate, float((dom.paid[both] / dom.accrued[both] - it_.paid[both] / it_.accrued[both]).abs().max()))
    else: neg += int((it_.accrued.abs() > 0).sum())
    m6 = max(m6, float((it_.paid + dom.paid - ref.paid - a.cash).abs().max()))
    if c in new:
        T_ = rd(c, "Import_Tax_Annual").set_index("year").loc[d.index]
        m7 = max(m7, float((T_.foreign_payment_household - hhrow.accrued).abs().max()), float((T_.consumption_tax_total - total).abs().max()), float((T_.import_tax_assessed - it_.accrued).abs().max()),
                 float((T_.foreign_payment_all_imports - impsum).abs().max()))
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()].set_index("year").loc[d.index]
    cl = rd(c, "Claim_Roll"); rowc = cl[cl.holder == "ROW"].groupby("year").close.sum().reindex(d.index).fillna(0.0)
    col = lambda n: ca[n] if n in ca else 0.0
    track.append(pd.DataFrame(dict(case=c, policy=ALL[c]["policy"], year=d.index, price_factor=pf, import_tax_accrued=it_.accrued, import_tax_paid=it_.paid, import_tax_unpaid=it_.accrued - it_.paid,
        input_credit=it_.accrued - ref.accrued, refund=ref.accrued, domestic_tax_accrued=dom.accrued, domestic_tax_paid=dom.paid, domestic_tax_unpaid=dom.accrued - dom.paid, consumption_tax_total=total,
        consumption_tax_cash=it_.paid + dom.paid - ref.paid)))
    flows.append(pd.DataFrame(dict(case=c, policy=ALL[c]["policy"], year=d.index, gdp_nominal=k.gdp_nominal, imports_M=k.M, exports_X=k.X, net_exports=k.X - k.M, import_payment_cash=imp.groupby("year").paid.sum().reindex(d.index).fillna(0.0),
        row_claims_on_domestic=rowc, nfc_deposit=ca.dep_NFC, gov_deposit=ca.dep_GOV, hh_deposit=col("dep_HH"), npish_deposit=col("dep_NPISH"), row_deposit=col("dep_ROW"),
        nfc_cash_in=ca.cash_in_NFC, nfc_cash_out=ca.cash_out_NFC, npish_cash_in=col("cash_in_NPISH"), npish_cash_out=col("cash_out_NPISH"), bop_financed=ca.bop_ca_financed)))
    wedge = C * (1 - 1 / pf) + npw; sh = wedge / k.gdp_nominal
    indirect.append(pd.DataFrame(dict(case=c, policy=ALL[c]["policy"], year=d.index, consumption_tax_wedge_in_gdp=wedge, export_receipts_from_wedge=k.X * sh, export_import_content_from_wedge=mm * k.X * sh,
        npish_investment_import_from_wedge=mm * k.I_npish * sh, export_to_gdp=k.X / k.gdp_nominal)))
chk("M1", "household import payment = ex-tax value when separated, share x tax-inclusive purchases when not", m1 <= TOL, f"max {m1:.1e}")
chk("M8", "NPISH import payment = share x (cash order amount - tax wedge) when separated, share x cash order amount when not (post-hoc formula M8')", m8 <= TOL, f"max {m8:.1e}")
chk("M9", "GDP imports = sum of all import-content payments in the ledger (all cases)", m9 <= TOL, f"max {m9:.1e}")
chk("M2", "import tax = HH + NPISH + route formula; domestic + import - refund = audited consumption tax", m2 <= TOL, f"max {m2:.1e}")
chk("M3", "household payments to suppliers and ROW = market consumption", m3 <= TOL, f"max {m3:.1e}")
chk("M3b", "no refund, credit never above total tax, no import tax line when not separated", neg == 0, f"{neg} violations")
chk("M4", "current-year payment ratio of import tax = that of domestic tax", nrate <= 1e-9, f"max ratio difference {nrate:.1e}")
chk("M6", "government current consumption-tax cash = sum of posted payments", m6 <= TOL, f"max {m6:.1e}")
chk("M7", "native import record = ledger recomputation", m7 <= TOL, f"max {m7:.1e}")
chk("M10", "every import-content ledger line belongs to a registered route", not unmapped, f"unmapped {sorted(unmapped)}")
pd.concat(routes).to_csv("Data/Import_Routes_Annual_M24j.csv", index=False, float_format="%.8g")
pd.concat(track).to_csv("Data/Import_Tax_Credit_Unpaid_M24j.csv", index=False, float_format="%.10g")
pd.concat(flows).to_csv("Data/External_Fund_Flow_M24j.csv", index=False, float_format="%.10g")
pd.concat(indirect).to_csv("Data/Indirect_Wedge_Diagnostic_M24j.csv", index=False, float_format="%.10g")
pd.concat([rd(c, "Tax_Settlement_Annual").query("kind=='TAX' and year>=2027").groupby("year")[["closing"]].sum().reindex(V[c].index).fillna(0.0).assign(case=c) for c in runs]).reset_index()[["case", "year", "closing"]].to_csv("Data/Tax_Receivable_M24j.csv", index=False, float_format="%.10g")

# ---- F2: firm expected demand, with the engine's own input
f2 = 0.0; n2 = 0; old_over = 0; old_max = 0.0; f2rows = []
for c in runs:
    k = rd(c, "Kernel_ON_Annual").set_index("year")
    if "F_Yexp_real" not in k: continue
    conn = "FIRM_DEMAND" in FB(c); v_old = V[c].real_gdp_constant_price if conn else V[c].real_gdp_current
    v_new = v_old if not conn else (k.cash_delivery_gdp_expenditure.loc[V[c].index] - V[c].price_wedge_in_gdp) / V[c].deflator
    for y in range(2029, 2056):
        e_new = abs(float(k.F_Yexp_real[y]) - float(v_new[y - 1] ** 2 / v_new[y - 2])); e_old = abs(float(k.F_Yexp_real[y]) - float(v_old[y - 1] ** 2 / v_old[y - 2]))
        f2 = max(f2, e_new); n2 += 1; old_max = max(old_max, e_old); old_over += e_old > TOL
        if e_old > TOL: f2rows.append(dict(case=c, year=y, connected=int(conn), residual_recorded_gdp=e_old, residual_engine_input=e_new))
chk("F2", "firm expected real demand = last year's level x last growth, using the input the engine used", f2 <= TOL and n2 > 0, f"max {f2:.2e}, {n2} case-years", "tolerance 1e-8 unchanged")
for c, v in SUP.items():   # diagnosis rows for the superseded runs (M24i record kept)
    k = rd(c, "Kernel_ON_Annual").set_index("year")
    if "F_Yexp_real" not in k or "FIRM_DEMAND" not in v["feedback"]: continue
    d = volume(c) if c in ALL else None
    if d is None:
        ALL[c] = v; d = volume(c); del ALL[c]
    vn = (k.cash_delivery_gdp_expenditure.loc[d.index] - d.price_wedge_in_gdp) / d.deflator
    for y in range(2029, 2056):
        e_new = abs(float(k.F_Yexp_real[y]) - float(vn[y - 1] ** 2 / vn[y - 2])); e_old = abs(float(k.F_Yexp_real[y]) - float(d.real_gdp_constant_price[y - 1] ** 2 / d.real_gdp_constant_price[y - 2]))
        if e_old > TOL: f2rows.append(dict(case=c, year=y, connected=1, residual_recorded_gdp=e_old, residual_engine_input=e_new))
pd.DataFrame(f2rows, columns=["case", "year", "connected", "residual_recorded_gdp", "residual_engine_input"]).to_csv("Data/F2_Diagnosis_M24j.csv", index=False, float_format="%.6e")
print(f"F2 M24i formula (recorded GDP): max {old_max:.2e}, over 1e-8 {old_over}/{n2}")

# ---- T1: supplier-stage gross route tax changes no total
t1 = {}
for a, b in [("K24T" + k, "K24I" + k) for k in "QFN"] + [("K24TA" + k, "K24AB" + k) for k in "QFN"]:
    w = 0.0
    for col in ("gdp_nominal", "real_gdp_constant_price", "M", "net_exports"): w = max(w, float((V[a][col] - V[b][col]).abs().max()))
    for c_ in ("gg_debt",): w = max(w, float((years(a)[c_] - years(b)[c_]).abs().max()))
    for f_, cols in (("Cash_Annual", ["dep_GOV", "dep_NFC", "dep_ROW"]),):
        x, y = rd(a, f_), rd(b, f_); x = x[pd.to_numeric(x.year, errors="coerce").notna()].set_index("year"); y = y[pd.to_numeric(y.year, errors="coerce").notna()].set_index("year")
        for c_ in cols:
            if c_ in x: w = max(w, float((x[c_] - y[c_]).abs().max()))
    ta, tb = rd(a, "Tax_Audit_Annual").set_index("year"), rd(b, "Tax_Audit_Annual").set_index("year")
    w = max(w, float((ta.accrued - tb.accrued).abs().max()), float((ta.cash - tb.cash).abs().max()))
    t1[a] = w
chk("T1", "route test shares: GDP, imports, consumption tax, debt, deposits unchanged within 1e-6 each year", max(t1.values()) <= XTOL, ", ".join(f"{k} {v:.1e}" for k, v in t1.items()))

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
# ---- the first-pass (uncorrected) separated runs, same M9 definition: preserved FAIL
pre = {}
for c, v in SUP.items():
    if v["imports"] != "1": continue
    L = rd(c, "ledger"); L = L[L.year >= 2027]; k = years(c)
    q = L[(L.payee == "ROW") & L["item"].str.contains("import_content")].groupby("year").accrued.sum().reindex(k.index).fillna(0.0)
    pre[c] = float((q - k.M).abs().max())
chk("M9_pre", f"GDP imports = ledger import payments, superseded runs without the correction ({len(pre)} runs)", max(pre.values()) <= TOL, f"max {max(pre.values()):.1e}; over {sum(v > TOL for v in pre.values())}/{len(pre)}", "M24i-inherited definition; kept as FAIL")
pd.DataFrame(sorted(pre.items()), columns=["case", "max_abs_M_minus_ledger"]).to_csv("Data/M_Mismatch_Superseded_M24j.csv", index=False, float_format="%.8g")
w = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["id", "check", "status", "value", "note"]); w.writerows(out)
for r in out: print(r[2], r[0], r[3])
