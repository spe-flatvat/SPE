"""M24z tables.  analyze.py RUNS   (from the delivery root; RUNS holds X_<case>/).  Python -I -B.  Trillion yen, nominal.
annual()/limits() are the M24y definitions (Code of claude-m24y-...); missing items stay empty, never zero."""
import csv, math, os, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Overlay"))
from closure import closure
from NativeClosure import no_payer_share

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



def save(t, name):
    t.to_csv(f"Data/{name}_M24z.csv", index=False, float_format="%.10g", lineterminator="\n"); print(name, len(t))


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
    mode = c[:2] if c[:2] in ("ZP", "ZE") else ""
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


A = {v["case"]: annual(v["case"]) for v in CASES}
B = {v["case"]: bank(v["case"]) for v in CASES}
LIM = {v["case"]: limits(v["case"]) for v in CASES}
meta = lambda v: {k: v[k] for k in ("case", "policy", "variant", "role")}
META = ["case", "policy", "variant", "role"]
cols = list(A[CASES[0]["case"]].columns)
save(pd.concat([A[v["case"]].reset_index().assign(**meta(v)) for v in CASES])[META + ["year"] + cols], "Annual_Comparison")
bcols = list(B[CASES[0]["case"]].columns)
save(pd.concat([B[v["case"]].reset_index().assign(**meta(v)) for v in CASES])[META + ["year"] + bcols], "Bank_Capital_Roll")

rows = []
for v in CASES:
    t, b = A[v["case"]], B[v["case"]]
    first = lambda s: next((y for y in Y if s[y] < 1), "")
    rows.append(dict(**meta(v),
        **{f"{n}_2055": t[n].loc[2055] for n in ("nominal_gdp", "real_gdp", "nominal_household_consumption", "government_debt", "bank_loans_nfc", "bank_equity", "nfc_loan_arrears", "nfc_wage_arrears_stock", "capital_close")},
        **{f"{n}_sum2027_55": t[n].sum(min_count=1) for n in ("nominal_gdp", "real_gdp", "real_market_consumption", "business_investment", "nfc_credit_executed", "hh_cash_disposable", "nfc_wage_unpaid_current", "row_recovery_to_nfc")},
        clearing_unpaid_to_bank_sum2028_55=b.clearing_unpaid_total.loc[2028:].sum(), no_payer_sum2028_55=b.of_which_no_payer.loc[2028:].sum(),
        first_year_capital_room_below_1=first(b.room_for_new_loans_by_capital), bank_equity_min=b.equity_close.min(),
        capital_ratio_2055=b.capital_ratio.loc[2055], max_iterations=int(t.iterations.max())))
save(pd.DataFrame(rows), "Comparison_Cumulative")

key = {(v["policy"], v["variant"]): v["case"] for v in CASES}
D = []
for p in ("SQ", "F", "N3"):
    for var, base, label in (("Z", "X", "bank_only_securities"), ("ZP", "Z", "exclude_no_payer_income"), ("ZE", "ZP", "exclude_rest_of_unpaid_income"), ("ZE", "Z", "exclude_all_unpaid_income")):
        a, b = key[(p, var)], key[(p, base)]
        D.append((A[a] - A[b]).reset_index().assign(contribution=label, case=a, minus=b, policy=p))
D = pd.concat(D)
save(D[["contribution", "case", "minus", "policy", "year"] + [x for x in cols if x != "iterations"]], "Contribution_Decomposition")

rows = []
for (p, var), c in key.items():
    if p != "SQ":
        rows.append((A[c] - A[key[("SQ", var)]]).reset_index().assign(policy=p, variant=var))
save(pd.concat(rows)[["policy", "variant", "year"] + [x for x in cols if x != "iterations"]], "Policy_Difference_Annual")

rows = []
for v in CASES:
    rows.append(closure(f"{R}/X_{v['case']}").reset_index().assign(**meta(v)))
save(pd.concat(rows)[META + ["year"] + [x for x in rows[0].columns if x not in META and x != "year"]], "Bank_Screen_Residual")

# by source code: what was accrued to FIN, paid and left unpaid (2028-55)
rows = []
for v in CASES:
    L = rd(v["case"], "ledger"); f = L[(L.payee == "FIN") & (L.payer != "FIN") & (L.year >= 2028)]
    g = f.groupby(["payer", "item"])[["accrued", "paid"]].sum().reset_index()
    g["unpaid"] = g.accrued - g.paid
    rows.append(g.assign(**meta(v)))
save(pd.concat(rows)[META + ["payer", "item", "accrued", "paid", "unpaid"]], "Income_By_Source_2028_55")

# clearing account (the source of the unpaid amounts): promised vs owed, by group and year
rows = []
for v in CASES:
    L = rd(v["case"], "ledger"); P = rd(v["case"], "repayments")
    for g, sel in (("property", lambda d: ~d["item"].str.contains("transfer")), ("transfers", lambda d: d["item"].str.contains("transfer"))):
        for y in Y:
            d = L[L.year == y]; d = d[sel(d)]; i, o = d[d.payee == "CLR"], d[d.payer == "CLR"]
            old = P[(P.year == y) & (P.payee == "CLR")]; old = old[sel(old)]
            rows.append(dict(**meta(v), year=y, group=g, owed_to_clearing=i.accrued.sum(), received=i.paid.sum(),
                             not_received_from_ROW=(i[i.payer == "ROW"].accrued - i[i.payer == "ROW"].paid).sum(),
                             not_received_domestic=(i[i.payer != "ROW"].accrued - i[i.payer != "ROW"].paid).sum(),
                             promised_by_clearing=o.accrued.sum(), paid_out=o.paid.sum(), unpaid_out=(o.accrued - o.paid).sum(),
                             promised_without_any_payer=max(0.0, o.accrued.sum() - i.accrued.sum()), old_claims_collected=old.paid.sum()))
save(pd.DataFrame(rows), "Clearing_Counterparty_Annual")

# opening screen balance sheet (end of 2027): what the earlier residual consists of
rows = []
for c in ("X0Q", "ZQ"):
    cr = rd(c, "Credit_Annual").set_index("year").loc[2027]; s = rd(c, "Sector_Book"); s = s[s.year == 2027]
    q = lambda sec, ins, side="asset": float(s[(s.sector == sec) & (s.instrument == ins)][side].sum())
    proxy = cr.loans_hh_close + cr.loans_nfc_close + cr.bonds_close + cr.reserves_close + cr.other_loans
    resid = proxy - cr.deposits_close - cr.equity_close
    bank_equity = (q("BANK", "BOND") + q("BANK", "LOAN") + q("BANK", "RESERVES") + q("BANK", "INT_RECV")
                   - q("BANK", "DEP", "liability") - q("BANK", "FUND", "liability") - q("BANK", "COUPON_CUSTODY", "liability"))
    parts = [("central_bank_JGB_counted_as_bank_asset", q("BOJ", "BOND")), ("insurer_JGB_counted_as_bank_asset", q("INS_PENSION", "BOND")),
             ("insurance_pension_reserve_liability_of_BANK_not_in_screen", q("BANK", "FUND", "liability")),
             ("coupon_custody_liability_not_in_screen", q("BANK", "COUPON_CUSTODY", "liability")),
             ("reserves_screen_minus_book", cr.reserves_close - q("BANK", "RESERVES")),
             ("equity_book_minus_screen", bank_equity - cr.equity_close), ("interest_receivable_not_in_screen", -q("BANK", "INT_RECV"))]
    for name, x in parts:
        rows.append(dict(case=c, item=name, amount=x))
    rows.append(dict(case=c, item="TOTAL_of_parts", amount=sum(x for _, x in parts)))
    rows.append(dict(case=c, item="screen_residual_assets_minus_deposits_minus_capital", amount=resid))
    rows.append(dict(case=c, item="unexplained", amount=resid - sum(x for _, x in parts)))
save(pd.DataFrame(rows), "Opening_Residual_Decomposition")
