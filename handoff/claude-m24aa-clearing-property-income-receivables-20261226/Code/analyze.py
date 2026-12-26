"""M24aa tables.  analyze.py RUNS   (from the delivery root).  Trillion yen, nominal.  Python -I -B.
annual()/bank()/limits() are the M24z definitions; a year that was not run stays absent."""
import csv, math, os, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Overlay"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Overlay"))
import closure as closure_module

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
    t.to_csv(f"Data/{name}_M24aa.csv", index=False, float_format="%.10g", lineterminator="\n"); print(name, len(t))


END = {v["case"]: int(v["end"]) for v in CASES}


def per_case(fn, c):
    """Run a per-year builder over the case's own horizon: a year that was not run stays absent, never zero."""
    global Y
    Y = list(range(2027, END[c] + 1)); closure_module.Y = Y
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
save(pd.concat([per_case(lambda c: closure_module.closure(f"{R}/X_{c}"), v["case"]).reset_index().assign(**meta(v)) for v in CASES]), "Bank_Screen_Residual")
save(pd.concat([LIM[v["case"]].assign(**meta(v)) for v in CASES]), "Investment_Credit_Limits")

# ---- all sectors: property income, cash receipts and claims ----
PROP = r"property|interest|dividend|land_rent|quasicorporate|investment_income"


def sectors(c):
    end = END[c]; L = rd(c, "ledger"); P = rd(c, "repayments")
    L = L[L.year <= end]; P = P[P.year <= end]
    L = L.assign(prop=L["item"].str.contains(PROP, regex=True), unpaid=L.accrued - L.paid)
    P = P.assign(prop=P["item"].str.contains(PROP, regex=True))
    names = sorted(set(L.payer) | set(L.payee))
    idx = pd.MultiIndex.from_product([range(2027, end + 1), names], names=["year", "sector"])
    g = lambda d, side, col: d[d.payer != d.payee].groupby(["year", side])[col].sum().rename_axis(["year", "sector"]).reindex(idx).fillna(0.0)
    o = pd.DataFrame(index=idx)
    for tag, l, p in (("property", L[L["prop"]], P[P["prop"]]), ("all", L, P)):
        o[f"{tag}_accrued_receivable"] = g(l, "payee", "accrued"); o[f"{tag}_received_current"] = g(l, "payee", "paid")
        o[f"{tag}_received_on_old_claims"] = g(p, "payee", "paid"); o[f"{tag}_accrued_payable"] = g(l, "payer", "accrued")
        o[f"{tag}_paid_current"] = g(l, "payer", "paid"); o[f"{tag}_paid_on_old_claims"] = g(p, "payer", "paid")
    o["new_unpaid_to_this_sector"] = g(L, "payee", "unpaid"); o["new_unpaid_by_this_sector"] = g(L, "payer", "unpaid")
    # cumulative unpaid less later collections.  Where CLR's unpaid is a memo (not ORIGINAL), no claim exists on it:
    memo = L[L.payer.isin(["CLR", "UNID"])] if not c.startswith("MC") else L[L.payer == "UNID"]
    o["new_unpaid_recorded_as_memo_no_claim"] = g(memo, "payee", "unpaid")
    s = lambda x: x.groupby(level="sector").cumsum()
    o["claims_stock_on_others"] = s(o.new_unpaid_to_this_sector - o.new_unpaid_recorded_as_memo_no_claim - o.all_received_on_old_claims)
    memo_by = g(memo, "payer", "unpaid")
    o["debt_stock_in_arrears"] = s(o.new_unpaid_by_this_sector - memo_by - o.all_paid_on_old_claims)
    return o.reset_index()


SEC = {v["case"]: sectors(v["case"]) for v in CASES}
save(pd.concat([SEC[v["case"]].assign(**meta(v)) for v in CASES])[META + [x for x in SEC[CASES[0]["case"]].columns]], "Sector_Income_Claims_Annual")


# ---- clearing account: counterparts, residuals, claim transitions ----
def grp(d):
    return d["item"].str.contains("transfer").map({True: "transfers", False: "property"})


rows, res = [], []
for v in CASES:
    c, end = v["case"], END[v["case"]]; L = rd(c, "ledger"); P = rd(c, "repayments")
    L = L[L.year <= end].assign(group=lambda d: grp(d)); P = P[P.year <= end].assign(group=lambda d: grp(d))
    for side, other, label in (("payee", "payer", "owes_clearing"), ("payer", "payee", "receives_from_clearing")):
        x = L[(L[side] == "CLR") & (L.year >= 2028)].groupby([other, "group"])[["accrued", "paid"]].sum()
        old = P[(P[side] == "CLR") & (P.year >= 2028)].groupby([other, "group"]).paid.sum()
        for (s, g), r in x.iterrows():
            rows.append(dict(**meta(v), years=f"2028-{end}", direction=label, sector=s, group=g, accrued=r.accrued, paid_current=r.paid,
                             unpaid_new=r.accrued - r.paid, settled_on_old_claims=old.get((s, g), 0.0)))
    for y in range(2027, end + 1):
        d = L[L.year == y]; q = P[P.year == y]
        for g in ("property", "transfers"):
            e = d[d.group == g]; i, o = e[e.payee == "CLR"], e[e.payer == "CLR"]
            res.append(dict(**meta(v), year=y, group=g, owed_to_clearing=i.accrued.sum(), received=i.paid.sum(),
                            unpaid_in=(i.accrued - i.paid).sum(), promised_by_clearing=o.accrued.sum(), paid_out=o.paid.sum(),
                            unpaid_out=(o.accrued - o.paid).sum(), promised_without_payer=max(0.0, o.accrued.sum() - i.accrued.sum()),
                            owed_without_recipient=max(0.0, i.accrued.sum() - o.accrued.sum()),
                            old_collected=q[(q.payee == "CLR") & (q.group == g)].paid.sum(),
                            old_passed_to_creditors=q[(q.payer == "CLR") & (q.group == g)].paid.sum()))
save(pd.DataFrame(rows), "Clearing_Sector_Table")
RES = pd.DataFrame(res); save(RES, "Clearing_Residual_Annual")

t = []
for v in CASES:
    if v["variant"] != "MC":
        continue
    c, end = v["case"], END[v["case"]]; L = rd(c, "ledger"); P = rd(c, "repayments")
    u = L[(L.payer == "CLR") & (L.year <= end)].assign(u=lambda d: d.accrued - d.paid).groupby(["year", "payee"]).u.sum()
    q = P[(P.payer == "CLR") & (P.year <= end)].groupby(["origin_year", "payee", "year"]).paid.sum()
    for (o, s), new in u.items():
        if new <= 1e-12:
            continue
        bal = new
        for y in range(o, end + 1):
            r = q.get((o, s, y), 0.0); first = y == o; close = bal - r
            t.append(dict(**meta(v), creditor=s, origin_year=o, year=y, open=0.0 if first else bal, new_unpaid=new if first else 0.0,
                          repaid=r, close=close)); bal = close
save(pd.DataFrame(t), "Claim_Transition")

f = [pd.read_csv(f"{R}/X_{v['case']}/clearing_basis.csv").query(f"year <= {END[v['case']]}").assign(**meta(v))
     for v in CASES if v["variant"] != "Z"]
save(pd.concat(f)[META + ["year", "part", "payer", "payee", "item", "amount"]], "Clearing_Correction_Annual")

# static split of the gap on the unchanged M24z path: the same correction applied to each year's M24z claims
os.environ["SPE_CLR_BASIS"] = "MATCHED"; os.environ.pop("SPE_CLR_PARTS", None)
import NativeClearing
rows = []
for c, pol in (("ZQ", "SQ"), ("ZF", "F"), ("ZN", "N3")):
    L = rd(c, "ledger")
    for y in range(2028, 2056):
        claims = [(r.payer, r.payee, r.item, r.accrued) for r in L[L.year == y].itertuples()]
        new, recs = NativeClearing.balance(y, claims)
        def add(part, g, promised, owed):
            rows.append(dict(case=c, policy=pol, year=y, part=part, group=g, promised_by_clearing=promised, owed_to_clearing=owed,
                             gap=promised - owed))
        for g in ("property", "transfers"):
            add("0_M24z_as_run", g, math.fsum(a for p, q, i, a in claims if p == "CLR" and NativeClearing.group(i) == g),
                math.fsum(a for p, q, i, a in claims if q == "CLR" and NativeClearing.group(i) == g))
        for _, part, p, q, i, a in recs:
            if part.startswith("RESIDUAL_unassigned"):
                continue
            g = NativeClearing.group(i)
            if p == "CLR" or q == "CLR":
                add(part, g, a if p == "CLR" else 0.0, a if q == "CLR" else 0.0)
        for g in ("property", "transfers"):
            add("9_after_correction", g, math.fsum(a for p, q, i, a in new if p == "CLR" and NativeClearing.group(i) == g),
                math.fsum(a for p, q, i, a in new if q == "CLR" and NativeClearing.group(i) == g))
x = pd.DataFrame(rows).groupby(["case", "policy", "part", "group"], as_index=False)[["promised_by_clearing", "owed_to_clearing", "gap"]].sum()
save(x.assign(years="2028-55"), "Gap_Decomposition_Static")

# ---- comparisons ----
first = lambda s, ok: next((int(y) for y, x in s.items() if ok(x)), "")
rows = []
for v in CASES:
    c, t_, b, end = v["case"], A[v["case"]], B[v["case"]], END[v["case"]]
    at = lambda n, y: t_[n].get(y, float("nan"))
    r = RES[RES.case == c]; r = r[r.year >= 2028]
    pooled = r.groupby("year")[["promised_by_clearing", "owed_to_clearing"]].sum()
    wu = t_.nfc_wage_unpaid_current
    rows.append(dict(**meta(v), end_year=end,
        first_year_nfc_deposit_below_1=first(t_.nfc_deposit, lambda x: x < 1), first_year_wage_unpaid_above_1=first(wu, lambda x: x > 1),
        **{f"{n}_{y}": at(n, y) for n in ("nominal_gdp", "real_gdp", "government_debt", "bank_equity", "nfc_deposit") for y in (2035, 2045, 2055)},
        **{f"{n}_sum2027_end": t_[n].sum(min_count=1) for n in ("nominal_gdp", "real_gdp", "nominal_household_consumption", "business_investment",
            "nfc_credit_executed", "hh_cash_disposable", "nfc_wage_unpaid_current", "row_recovery_to_nfc")},
        clearing_promised_2028_end=r.promised_by_clearing.sum(), clearing_owed_2028_end=r.owed_to_clearing.sum(),
        clearing_promised_without_payer_by_group=r.promised_without_payer.sum(), clearing_owed_without_recipient_by_group=r.owed_without_recipient.sum(),
        clearing_unpaid_out=r.unpaid_out.sum(), clearing_unpaid_in=r.unpaid_in.sum(),
        bank_clearing_unpaid_2028_end=b.clearing_unpaid_total.loc[2028:].sum(), bank_no_payer_2028_end=b.of_which_no_payer.loc[2028:].sum(),
        max_iterations=int(t_.iterations.max())))
save(pd.DataFrame(rows), "Comparison_Cumulative")

key = {(v["policy"], v["variant"]): v["case"] for v in CASES}
D = []
num = [x for x in cols if x != "iterations"]
for p in ("SQ", "F", "N3"):
    for var, base, label in (("M", "Z", "clearing_counterparts_connected"), ("MC", "M", "original_creditor_claims"),
                             ("MP", "M", "surplus_passed_to_recipients"), ("ME", "M", "exclude_unpaid_income_from_bank"),
                             ("SG", "Z", "government_part_only"), ("SR", "Z", "reinvested_earnings_part_only")):
        if (p, var) not in key:
            continue
        a, b = key[(p, var)], key[(p, base)]
        n = min(END[a], END[b])
        D.append((A[a].loc[:n, num] - A[b].loc[:n, num]).reset_index().assign(contribution=label, case=a, minus=b, policy=p))
d = (A["MQ"][num] - A["SGQ"][num] - A["SRQ"][num] + A["ZQ"][num]).reset_index().assign(contribution="interaction_of_two_parts", case="MQ", minus="SGQ+SRQ-ZQ", policy="SQ")
D = pd.concat(D + [d])
save(D[["contribution", "case", "minus", "policy", "year"] + num], "Contribution_Decomposition")

rows = []
for (p, var), c in key.items():
    if p != "SQ" and ("SQ", var) in key:
        b = key[("SQ", var)]; n = min(END[c], END[b])
        rows.append((A[c].loc[:n, num] - A[b].loc[:n, num]).reset_index().assign(policy=p, variant=var, horizon_end=n))
save(pd.concat(rows)[["policy", "variant", "horizon_end", "year"] + num], "Policy_Difference_Annual")
