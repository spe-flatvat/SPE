"""M24q tables.  analyze.py RUNS   (from the delivery root).  Python -I -B.  Trillion yen, nominal unless stated."""
import csv, os, sys
import pandas as pd
R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = [v for v in csv.DictReader(open("Config/Cases.csv", encoding="utf-8")) if v["profile"] != "REGRESSION"]
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
has = lambda c, f: os.path.exists(f"{R}/X_{c}/{f}.csv")
def save(t, name): t.to_csv(f"Data/{name}_M24q.csv", index=False, float_format="%.10g"); print(name, len(t))
SS = ("SS_PEN", "SS_MED", "SS_LTC", "SS_OTH")
annual, roll, pens, bank, frep, recon = [], [], [], [], [], []
for v in CASES:
    c = v["case"]; head = dict(case=c, policy=v["policy"])
    k = rd(c, "Kernel_ON_Annual").set_index("year").reindex(Y); vm = rd(c, "Volume_Measure_Annual").set_index("year").reindex(Y)
    m = rd(c, "Government_Market").set_index("year").reindex(Y); g = rd(c, "Native_Government_Scopes")
    cen = g[g.scope == "CENTRAL"].set_index("year").reindex(Y); loc = g[g.scope == "LOCAL"].set_index("year").reindex(Y)
    n = rd(c, "Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year").reindex(Y)
    s = rd(c, "Public_SS_Annual"); pen = s[s.scheme == "PEN"].set_index("year").reindex(Y); sst = s[s.scheme != "UNID"].groupby("year").unpaid_close.sum().reindex(Y)
    cp = rd(c, "Capacity_Choice").set_index("year").reindex(Y)
    bs = rd(c, "Balance_Sheets"); bsv = lambda sec, ins, col: bs[(bs.sector == sec) & (bs.instrument == ins)].set_index("year")[col].reindex(Y)
    L = rd(c, "ledger"); L = L[L.year >= 2027]; L = L.assign(unpaid=L.accrued - L.paid)
    s_ = lambda d, col: d.groupby("year")[col].sum().reindex(Y).fillna(0.0)
    cash = rd(c, "Cash_Annual").set_index("year").reindex(Y)
    annual.append(pd.DataFrame(dict(**head, year=Y, nominal_gdp=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price, household_consumption=k.HH_consumption,
        household_disposable_income=k.HH_disposable, business_investment=k.I_firm, government_payables_close=pool.payables_close,
        social_funds_payables_close=sst, government_unpaid_new=s_(L[L.payer == "GOV"], "unpaid"), social_funds_unpaid_new=s_(L[L.payer.isin(SS)], "unpaid"),
        pen_cash_paid=pen.cash_paid, pension_draw=pen.reserve_draw, new_financing_bonds=cen.net_issuance, central_local_debt_close=cen.debt_close + loc.debt_close,
        bond_frame_above=m.above_frame, bond_unabsorbed=m.unabsorbed, bank_bond_bought=m.fin_actual, bank_free_liquidity_after_allocation=cp.liquidity_after,
        bank_free_capital_after_allocation=cp.capital_after), index=Y))
    bank.append(pd.DataFrame(dict(**head, year=Y, gov_bond_requested=rd(c, "Credit_Choice").query("id=='GOV'").set_index("year").requested.reindex(Y),
        gov_bond_approved=rd(c, "Credit_Choice").query("id=='GOV'").set_index("year").approved.reindex(Y),
        reason=rd(c, "Credit_Choice").query("id=='GOV'").set_index("year").reason.reindex(Y),
        liquidity_used=rd(c, "Credit_Choice").query("id=='GOV'").set_index("year").liq_used.reindex(Y),
        capital_used=rd(c, "Credit_Choice").query("id=='GOV'").set_index("year").cap_used.reindex(Y),
        free_liquidity_before=cp.liquidity_before, free_liquidity_after=cp.liquidity_after, free_capital_before=cp.capital_before,
        free_capital_after=cp.capital_after, deposit_created_by_bond_purchase=m.bank_deposit_creation, unabsorbed=m.unabsorbed,
        reserves_added_for_bonds=m.reserves_added, boj_underwriting=m.boj_underwriting), index=Y))
    recon.append(pd.DataFrame(dict(**head, year=Y, fiscal_debt_central_local=cen.debt_close + loc.debt_close,
        ledger_government_bond_liability=bsv("GOV", "BOND", "close_liability"), bank_holding=bsv("FIN", "BOND", "close_asset"),
        household_holding=bsv("HH", "BOND", "close_asset"), firm_holding=bsv("NFC", "BOND", "close_asset"),
        fiscal_interest_central_local=cen.interest_paid + loc.interest_paid), index=Y))
    if has(c, "Debt_Roll_Annual"):
        d = rd(c, "Debt_Roll_Annual"); d.insert(0, "case", c); d.insert(1, "policy", v["policy"]); roll.append(d)
    if float(pen.reserve_draw.sum()) or v["profile"] in ("REUSED_CONTROL",):
        q = rd(c, "Pension_Draw_Annual").set_index("year").reindex(Y) if has(c, "Pension_Draw_Annual") else None
        pens.append(pd.DataFrame(dict(**head, year=Y, pen_arrears_open=pen.unpaid_open, pool_open=None if q is None else q.pool_open,
            draw=pen.reserve_draw, pool_close=None if q is None else q.pool_close, identified_reserve_after=pen.identified_reserve,
            ss_other_asset_close=bsv("SS", "OTHER", "close_asset"), fin_other_asset_flow=bsv("FIN", "OTHER", "flow"), pen_financing_received=pen.financing_existing,
            pen_cash_received_from_flows=pen.cash_received, pen_cash_paid=pen.cash_paid, pen_new_unpaid=pen.new_unpaid, pen_unpaid_close=pen.unpaid_close), index=Y))
    if has(c, "F_Rebate_Annual"):
        r = rd(c, "F_Rebate_Annual")
        if "rebate_paid" in r: r.insert(0, "case", c); frep.append(r)
A = pd.concat(annual)
for t, name in ((A, "Comparison_Annual"), (pd.concat(roll), "Bond_Roll_Ledger"), (pd.concat(pens), "Pension_Fund_Tracing"),
                (pd.concat(bank), "Bank_Bond_Capacity_Trace"), (pd.concat(frep), "F_Repayment_Trace"), (pd.concat(recon), "Debt_Definition_Reconciliation")):
    save(t, name)
FLOW = ["nominal_gdp", "real_gdp", "household_consumption", "household_disposable_income", "business_investment", "government_unpaid_new", "social_funds_unpaid_new",
        "pen_cash_paid", "pension_draw", "new_financing_bonds", "bond_frame_above", "bond_unabsorbed", "bank_bond_bought"]
STOCK = ["government_payables_close", "social_funds_payables_close", "central_local_debt_close", "bank_free_liquidity_after_allocation"]
C = []
for c, x in A.groupby("case", sort=False):
    x = x.set_index("year")
    r = dict(case=c, policy=x.policy.iloc[0]); r.update({f + "_sum_2027_2055": x[f].sum() for f in FLOW}); r.update({f + "_2055": x[f].loc[2055] for f in STOCK}); C.append(r)
C = pd.DataFrame(C); save(C, "Comparison_Cumulative")
pairs = [("pension_draw_SQ", "HPDQ", "PBXQ"), ("pension_draw_F", "HPDF", "PBXF"), ("pension_draw_N3", "HPDN", "PBXN"), ("bond_roll_ledger_F", "HDRF", "PBXF"),
         ("F_rebate_candidate_existing", "HRBF", "PBXF"), ("F_repayment_leg", "HRPF", "HRBF"), ("integrated_SQ", "HINQ", "PBXQ"), ("integrated_F", "HINF", "PBXF"),
         ("integrated_F_over_rebate_only", "HINF", "HRBF"), ("integrated_N3", "HINN", "PBXN"), ("bank_stress_over_no_frame_F", "HBLF", "GACF")]
D = []
for name, a, b in pairs:
    x, y = C[C.case == a].iloc[0], C[C.case == b].iloc[0]
    D.append(dict(contribution=name, case=a, minus=b, **{f: x[f] - y[f] for f in C.columns[2:]}))
save(pd.DataFrame(D), "Contribution_Decomposition")
