"""M24r tables.  analyze.py RUNS   (from the delivery root).  Python -I -B.  Trillion yen, nominal unless stated."""
import csv, os, sys
import pandas as pd
R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = [v for v in csv.DictReader(open("Config/Cases.csv", encoding="utf-8")) if v["profile"] != "REGRESSION"]
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
has = lambda c, f: os.path.exists(f"{R}/X_{c}/{f}.csv")
def save(t, name): t.to_csv(f"Data/{name}_M24r.csv", index=False, float_format="%.17g"); print(name, len(t))
S = ("PEN", "MED", "LTC", "OTH"); NAMES = ["SS_" + s for s in S]
PREM = ("household_contributions", "government_employer", "enterprise_employer")
BEN = ("cash_benefits", "in_kind", "other_payments", "administration")
track, gov, trans, ann = [], [], [], []
for v in CASES:
    c = v["case"]; head = dict(case=c, policy=v["policy"])
    s = rd(c, "Public_SS_Annual"); s = s[s.scheme != "UNID"].fillna(0.0)
    col = lambda x, n: x[n] if n in x else pd.Series(0.0, index=x.index)
    q = rd(c, "Pension_Draw_Annual").set_index("year") if has(c, "Pension_Draw_Annual") else None
    for k in S:
        x = s[s.scheme == k].set_index("year").sort_index()
        t = pd.DataFrame(dict(**head, scheme=k, year=x.index), index=x.index)
        t["deposit_open"] = x.deposit_open
        for name, keys in (("premium", PREM), ("state_burden", ("government_transfers",)), ("investment_income", ("investment_income",))):
            acc = sum(col(x, a + "_accrued") for a in keys); paid = sum(col(x, a + "_paid") for a in keys); old = sum(col(x, a + "_old_paid") for a in keys)
            t[name + "_accrued"] = acc; t[name + "_paid_current"] = paid; t[name + "_unpaid_new"] = acc - paid
            t[name + "_recovered"] = old; t[name + "_receivable_close"] = (acc - paid - old).cumsum()
        acc = sum(col(x, a + "_accrued") for a in BEN); paid = sum(col(x, a + "_paid") for a in BEN); old = sum(col(x, a + "_old_paid") for a in BEN)
        t["benefit_accrued"] = acc; t["cash_benefit_accrued"] = x.cash_benefits_accrued; t["inkind_accrued"] = x.in_kind_accrued
        t["benefit_paid_current"] = paid; t["benefit_unpaid_new"] = x.new_unpaid; t["benefit_arrears_repaid"] = x.old_repaid; t["benefit_payable_close"] = x.unpaid_close
        t["asset_sale_cash"] = x.financing_existing; t["cash_received"] = x.cash_received; t["cash_paid"] = x.cash_paid; t["deposit_close"] = x.deposit_close
        t["identified_reserve"] = x.identified_reserve
        t["pension_pool_close"] = q.pool_close.reindex(x.index) if (k == "PEN" and q is not None) else None
        t["cash_identity_residual"] = x.deposit_close - x.deposit_open - x.cash_received - x.financing_existing + x.cash_paid
        t["payable_identity_residual"] = x.unpaid_close - x.unpaid_open - x.new_unpaid + x.old_repaid
        t["economic_balance_accrual"] = t.premium_accrued + t.state_burden_accrued + t.investment_income_accrued - t.benefit_accrued
        track.append(t.reset_index(drop=True))
    k = rd(c, "Kernel_ON_Annual").set_index("year").reindex(Y); vm = rd(c, "Volume_Measure_Annual").set_index("year").reindex(Y)
    m = rd(c, "Government_Market").set_index("year").reindex(Y); g = rd(c, "Native_Government_Scopes")
    sc = lambda n: g[g.scope == n].set_index("year").reindex(Y)
    cen, loc, ssf = sc("CENTRAL"), sc("LOCAL"), sc("SOCIAL_SECURITY")
    n = rd(c, "Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year").reindex(Y)
    L = rd(c, "ledger"); L = L[L.year >= 2027]; L = L.assign(unpaid=L.accrued - L.paid)
    by = lambda d, f="accrued": d.groupby("year")[f].sum().reindex(Y).fillna(0.0)
    G = L[L.payer == "GOV"]; burden = L[(L.item == "gov_to_ss_transfer") & L.payee.isin(NAMES)]
    ssp = s[s.year >= 2027].groupby("year").unpaid_close.sum().reindex(Y)
    gov.append(pd.DataFrame(dict(**head, year=Y, gov_general_payables_close=pool.payables_close, gov_new_unpaid_all=by(G, "unpaid"),
        gov_new_unpaid_to_social_funds=by(G[G.payee.isin(NAMES)], "unpaid"), state_burden_accrued=by(burden), state_burden_paid_current=by(burden, "paid"),
        social_funds_payables_close=ssp, gov_plus_funds_payables_close=pool.payables_close + ssp, central_local_debt_close=cen.debt_close + loc.debt_close,
        new_bonds=cen.net_issuance, bond_frame=m.frame, bond_above_frame=m.above_frame, bond_unabsorbed=m.unabsorbed,
        central_balance=cen.balance, local_balance=loc.balance, funds_balance=ssf.balance), index=Y))
    cash_ben = L[L.payer.isin(NAMES) & (L["item"] == "ss_cash_benefits")]; hhp = L[(L.payer == "HH") & L.payee.isin(NAMES)]
    bs = rd(c, "Balance_Sheets"); dep = lambda sec: bs[(bs.sector == sec) & (bs.instrument == "DEP")].set_index("year").close_asset.reindex(Y)
    so = L[L.payer.isin(NAMES)]; mk = so[so["item"].str.startswith("ss_inkind_market")]; nm = so[so["item"].str.startswith("ss_inkind_nonmarket")]
    rep = rd(c, "repayments"); rep = rep[(rep.year >= 2027) & rep.payer.isin(NAMES) & (rep["item"] == "ss_cash_benefits")]
    trans.append(pd.DataFrame(dict(**head, year=Y, nominal_gdp=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price,
        wage_accrued=by(L[(L.payee == "HH") & L["item"].isin(["wage", "government_cash_wage"])]), employer_contribution_accrued=by(L[(L["item"] == "employer_contribution") & L.payee.isin(NAMES)]), household_contribution_paid=by(hhp, "paid"),
        cash_benefit_accrued=by(cash_ben), cash_benefit_paid_current=by(cash_ben, "paid"), cash_benefit_arrears_received=rep.groupby("year").paid.sum().reindex(Y).fillna(0.0),
        household_disposable_income=k.HH_disposable, household_consumption=k.HH_consumption, household_deposit=k.DEP_HH,
        business_investment=k.I_firm, nfc_deposit=dep("NFC"),
        ss_inkind_market_accrued=by(mk), ss_inkind_nonmarket_accrued=by(nm), ledger_cash_share=by(cash_ben) / (by(cash_ben) + by(mk) + by(nm))), index=Y))
    if has(c, "SS_Finance_Annual"):
        a = rd(c, "SS_Finance_Annual"); a.insert(0, "case", c); a.insert(1, "policy", v["policy"]); ann.append(a)
T = pd.concat(track); Gv = pd.concat(gov); H = pd.concat(trans)
save(T, "Scheme_Annual_Tracking"); save(Gv, "Gov_Versus_Funds_Shortfall"); save(H, "Household_Firm_Transmission"); save(pd.concat(ann), "SS_Connection_Annual")
C = []
for v in CASES:
    c = v["case"]; t = T[(T.case == c) & (T.year >= 2027)]; g = Gv[Gv.case == c].set_index("year"); h = H[H.case == c].set_index("year")
    r = dict(case=c, policy=v["policy"])
    for f in ("nominal_gdp", "real_gdp", "household_disposable_income", "household_consumption", "household_contribution_paid", "cash_benefit_paid_current", "business_investment"):
        r[f + "_sum_2027_2055"] = h[f].sum()
    for f in ("new_bonds", "state_burden_accrued"): r[f + "_sum_2027_2055"] = g[f].sum()
    for f in ("gov_general_payables_close", "social_funds_payables_close", "gov_plus_funds_payables_close", "central_local_debt_close"): r[f + "_2055"] = g[f].loc[2055]
    for k in S:
        x = t[t.scheme == k].set_index("year")
        r[f"payable_{k}_2055"] = x.benefit_payable_close.loc[2055]; r[f"deposit_{k}_2055"] = x.deposit_close.loc[2055]
        r[f"benefit_{k}_sum"] = x.benefit_accrued.sum(); r[f"premium_{k}_sum"] = x.premium_accrued.sum(); r[f"state_{k}_sum"] = x.state_burden_accrued.sum()
        first = x.index[x.benefit_unpaid_new > 1e-8]; r[f"first_unpaid_year_{k}"] = int(first[0]) if len(first) else 0
    C.append(r)
C = pd.DataFrame(C); save(C, "Comparison_Cumulative")
pairs = []
for k in "QFN":
    pairs += [(f"pension_draw_{k}", "HPD" + k, "PBX" + k), (f"benefit_link_{k}", "SBL" + k, "HPD" + k), (f"state_link_{k}", "SSL" + k, "HPD" + k), (f"premium_revision_{k}", "SPB" + k, "HPD" + k),
              (f"integrated_{k}", "SIN" + k, "HPD" + k), (f"no_frame_{k}", "SCP" + k, "HPD" + k), (f"integrated_no_frame_{k}", "SCI" + k, "SCP" + k)]
pairs.append(("nonmarket_admin_F", "SNMF", "HPDF"))
D = []
for name, a, b in pairs:
    x, y = C[C.case == a].iloc[0], C[C.case == b].iloc[0]
    D.append(dict(contribution=name, case=a, minus=b, **{f: x[f] - y[f] for f in C.columns[2:] if not f.startswith("first_")}))
for k in "QFN":   # interaction = integrated minus the sum of the three single effects
    d = {r["contribution"]: r for r in D}
    D.append(dict(contribution=f"interaction_{k}", case="SIN" + k, minus="singles", **{f: d[f"integrated_{k}"][f] - d[f"benefit_link_{k}"][f] - d[f"state_link_{k}"][f] - d[f"premium_revision_{k}"][f] for f in C.columns[2:] if not f.startswith("first_")}))
save(pd.DataFrame(D), "Contribution_Decomposition")
# why scheme payables remain: payable = accrual gap + uncollected premium / public share / investment income - asset sales + change in deposit (all cumulative from 2026)
W = []
for (c, k), x in T.groupby(["case", "scheme"], sort=False):
    x = x.sort_values("year")
    r = dict(case=c, policy=x.policy.iloc[0], scheme=k, benefit_payable_2055=x.benefit_payable_close.iloc[-1],
             accrual_gap=-x.economic_balance_accrual.sum(), premium_receivable=x.premium_receivable_close.iloc[-1], state_burden_receivable=x.state_burden_receivable_close.iloc[-1],
             investment_income_receivable=x.investment_income_receivable_close.iloc[-1], less_asset_sales=-x.asset_sale_cash.sum(), deposit_change=x.deposit_close.iloc[-1] - x.deposit_open.iloc[0])
    r["residual"] = r["benefit_payable_2055"] - sum(r[n] for n in ("accrual_gap", "premium_receivable", "state_burden_receivable", "investment_income_receivable", "less_asset_sales", "deposit_change"))
    W.append(r)
save(pd.DataFrame(W), "Scheme_Payable_Decomposition")
