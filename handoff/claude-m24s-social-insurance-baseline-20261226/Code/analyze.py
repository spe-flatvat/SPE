"""M24s tables.  analyze.py RUNS   (from the delivery root).  Python -I -B.  Trillion yen, nominal unless stated."""
import csv, os, sys
import pandas as pd
R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = [v for v in csv.DictReader(open("Config/Cases.csv", encoding="utf-8")) if v["profile"] != "REGRESSION"]
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
has = lambda c, f: os.path.exists(f"{R}/X_{c}/{f}.csv")
def save(t, name): t.to_csv(f"Data/{name}_M24s.csv", index=False, float_format="%.17g"); print(name, len(t))
S = ("PEN", "MED", "LTC", "OTH"); NAMES = ["SS_" + s for s in S]
PREM = ("household_contributions", "government_employer", "enterprise_employer")
BEN = ("cash_benefits", "in_kind", "other_payments", "administration")
UNIDENTIFIED_ASSET = 121.3303
track, gov, trans, comp, unal = [], [], [], [], []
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
        acc = sum(col(x, a + "_accrued") for a in BEN); paid = sum(col(x, a + "_paid") for a in BEN)
        t["benefit_accrued"] = acc; t["cash_benefit_accrued"] = col(x, "cash_benefits_accrued"); t["inkind_accrued"] = col(x, "in_kind_accrued")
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
    G = L[L.payer == "GOV"]; burden = L[(L["item"] == "gov_to_ss_transfer") & L.payee.isin(NAMES)]
    ssp = s[s.year >= 2027].groupby("year").unpaid_close.sum().reindex(Y)
    dep_ss = s[s.year >= 2027].groupby("year").deposit_close.sum().reindex(Y)
    gov.append(pd.DataFrame(dict(**head, year=Y, gov_general_payables_close=pool.payables_close, gov_new_unpaid_all=by(G, "unpaid"),
        gov_new_unpaid_to_social_funds=by(G[G.payee.isin(NAMES)], "unpaid"), state_burden_accrued=by(burden), state_burden_paid_current=by(burden, "paid"),
        social_funds_payables_close=ssp, gov_plus_funds_payables_close=pool.payables_close + ssp, central_local_debt_close=cen.debt_close + loc.debt_close,
        new_bonds=cen.net_issuance, bond_frame=m.frame, bond_above_frame=m.above_frame, bond_unabsorbed=m.unabsorbed,
        central_balance=cen.balance, local_balance=loc.balance, funds_balance=ssf.balance,
        funds_primary_revenue=ssf.primary_revenue, funds_primary_expenditure=ssf.primary_expenditure, funds_transfer_out=ssf.transfer_out_accrued), index=Y))
    so = L[L.payer.isin(NAMES) & (L["item"] != "gg_interest_paid")]; si = L[L.payee.isin(NAMES)]
    cash_ben = so[so["item"] == "ss_cash_benefits"]; mk = so[so["item"].str.startswith("ss_inkind_market")]; nm = so[so["item"].str.startswith("ss_inkind_nonmarket")]
    hhp = si[(si.payer == "HH") & (si["item"] == "household_contribution")]; emp = si[si["item"] == "employer_contribution"]
    q_pool = q.pool_close.reindex(Y) if q is not None else pd.Series(260.0757 * 0.2691, index=Y)
    reserve_identified = s[s.year >= 2027].groupby("year").identified_reserve.sum().reindex(Y)
    bs = rd(c, "Balance_Sheets"); dep = lambda sec: bs[(bs.sector == sec) & (bs.instrument == "DEP")].set_index("year").close_asset.reindex(Y)
    trans.append(pd.DataFrame(dict(**head, year=Y, real_gdp=vm.real_gdp_constant_price, nominal_gdp=k.gdp_nominal, household_consumption=k.HH_consumption,
        household_disposable_income=k.HH_disposable, household_deposit=k.DEP_HH, business_investment=k.I_firm, nfc_deposit=dep("NFC"),
        premium_household=by(hhp), premium_employer=by(emp), public_funding=by(burden),
        benefit_cash=by(cash_ben), benefit_market_inkind=by(mk), fund_operations_or_nonmarket=by(nm), benefit_total=by(so),
        social_funds_new_unpaid=s[s.year >= 2027].groupby("year").new_unpaid.sum().reindex(Y), social_funds_payables_close=ssp,
        gov_general_payables_close=pool.payables_close, central_local_debt_close=cen.debt_close + loc.debt_close,
        social_funds_deposits_close=dep_ss, pension_domestic_bond_pool_close=q_pool, identified_reserve_register=reserve_identified,
        unidentified_reserve_not_saleable=UNIDENTIFIED_ASSET), index=Y))
    for y in (2027, 2040, 2055):
        x = L[(L.year == y) & L.payer.isin(NAMES)]
        for (p, item), z in x.groupby(["payer", "item"]):
            comp.append(dict(**head, year=y, scheme=p[3:], item=item, accrued=z.accrued.sum()))
    u = rd(c, "SS_Unallocated"); u = u[u.originating_sector == "SS"]
    for _, r in u[u.year.isin([2027, 2040, 2055])].iterrows():
        unal.append(dict(**head, year=int(r.year), originating_item=r.originating_item, amount=r.identified))
T = pd.concat(track); Gv = pd.concat(gov); H = pd.concat(trans)
save(T, "Scheme_Annual_Tracking"); save(Gv, "Gov_Versus_Funds_Balance"); save(H, "Annual_Comparison")
save(pd.DataFrame(comp), "Ledger_Composition"); save(pd.DataFrame(unal), "Nonmarket_Above_Identified")
C = []
for v in CASES:
    c = v["case"]; t = T[(T.case == c) & (T.year >= 2027)]; g = Gv[Gv.case == c].set_index("year"); h = H[H.case == c].set_index("year")
    r = dict(case=c, policy=v["policy"])
    for f in ("real_gdp", "nominal_gdp", "household_consumption", "household_disposable_income", "premium_household", "premium_employer", "public_funding", "benefit_total", "social_funds_new_unpaid", "business_investment"):
        r[f + "_sum_2027_2055"] = h[f].sum()
    r["new_bonds_sum_2027_2055"] = g.new_bonds.sum()
    for f in ("gov_general_payables_close", "social_funds_payables_close", "gov_plus_funds_payables_close", "central_local_debt_close"): r[f + "_2055"] = g[f].loc[2055]
    r["social_funds_deposits_close_2055"] = h.social_funds_deposits_close.loc[2055]
    r["social_funds_new_unpaid_2027"] = h.social_funds_new_unpaid.loc[2027]
    for k in S:
        x = t[t.scheme == k].set_index("year")
        r[f"payable_{k}_2055"] = x.benefit_payable_close.loc[2055]; r[f"deposit_{k}_2055"] = x.deposit_close.loc[2055]; r[f"new_unpaid_{k}_2027"] = x.benefit_unpaid_new.loc[2027]
        first = x.index[x.benefit_unpaid_new > 1e-8]; r[f"first_unpaid_year_{k}"] = int(first[0]) if len(first) else 0
    C.append(r)
C = pd.DataFrame(C); save(C, "Comparison_Cumulative")
keys = [f for f in C.columns[2:] if not f.startswith("first_")]
D = []
for k in "QFN":
    pairs = [(f"A_composition_{k}", "SA" + k, "HPD" + k), (f"B_coverage_{k}", "SB" + k, "HPD" + k), (f"C_transfer_{k}", "SC" + k, "HPD" + k), (f"D_same_basis_{k}", "SD" + k, "HPD" + k),
             (f"ABC_connections_{k}", "SX" + k, "HPD" + k), (f"ABCD_integrated_{k}", "SI" + k, "HPD" + k), (f"ABCD_minus_ABC_{k}", "SI" + k, "SX" + k),
             (f"integrated_minus_diagnostic_baseline_{k}", "SI" + k, "SBL" + k), (f"residual_to_OTH_sensitivity_{k}", "SR" + k, "SI" + k), (f"pension_draw_old_{k}", "HPD" + k, "PBX" + k)]
    for name, a, b in pairs:
        x, y = C[C.case == a].iloc[0], C[C.case == b].iloc[0]
        D.append(dict(contribution=name, case=a, minus=b, **{f: x[f] - y[f] for f in keys}))
    d = {r["contribution"]: r for r in D}
    D.append(dict(contribution=f"interaction_{k}", case="SI" + k, minus="singles", **{f: d[f"ABCD_integrated_{k}"][f] - sum(d[f"{n}_{k}"][f] for n in ("A_composition", "B_coverage", "C_transfer", "D_same_basis")) for f in keys}))
save(pd.DataFrame(D), "Contribution_Decomposition")
# why scheme payables remain: payable = accrual gap + uncollected premium / public share / investment income - asset sales + change in deposit (cumulative from 2026)
W = []
for (c, k), x in T.groupby(["case", "scheme"], sort=False):
    x = x.sort_values("year")
    for upto in (2027, 2040, 2055):
        z = x[x.year <= upto]
        r = dict(case=c, policy=z.policy.iloc[0], scheme=k, upto_year=upto, benefit_payable=z.benefit_payable_close.iloc[-1],
                 accrual_gap=-z.economic_balance_accrual.sum(), premium_receivable=z.premium_receivable_close.iloc[-1], state_burden_receivable=z.state_burden_receivable_close.iloc[-1],
                 investment_income_receivable=z.investment_income_receivable_close.iloc[-1], less_asset_sales=-z.asset_sale_cash.sum(), deposit_change=z.deposit_close.iloc[-1] - z.deposit_open.iloc[0])
        r["residual"] = r["benefit_payable"] - sum(r[n] for n in ("accrual_gap", "premium_receivable", "state_burden_receivable", "investment_income_receivable", "less_asset_sales", "deposit_change"))
        W.append(r)
save(pd.DataFrame(W), "Unpaid_Decomposition")
# base-year anchor bridge (FY2024 -> FY2026), social security funds, trillion yen
A = [("pension", 57.8528, 61.7, 63.7), ("medical", 44.8055, 42.8, 44.6), ("social_contributions (scaled: funds value x factor)", 83.0, 80.3, 84.5)]
anchor = dict(pension=(63.7, 57.8528), medical=(28.5006593, 28.631979602), social_contributions=(83.017, None))
rows = []
for name, actual24, budget24, budget26 in A:
    old = budget26 / actual24; new = budget26 / budget24
    rows.append(dict(item=name, fy2024_actual_used_as_divisor=actual24, fy2024_budget=budget24, fy2026_budget=budget26,
                     fixed_factor_budget26_over_actual24=old, same_basis_factor_budget26_over_budget24=new, same_basis_over_fixed=new / old))
save(pd.DataFrame(rows), "Anchor_Bridge")
