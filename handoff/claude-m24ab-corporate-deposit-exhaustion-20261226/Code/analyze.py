"""M24ab tables.  analyze.py RUNS   (from the delivery root).  Trillion yen, nominal.  Python -I -B.
annual()/limits()/bank() are the M24aa definitions; a year that was not run stays absent."""
import csv, math, os, sys
import pandas as pd

R = sys.argv[1]; Y = list(range(2027, 2056))


def no_payer_share(rows):   # same definition as M24z NativeClosure.no_payer_share
    result = 0.
    for transfers in (False, True):
        group = [r for r in rows if ("transfer" in r[3]) == transfers]
        promised = math.fsum(r[4] for r in group if r[1] == "CLR"); owed = math.fsum(r[4] for r in group if r[2] == "CLR")
        if promised <= 0 or promised <= owed:
            continue
        fin = [r for r in group if r[1] == "CLR" and r[2] == "FIN"]
        result += min((promised - owed) / promised * math.fsum(r[4] for r in fin), math.fsum(r[4] - r[5] for r in fin))
    return result
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
TOL = 1e-6


def rd(c, f):
    return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)


def annual(c):
    ix = lambda f: rd(c, f).set_index("year").reindex(Y)
    k, vm, cf, cr = ix("Kernel_ON_Annual"), ix("Volume_Measure_Annual"), ix("Corporate_Funding_Plan"), ix("Credit_Annual")
    hh, ex, ca = ix("HH_Asset_Annual"), ix("External_Finance_Annual"), ix("Cash_Annual")
    L, P = rd(c, "ledger"), rd(c, "repayments")
    e = rd(c, "enterprise_profit"); e = e[e.sector == "NFC"].set_index("year").reindex(Y)
    by = lambda d, f="accrued": d.groupby("year")[f].sum().reindex(Y).fillna(0.0)   # an absent ledger line is a true zero
    wg = L[(L["item"] == "wage") & (L.payer == "NFC")]; wr = P[(P["item"] == "wage") & (P.payer == "NFC")]
    allY = sorted(set(L.year))
    stock = (wg.groupby("year").accrued.sum() - wg.groupby("year").paid.sum()).reindex(allY).fillna(0.0).cumsum() \
        - wr.groupby("year").paid.sum().reindex(allY).fillna(0.0).cumsum()
    bs = rd(c, "Balance_Sheets"); dep = bs[(bs.instrument == "DEP")]
    d = lambda s: dep[dep.sector == s].set_index("year").close_asset.reindex(Y)
    g = rd(c, "Native_Government_Scopes"); sc = lambda s: g[g.scope == s].set_index("year").reindex(Y)
    t = dict(
        nominal_gdp=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price,
        nominal_household_consumption=k.HH_consumption, real_market_consumption=vm.market_volume_constant_price,
        consumption_unmet=vm.unmet_nominal,
        hh_cash_disposable=hh.cash_receipts - hh.other_current_paid - hh.interest_paid,
        capacity=k.capacity, labor_index=k.b10_labor_index, capital_open=k.capital_open, capital_close=k.capital_close,
        business_investment=k.NFC_capex,
        maintenance_demand=cf.maintenance_demand, expansion_demand=cf.expansion_demand, investment_own_funds=cf.investment_self_funds,
        nfc_capex_purchase_paid=by(L[(L.payer == "NFC") & (L.payee != "NFC") & L["item"].str.startswith("capex_purchase")], "paid"),
        # receipts - payments before dividends, capital-goods purchases and principal (current and old claims)
        nfc_surplus_before_div_capex_principal=by(L[(L.payee == "NFC") & (L.payer != "NFC")], "paid")
            + by(P[(P.payee == "NFC") & (P.payer != "NFC")], "paid")
            - by(L[(L.payer == "NFC") & (L.payee != "NFC") & (L["item"] != "profit_linked_dividend") & ~L["item"].str.startswith("capex_purchase")], "paid")
            - by(P[(P.payer == "NFC") & (P.payee != "NFC") & (P["item"] != "profit_linked_dividend") & ~P["item"].str.startswith("capex_purchase")], "paid"),
        nfc_wage_accrued=by(wg), nfc_wage_unpaid_current=by(wg) - by(wg, "paid"), nfc_wage_arrears_stock=stock.reindex(Y),
        nfc_cash_receipts_current=by(L[(L.payee == "NFC") & (L.payer != "NFC")], "paid"),
        nfc_cash_receipts_old=by(P[(P.payee == "NFC") & (P.payer != "NFC")], "paid"),
        nfc_cash_paid_current=by(L[(L.payer == "NFC") & (L.payee != "NFC")], "paid"),
        nfc_tax_and_premium_paid=by(L[(L.payer == "NFC") & (L["item"].isin(["corporate_tax", "employer_contribution", "consumption_tax",
                                     "other_production_tax", "import_consumption_tax"]))], "paid"),
        nfc_loan_interest_paid=by(L[(L.payer == "NFC") & (L["item"] == "direct_loan_interest")], "paid"),
        nfc_deposit=cf.deposit_close, nfc_operating_cash=cf.operating_cash,
        nfc_dividend_declared=e.dividend_declared, nfc_dividend_paid=e.explicit_dividend_paid + e.explicit_dividend_old_paid,
        nfc_credit_request=cf.credit_request, nfc_credit_approved=cr.approved_nfc, nfc_credit_executed=cf.credit_executed,
        nfc_principal_due=cr.scheduled_nfc + cr.arrears_nfc_close.shift(1).fillna(0.0), nfc_principal_scheduled=cr.scheduled_nfc,
        nfc_principal_paid=cr.principal_nfc, nfc_repayment_funds=cr.repayment_funds_nfc, nfc_loan_arrears=cr.arrears_nfc_close,
        bank_loans_nfc=cr.loans_nfc_close, bank_bonds=cr.bonds_close, bank_deposits=cr.deposits_close,
        bank_reserves=cr.reserves_close, bank_reserve_leak=cr.reserve_leak_memo,
        bank_required_reserves=cr.liq_min_parameter * cr.deposits_close, bank_equity=cr.equity_close,
        bank_capital_ratio=cr.capital_ratio,
        row_deposit=d("ROW"), unid_deposit=d("UNID"), hh_deposit=d("HH"), ss_deposit=d("SS"),
        row_recovery_to_nfc=ex.export_old_recovery,
        government_debt=sc("CENTRAL").debt_close + sc("LOCAL").debt_close,
        government_unraised=rd(c, "Government_Market").set_index("year").reindex(Y).unraised,
        bank_allowance=cr.get("loss_provision_close"), nfc_refinanced=cr.get("refi_nfc"),
        nfc_rescheduled_not_due=cr.get("rescheduled_not_due_nfc"), nfc_redraw_floor=cr.get("partial_limit_nfc"),
        bank_capital_cap=cr.cap_capital, bank_liquidity_cap=cr.cap_liquidity,
        bank_screen_adjustment=cr.get("book_adjust"), iterations=ca.iterations)
    return pd.DataFrame(t, index=pd.Index(Y, name="year"))


def limits(c):
    """Year by year: each step of the NFC credit screen and which one bound first."""
    cr = rd(c, "Credit_Annual").set_index("year").reindex(Y)
    out = []
    for y, r in cr.iterrows():
        limit = r.debt_nfc_limit
        room = r.cap_borrower_nfc
        repay = max(0.0, r.signed_operating_cash) * 5.0
        want, got = r.demand_nfc, r.approved_nfc
        floor = r.get("partial_limit_nfc", 0.0); floor = 0.0 if pd.isna(floor) else floor
        if got >= want - TOL:
            why = "none" if want > TOL else "no_request"
        elif floor > TOL and got >= floor - TOL:
            why = "redraw_floor"
        elif r.debt_nfc_at_screen > limit + TOL:
            why = "borrower_over_limit"
        elif got >= r.bank_nfc_screened - TOL:
            why = "borrower_room" if room <= repay else "repayment_capacity"
        else:
            why = "bank_liquidity" if r.cap_liquidity <= r.cap_capital else "bank_capital"
        out.append(dict(year=y, request=want, income_base=r.screening_base_nfc, debt_limit=limit, debt_at_screen=r.debt_nfc_at_screen,
                        borrower_room=room, repayment_capacity_cap=repay, screened=r.bank_nfc_screened,
                        bank_liquidity_cap=r.cap_liquidity, bank_capital_cap=r.cap_capital, approved=got,
                        unapproved=max(0.0, want - got), first_binding=why))
    return pd.DataFrame(out)


def first_years(c):
    lim = LIM[c]
    f = lambda why: next((int(r.year) for r in lim.itertuples() if r.first_binding == why and r.unapproved > 1.0), "")
    return {f"first_year_bound_{w}": f(w) for w in ("repayment_capacity", "bank_liquidity", "bank_capital", "borrower_room", "borrower_over_limit", "redraw_floor")}



def save(t, name):
    t.to_csv(f"Data/{name}_M24ab.csv", index=False, float_format="%.10g", lineterminator="\n"); print(name, len(t))


def bank(c):
    """Bank capital roll, income, counterparties and liquidity, year by year."""
    cr = rd(c, "Credit_Annual").set_index("year").reindex(Y)
    e = rd(c, "enterprise_profit"); e = e[e.sector == "FIN"].set_index("year").reindex(Y)
    L = rd(c, "ledger"); P = rd(c, "repayments")
    cols = ["year", "payer", "payee", "item", "accrued", "paid"]
    npay = pd.Series({y: no_payer_share(list(g[cols].itertuples(index=False, name=None))) for y, g in L.groupby("year")}).reindex(Y)
    f = L[(L.payee == "FIN") & (L.payer != "FIN")]
    un = lambda d: (d.accrued - d.paid).groupby(d.year).sum().reindex(Y).fillna(0.0)
    clr, gov = un(f[f.payer == "CLR"]), un(f[f.payer != "CLR"])
    adj = cr.retention_for_equity - e.retention_accrual
    mode = "ZE" if c.startswith("ME") else ""
    used = npay if mode == "ZP" else (un(f) - P[(P.payee == "FIN") & (P.payer != "FIN")].groupby("year").paid.sum().reindex(Y).fillna(0.0)
                                      if mode == "ZE" else pd.Series(0.0, index=Y))
    screen_bonds = cr.bonds_close + cr.get("book_adjust", pd.Series(0.0, index=Y))
    return pd.DataFrame(dict(
        equity_open=cr.equity_open,
        operating_surplus_net_of_cfc=e.os_net, property_income_accrued=e.property_receivable,
        property_expense_accrued=e.property_payable_nondiv, tax_accrued=e.tax_accrued, dividends_declared=e.dividend_declared,
        retention_accrual=e.retention_accrual,
        not_counted_no_payer_or_unpaid=used,
        other_attribution_adjustment=adj + used,     # non-bank holders' coupon out (and released amounts)
        net_interest_on_new_loans=cr.net_interest_new, provision_charge=cr.provision,
        equity_close=cr.equity_close,
        identity_gap=cr.equity_close - cr.equity_open - cr.retention_for_equity - cr.net_interest_new + cr.provision,
        memo_cfc_already_inside_operating_surplus=e.cfc, memo_gross_capex=e.capex, memo_fixed_capital_change=e.capex - e.cfc,
        memo_dividends_paid=cr.dividends_paid, memo_dividend_payable_close=cr.dividends_payable_close,
        screen_assets=cr.assets_close, capital_ratio=cr.capital_ratio, capital_requirement=0.0371 * cr.assets_close,
        room_for_new_loans_by_capital=cr.cap_capital, room_for_new_loans_by_liquidity=cr.cap_liquidity,
        loan_requests=cr.demand_hh + cr.demand_nfc, loans_approved=cr.approved_total,
        loans_close=cr.loans_hh_close + cr.loans_nfc_close, reserves=cr.reserves_close, deposits=cr.deposits_close,
        required_reserves=cr.liq_min_parameter * cr.deposits_close, government_bonds_bank_held=screen_bonds,
        central_bank_borrowing=cr.get("facility_borrowing"), allowance=cr.get("loss_provision_close"),
        clearing_unpaid_total=clr, of_which_no_payer=npay, of_which_owed_to_clearing_by_others=clr - npay,
        other_unpaid_to_bank=gov), index=pd.Index(Y, name="year"))



def save(t, name):
    t.to_csv(f"Data/{name}_M24ab.csv", index=False, float_format="%.10g", lineterminator="\n"); print(name, len(t))


END = {v["case"]: int(v["end"]) for v in CASES}


def per_case(fn, c):
    global Y
    Y = list(range(2027, END[c] + 1))
    return fn(c)


A = {v["case"]: per_case(annual, v["case"]) for v in CASES}
B = {v["case"]: per_case(bank, v["case"]) for v in CASES}
LIM = {v["case"]: per_case(limits, v["case"]) for v in CASES}
META = ["case", "policy", "variant", "role"]
meta = lambda v: {k: v[k] for k in META}
cat = lambda d: pd.concat([d[v["case"]].reset_index().assign(**meta(v)) for v in CASES])
cols = list(A[CASES[0]["case"]].columns)
save(cat(A)[META + ["year"] + cols], "Annual_Comparison")
save(cat(B)[META + ["year"] + list(B[CASES[0]["case"]].columns)], "Bank_Capital_Roll")
save(pd.concat([LIM[v["case"]].assign(**meta(v)) for v in CASES]), "Investment_Credit_Limits")

# ---- NFC cash: every flow that moves the deposit ----
def category(p,q,i,sector="NFC"):
    other = q if p==sector else p
    if p==sector:
        if i=="wage": return "out_wage"
        if i in ("corporate_tax","consumption_tax","other_production_tax","import_consumption_tax"): return "out_tax"
        if "contribution" in i: return "out_social_contribution"
        if "dividend" in i: return "out_dividend"
        if "interest" in i: return "out_interest"
        if i.startswith("property"): return "out_property_via_clearing" if q=="CLR" else "out_property_other"
        if i.startswith("capex"): return "out_investment"
        if "import" in i: return "out_imports"
        if "transfer" in i: return "out_transfer"
        return "out_other"
    if i.startswith("capex"): return "in_capital_goods_sales"
    if p=="ROW" and ("export" in i): return "in_export"
    if "property" in i or "interest" in i or "dividend" in i: return "in_property"
    if "transfer" in i: return "in_transfer"
    if p in ("HH","NPISH"): return "in_sales_households"
    if p in ("GOV",): return "in_sales_subsidy_government"
    if p.startswith("SS"): return "in_sales_social_security"
    return "in_other"
def nfc_table(c, sector="NFC"):
    L=rd(c,"ledger"); P=rd(c,"repayments")
    out={}
    for D,old in ((L,False),(P,True)):
        d=D[((D.payer==sector)|(D.payee==sector))&(D.payer!=D.payee)]
        for r in d.itertuples():
            k=category(r.payer,r.payee,r.item,sector)
            if old: k=k+"_old"
            v=r.paid if r.payee==sector else -r.paid
            out[(r.year,k)]=out.get((r.year,k),0.)+v
    t=pd.Series(out).unstack().fillna(0.)
    fm=rd(c,"Financial_Movements"); fm=fm[fm.sector==sector].set_index("year")
    x=rd(c,"ROW_Capacity_Transactions")   # ROW-bond route: old export claims redeemed in cash outside the ledger
    x=x[(x.stage=="CLOSE_REDEMPTION_OF_CLAIM")&(x.payee==sector)].groupby("year").cash.sum()
    t["in_export_old_via_row_bond"]=x.reindex(t.index).fillna(0.0)
    t["loan_draw"]=fm.loan_draw; t["loan_repay"]=-fm.loan_repay; t["bond_issue"]=fm.bond_issue; t["bond_purchase"]=-fm.nonfin_bond_purchase
    b=rd(c,"Balance_Sheets"); b=b[(b.sector==sector)&(b.instrument=="DEP")].set_index("year")
    t["dep_open"]=b.open_asset; t["dep_close"]=b.close_asset
    flows=[x for x in t.columns if x not in ("dep_open","dep_close")]
    t["residual"]=t.dep_close-t.dep_open-t[flows].sum(axis=1)
    return t.loc[2027:END[c]]


NFC = {v["case"]: nfc_table(v["case"]) for v in CASES}
FLOW = [x for x in dict.fromkeys(k for t in NFC.values() for k in t.columns) if x not in ("dep_open", "dep_close", "residual")]
NFC = {c: t.reindex(columns=["dep_open"] + FLOW + ["dep_close", "residual"]).fillna(0.0) for c, t in NFC.items()}
save(pd.concat([NFC[v["case"]].rename_axis("year").reset_index().assign(**meta(v)) for v in CASES])[META + ["year", "dep_open"] + FLOW + ["dep_close", "residual"]], "NFC_Cash_Flows")

first = lambda s, ok: next((int(y) for y, x in s.items() if ok(x)), "")
exhaust = {c: first(A[c].nfc_deposit, lambda x: x < 1) for c in A}

# before / at the cliff, what each candidate changes, and what is specific to a policy
rows = []
def put(kind, a, b, y0, y1, x):
    for k, val in x.items():
        rows.append(dict(kind=kind, case=a, minus=b, first_year=y0, last_year=y1, flow=k, value=val))
for c in ("MQ", "MF", "MN"):
    T = exhaust[c]
    put("annual_average_before", c, "", 2028, T - 6, NFC[c].loc[2028:T - 6, FLOW].mean())
    put("annual_average_last6", c, "", T - 5, T, NFC[c].loc[T - 5:T, FLOW].mean())
    put("sum_to_exhaustion", c, "", 2028, T, NFC[c].loc[2028:T, FLOW].sum())
for p in ("Q", "F", "N"):
    T = exhaust["M" + p]
    put("candidate_minus_baseline_to_baseline_exhaustion", "K" + p, "M" + p, 2028, T, NFC["K" + p].loc[2028:T, FLOW].sum() - NFC["M" + p].loc[2028:T, FLOW].sum())
for fam in ("M", "K"):
    for p in ("F", "N"):
        put("policy_minus_SQ", fam + p, fam + "Q", 2028, 2045, NFC[fam + p].loc[2028:2045, FLOW].sum() - NFC[fam + "Q"].loc[2028:2045, FLOW].sum())
save(pd.DataFrame(rows), "Exhaustion_Contribution")


def accrual_view(c, y0, y1):
    L = rd(c, "ledger"); P = rd(c, "repayments")
    L = L[L.year.between(y0, y1) & (L.payer != L.payee)]; P = P[P.year.between(y0, y1) & (P.payer != P.payee)]
    t = NFC[c].loc[y0:y1]
    into = L[L.payee == "NFC"]; pay = L[L.payer == "NFC"]
    exp = into[into.payer == "ROW"]
    exp_got = exp.paid.sum() + P[(P.payee == "NFC") & (P.payer == "ROW")].paid.sum() + t.in_export_old_via_row_bond.sum()
    oth = into[into.payer != "ROW"]
    o = dict(accrual_balance=into.accrued.sum() - pay.accrued.sum(),
             export_accrued=exp.accrued.sum(), export_collected=exp_got, export_uncollected=exp.accrued.sum() - exp_got,
             other_uncollected=oth.accrued.sum() - oth.paid.sum() - P[(P.payee == "NFC") & (P.payer != "NFC") & (P.payer != "ROW")].paid.sum(),
             unpaid_payables=pay.accrued.sum() - pay.paid.sum() - P[(P.payer == "NFC") & (P.payee != "NFC")].paid.sum(),
             net_borrowing=(t.loan_draw + t.loan_repay).sum(), other_financial=(t.bond_issue + t.bond_purchase).sum(),
             deposit_change=t.dep_close.iloc[-1] - t.dep_open.iloc[0])
    o["identity_gap"] = o["deposit_change"] - (o["accrual_balance"] - o["export_uncollected"] - o["other_uncollected"]
                                              + o["unpaid_payables"] + o["net_borrowing"] + o["other_financial"])
    o["dividends_paid"] = -t.out_dividend.sum(); o["investment_paid"] = -t.out_investment.sum()
    return o


save(pd.DataFrame([dict(**meta(v), first_year=2028, last_year=y1, **accrual_view(v["case"], 2028, y1))
                   for v in CASES for y1 in (2045, END[v["case"]])]), "NFC_Accrual_Decomposition")

# ---- clearing account -> ROW: what stays frozen and what the lineage releases ----
rows = []
for v in CASES:
    c, e = v["case"], END[v["case"]]; L = rd(c, "ledger"); k = rd(c, "ROW_Capacity").set_index("year").reindex(range(2027, e + 1))
    bs = rd(c, "Balance_Sheets"); d = bs[(bs.sector == "ROW") & (bs.instrument == "DEP")].set_index("year").close_asset
    paid = L[(L.payer == "CLR") & (L.payee == "ROW")].groupby("year").paid.sum()
    for y, r in k.iterrows():
        rows.append(dict(**meta(v), year=y, clearing_paid_to_row=paid.get(y, 0.0), row_deposit=d.get(y), eligible_cash=r.eligible_cash,
                         excluded_cash=r.excluded_cash, restriction_close=r.restriction_close, lineage_weight=r.get("lin_w"),
                         lineage_release=r.get("lin_release"), lineage_domestic_origin_in=r.get("lin_domestic_origin_in"),
                         lineage_clearing_to_row=r.get("lin_clr_to_row"), late_unidentified_cash=r.get("late_unidentified_cash")))
save(pd.DataFrame(rows), "Lineage_ROW_Annual")

# ---- clearing-related items that have no full counterpart ----
res = []
for v in CASES:
    c, e = v["case"], END[v["case"]]; L = rd(c, "ledger"); L = L[L.year.between(2028, e)]
    L = L.assign(group=L["item"].str.contains("transfer"))
    promised = L[L.payer == "CLR"].groupby(["year", "group"]).accrued.sum()
    owed = L[L.payee == "CLR"].groupby(["year", "group"]).accrued.sum().reindex(promised.index).fillna(0.0)
    bs = rd(c, "Balance_Sheets"); d = bs[(bs.sector == "CLR") & (bs.instrument == "DEP")].set_index("year").close_asset
    b = B[c].loc[2028:]
    out = L[L.payer == "CLR"]; into = L[L.payee == "CLR"]
    res.append(dict(**meta(v), first_year=2028, last_year=e, clearing_unpaid_to_creditors=(out.accrued - out.paid).sum(),
                    clearing_unpaid_from_debtors=(into.accrued - into.paid).sum(),
                    bank_unpaid_clearing_total=b.clearing_unpaid_total.sum(), bank_unpaid_no_payer=b.of_which_no_payer.sum(),
                    promised_without_payer=(promised - owed).clip(lower=0).sum(), owed_without_recipient=(owed - promised).clip(lower=0).sum(),
                    clearing_deposit_end=d.get(e)))
save(pd.DataFrame(res), "Clearing_Open_Items")

t = []
for v in CASES:
    if v["variant"] not in ("KC", "MCG"):
        continue
    c, end = v["case"], END[v["case"]]; L = rd(c, "ledger"); P = rd(c, "repayments")
    u = L[(L.payer == "CLR") & (L.year <= end)].assign(u=lambda d: d.accrued - d.paid).groupby(["year", "payee"]).u.sum()
    q = P[(P.payer == "CLR") & (P.year <= end)].groupby(["origin_year", "payee", "year"]).paid.sum()
    for (o, s), new in u.items():
        if new <= 1e-12:
            continue
        bal = new
        for y in range(o, end + 1):
            r = q.get((o, s, y), 0.0); f = y == o; close = bal - r
            t.append(dict(**meta(v), creditor=s, origin_year=o, year=y, open=0.0 if f else bal, new_unpaid=new if f else 0.0,
                          repaid=r, close=close)); bal = close
save(pd.DataFrame(t), "Claim_Transition")

# ---- one row per case ----
rows = []
for v in CASES:
    c, t_, b, e = v["case"], A[v["case"]], B[v["case"]], END[v["case"]]
    lim = LIM[c]; over = lim[(lim.first_binding == "borrower_over_limit") & (lim.unapproved > 1.0)]
    at = lambda n, y: t_[n].get(y, float("nan"))
    rows.append(dict(**meta(v), end_year=e, nfc_deposit_exhausted_year=exhaust[c],
        first_year_wage_unpaid_above_1=first(t_.nfc_wage_unpaid_current, lambda x: x > 1),
        first_year_borrower_over_limit=int(over.year.min()) if len(over) else "", years_borrower_over_limit=len(over),
        unapproved_credit_sum=lim.unapproved.sum(),
        **{f"{n}_{y}": at(n, y) for n in ("nominal_gdp", "real_gdp", "nominal_household_consumption", "hh_cash_disposable", "nfc_deposit",
            "business_investment", "bank_loans_nfc", "bank_equity", "bank_reserves", "government_debt") for y in (2035, 2045, 2055)},
        **{f"{n}_sum2027_end": t_[n].sum(min_count=1) for n in ("nominal_gdp", "real_gdp", "nominal_household_consumption", "hh_cash_disposable",
            "business_investment", "nfc_credit_executed", "nfc_wage_unpaid_current", "row_recovery_to_nfc")},
        max_iterations=int(t_.iterations.max())))
save(pd.DataFrame(rows), "Comparison_Cumulative")

key = {(v["policy"], v["variant"]): v["case"] for v in CASES}
num = [x for x in cols if x != "iterations"]
rows = []
for (p, var), c in key.items():
    if p != "SQ" and ("SQ", var) in key:
        b = key[("SQ", var)]; n = min(END[c], END[b])
        rows.append((A[c].loc[:n, num] - A[b].loc[:n, num]).reset_index().assign(policy=p, variant=var, horizon_end=n))
save(pd.concat(rows)[["policy", "variant", "horizon_end", "year"] + num], "Policy_Difference_Annual")

# single differences from a named base
D = []
for c, base, label in (("KQ", "MQ", "lineage"), ("KF", "MF", "lineage"), ("KN", "MN", "lineage"),
                       ("KCQ", "KQ", "original_creditor_claims"), ("KCF", "KF", "original_creditor_claims"), ("KCN", "KN", "original_creditor_claims"),
                       ("KEQ", "KQ", "exclude_unpaid_income_from_bank"), ("KEF", "KF", "exclude_unpaid_income_from_bank"), ("KEN", "KN", "exclude_unpaid_income_from_bank"),
                       ("MFf", "MF", "final_no_payer_removal"), ("MNf", "MN", "final_no_payer_removal"), ("DQf", "DQ", "final_no_payer_removal"),
                       ("DQ", "MQ", "dividend_from_cash_flow"), ("XQ", "MQ", "export_credit_3y"), ("LQ", "MQ", "borrower_limit_8"), ("RQ", "MQ", "row_bond_route")):
    n = min(END[c], END[base])
    D.append((A[c].loc[:n, num] - A[base].loc[:n, num]).reset_index().assign(contribution=label, case=c, minus=base))
save(pd.concat(D)[["contribution", "case", "minus", "year"] + num], "Contribution_Decomposition")
