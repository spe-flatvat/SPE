"""M24y tables.  analyze.py RUNS   (from the delivery root).  Python -I -B.  Trillion yen, nominal unless stated.
Every column comes from the run's own output files; missing items are left empty (never filled with zero)."""
import csv, math, os, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from closure import closure

R = sys.argv[1]; Y = list(range(2027, 2056))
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


FLOW = """nominal_gdp real_gdp nominal_household_consumption real_market_consumption hh_cash_disposable business_investment
nfc_wage_unpaid_current nfc_dividend_declared nfc_dividend_paid nfc_credit_executed nfc_principal_due nfc_principal_paid
nfc_refinanced government_unraised row_recovery_to_nfc consumption_unmet""".split()
STOCK = """nfc_wage_arrears_stock nfc_deposit nfc_loan_arrears nfc_rescheduled_not_due bank_loans_nfc bank_allowance bank_reserves
bank_required_reserves bank_equity capital_close government_debt""".split()
META = ("case", "policy", "variant", "employer", "inkind", "role")


def save(t, name):
    t.to_csv(f"Data/{name}_M24y.csv", index=False, float_format="%.10g", lineterminator="\n"); print(name, len(t))


A = {v["case"]: annual(v["case"]) for v in CASES}
LIM = {v["case"]: limits(v["case"]) for v in CASES}
meta = lambda v: {k: v[k] for k in META}
cols = list(A[CASES[0]["case"]].columns)
save(pd.concat([A[v["case"]].reset_index().assign(**meta(v)) for v in CASES])[list(META) + ["year"] + cols], "Annual_Comparison")


def cum(c):
    t = A[c]
    r = {f + "_sum2027_55": t[f].sum(min_count=1) for f in FLOW}
    r.update({f + "_sum2048_55": t[f].loc[2048:2055].sum(min_count=1) for f in ("real_gdp", "business_investment", "nfc_credit_executed")})
    r.update({f + "_2055": t[f].loc[2055] for f in STOCK})
    inv = t.business_investment
    r["first_year_investment_below_50"] = next((y for y in Y if inv[y] < 50), "")
    r["first_year_bank_liquidity_cap_below_1"] = next((y for y in Y if t.bank_liquidity_cap[y] < 1), "")
    r["first_year_bank_capital_cap_below_1"] = next((y for y in Y if t.bank_capital_cap[y] < 1), "")
    r.update(first_years(c))
    r["max_iterations"] = int(t.iterations.max())
    return r


save(pd.DataFrame([dict(**meta(v), **cum(v["case"])) for v in CASES]), "Comparison_Cumulative")
save(pd.concat([LIM[v["case"]].assign(**meta(v)) for v in CASES])[list(META) + list(LIM[CASES[0]["case"]].columns)], "Credit_Limits_Annual")

# 2048-55: which step of the screen left how much of the request unapproved, and the investment that followed
rows = []
for v in CASES:
    t = LIM[v["case"]]; inv = A[v["case"]].business_investment
    for a, b in ((2027, 2047), (2048, 2055)):
        g0 = t[(t.year >= a) & (t.year <= b)]
        row = dict(**meta(v), years=f"{a}-{b}", request=g0.request.sum(), approved=g0.approved.sum(), unapproved=g0.unapproved.sum(),
                   investment=inv.loc[a:b].sum(), maintenance_demand=A[v["case"]].maintenance_demand.loc[a:b].sum(),
                   expansion_demand=A[v["case"]].expansion_demand.loc[a:b].sum(), own_funds=A[v["case"]].investment_own_funds.loc[a:b].sum(),
                   years_investment_below_50=int((inv.loc[a:b] < 50).sum()))
        u = g0[g0.unapproved > 1e-6].groupby("first_binding").unapproved.sum()
        for why in ("borrower_over_limit", "borrower_room", "repayment_capacity", "redraw_floor", "bank_liquidity", "bank_capital"):
            row["unapproved_" + why] = u.get(why, 0.0)
        rows.append(row)
save(pd.DataFrame(rows), "Binding_Summary")

# NFC principal: debt transition (refinancing moves arrears into the rescheduled stock; no cash, loan stock unchanged)
rows = []
for v in CASES:
    cr = rd(v["case"], "Credit_Annual").set_index("year")
    col = lambda n: cr[n].reindex(Y).fillna(0.0) if n in cr else pd.Series(0.0, index=Y)
    t = pd.DataFrame(dict(
        loans_open=cr.loans_nfc_close.shift(1).reindex(Y), new_loans=col("executed_nfc"), principal_paid=col("principal_nfc"),
        legacy_movement=col("legacy_loan_net_nfc"), write_off=0.0, loans_close=cr.loans_nfc_close.reindex(Y),
        arrears_open=cr.arrears_nfc_close.shift(1).reindex(Y), refinanced=col("refi_nfc"), principal_scheduled=col("scheduled_nfc"),
        arrears_close=cr.arrears_nfc_close.reindex(Y), rescheduled_not_due=col("rescheduled_not_due_nfc"),
        not_overdue_close=(cr.loans_nfc_close - cr.arrears_nfc_close).reindex(Y)), index=pd.Index(Y, name="year"))
    t["arrears_identity_gap"] = t.arrears_close - (t.arrears_open - t.refinanced + t.principal_scheduled - t.principal_paid)
    rows.append(t.reset_index().assign(**meta(v)))
save(pd.concat(rows)[list(META) + ["year"] + list(t.columns)], "Debt_Transition")

# residual of the screening balance sheet, year by year, and the bank-capital cap
rows = []
for v in CASES:
    o = closure(f"{R}/X_{v['case']}")
    rows.append(o.reset_index().assign(**meta(v)))
save(pd.concat(rows)[list(META) + ["year"] + [x for x in rows[0].columns if x not in META and x != "year"]], "Bank_Closure_Residual")

# contribution of one switch at a time
key = {(v["policy"], v["variant"], v["employer"], v["inkind"]): v["case"] for v in CASES}
STEPS = (("XP", "X", "redraw_floor_on_X"), ("Y", "X", "closed_capital_basis"), ("YC", "X", "of_which_CFC_only"),
         ("YB", "X", "of_which_bank_securities_only"), ("YP", "Y", "redraw_floor_on_Y"), ("YR", "Y", "refinancing_on_Y"),
         ("YL", "Y", "exclude_income_without_cash_on_Y"), ("X_LIQ", "X", "required_reserve_1.3pct"), ("X_DIV", "X", "dividend_cash_condition"),
         ("X_ORDER", "X", "payment_order_on_X"), ("X_LEV8", "X", "borrower_limit_8"), ("X_ARRSTOP", "X", "no_new_credit_in_arrears"),
         ("WC", "W", "boj_facility_on_W"), ("X", "W", "reserve_leak_removed"))
D = []
for (p, var, emp, ink), c in key.items():
    for var2, base, label in STEPS:
        if var == var2 and (p, base, emp, ink) in key:
            b = key[(p, base, emp, ink)]
            D.append((A[c] - A[b]).reset_index().assign(contribution=label, case=c, minus=b, policy=p, employer=emp, inkind=ink))
D = pd.concat(D)
save(D[["contribution", "case", "minus", "policy", "employer", "inkind", "year"] + [x for x in cols if x != "iterations"]], "Contribution_Decomposition")

# 2040-42 against 2039 (existing decomposition, repeated for the M24y cases)
rows = []
for v in CASES:
    t = A[v["case"]]
    for y in (2040, 2041, 2042):
        g = math.log(t.real_gdp[y] / t.real_gdp[2039]); supply = math.log(t.capacity[y] / t.capacity[2039])
        lab = 0.65 * math.log(t.labor_index[y] / t.labor_index[2039]); cap = 0.35 * math.log(t.capital_open[y] / t.capital_open[2039])
        rows.append(dict(**meta(v), year=y, dlog_real_gdp=g, of_which_labor=lab, of_which_capital=cap,
                         of_which_other_capacity=supply - lab - cap, of_which_measure_not_capacity=g - supply,
                         real_gdp_change=t.real_gdp[y] - t.real_gdp[2039],
                         real_market_consumption_change=t.real_market_consumption[y] - t.real_market_consumption[2039]))
save(pd.DataFrame(rows), "Real_Change_2040_2042")

# policy differences against the SQ of the same variant
rows = []
for (p, var, emp, ink), c in key.items():
    if p != "SQ" and ("SQ", var, emp, ink) in key:
        d = A[c] - A[key[("SQ", var, emp, ink)]]
        rows.append(d.reset_index().assign(policy=p, variant=var, employer=emp, inkind=ink))
save(pd.concat(rows)[["policy", "variant", "employer", "inkind", "year"] + [x for x in cols if x != "iterations"]], "Policy_Difference_Annual")
