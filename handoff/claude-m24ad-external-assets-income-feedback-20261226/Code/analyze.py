"""M24ad tables (extends the M24ac script).  analyze.py RUNS   (from the delivery root).  Trillion yen, nominal unless stated.  Python -I -B."""
import csv, sys
import pandas as pd

R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
CASES = [v for v in CASES if v["variant"] != "REG"]
META = ["case", "policy", "variant", "role"]


def rd(c, f, opt=False):
    try:
        return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        if opt:
            return None
        raise


def save(t, name):
    t.to_csv(f"Data/{name}_M24ad.csv", index=False, float_format="%.15g", lineterminator="\n"); print(name, len(t))


def yr(s):
    return s.reindex(Y).fillna(0.0)


def conversions(c):
    """Export claims extinguished by the asset-acquisition route (outside the ledger)."""
    x = rd(c, "ROW_Export_Conversions", opt=True)
    if x is None or x.empty:
        return pd.DataFrame(columns=["year", "vintage", "amount"])
    return x


def funding(c):
    x = rd(c, "ROW_Funding", opt=True)
    cols = ["issue", "coupon_paid", "principal_paid", "hh_bond_face", "coupon_overdue", "request", "bid", "agreement", "refund"]
    if x is None:
        return pd.DataFrame(0.0, index=pd.Index(Y, name="year"), columns=cols)
    return x.set_index("year")[cols].reindex(Y).fillna(0.0)


def group(item):
    if item == "exports":
        return "exports"
    if item.startswith("property_income_external_direct_dividend"):
        return "direct_dividend"
    if item.startswith("property"):
        return "other_property"
    if "transfer" in item:
        return "transfer"
    return "other"


def arrears_lines(c):
    """Year x item group x creditor: accrued, paid in year, recovered later, extinguished by acquisition, open and close stock."""
    L, P, v = rd(c, "ledger"), rd(c, "repayments"), conversions(c)
    z = rd(c, "row_servicing"); z = z[z.debtor == "ROW"].assign(group=lambda d: d["item"].map(group))
    a = L[L.payer == "ROW"].assign(group=lambda d: d["item"].map(group)).rename(columns={"payee": "creditor"})
    p = P[P.payer == "ROW"].assign(group=lambda d: d["item"].map(group)).rename(columns={"payee": "creditor"})
    k = ["year", "group", "creditor"]
    t = z.groupby(k)[["unpaid_open", "new_unpaid", "old_repaid", "unpaid_close"]].sum()
    t = t.join(a.groupby(k)[["accrued", "paid"]].sum(), how="outer").join(p.groupby(k).paid.sum().rename("recovered"), how="outer")
    if len(v):
        conv = v.assign(group="exports", creditor=v.seller).groupby(k).amount.sum().rename("extinguished_by_acquisition")
        t = t.join(conv, how="left")
    else:
        t["extinguished_by_acquisition"] = 0.0
    t = t.fillna(0.0).reset_index()
    # row_servicing closes before the acquisition step of the same year
    t["close_after_acquisition"] = t.unpaid_close - t.extinguished_by_acquisition
    return t[t.year.isin(Y)]


def walk(c):
    t = arrears_lines(c)
    return t.groupby(["year", "group"])[["unpaid_open", "accrued", "paid", "recovered", "extinguished_by_acquisition",
                                         "close_after_acquisition"]].sum().reset_index()


def age(c):
    z = rd(c, "row_servicing"); z = z[(z.debtor == "ROW")]
    v = conversions(c)
    out = []
    for y in (2035, 2045, 2055):
        s = z[z.year == y].groupby(["item", "origin"]).unpaid_close.sum()
        ex = v[v.year == y].groupby("vintage").amount.sum()
        by = s.groupby("origin").sum().sub(ex, fill_value=0.0)
        a = y - by.index
        out.append(dict(year=y, age_0=by[a == 0].sum(), age_1_2=by[(a >= 1) & (a <= 2)].sum(),
                        age_3_5=by[(a >= 3) & (a <= 5)].sum(), age_over_5=by[a > 5].sum(), total=by.sum()))
    return pd.DataFrame(out)


def row_account(c):
    """ROW's deposit account: what comes in, what goes out, what is frozen."""
    x = rd(c, "ROW_Capacity_Transactions"); x = x[x.stage != "NONCASH"]
    k = rd(c, "ROW_Capacity").set_index("year").reindex(Y)
    bs = rd(c, "Balance_Sheets"); d = bs[(bs.sector == "ROW") & (bs.instrument == "DEP")].set_index("year").reindex(Y)
    inc, out = x[x.payee == "ROW"], x[x.payer == "ROW"]
    by = lambda t, m: yr(t[m].groupby("year").cash.sum())
    imp = inc.source == "trade_import_content"
    clr = inc.payer == "CLR"
    bond = inc["item"] == "ROW_bond_issue"
    t = dict(deposit_open=d.open_asset,
             in_import_payments=by(inc, imp), in_from_clearing_property=by(inc, clr & inc["item"].str.startswith("property")),
             in_from_clearing_transfer=by(inc, clr & inc["item"].str.contains("transfer")), in_asset_sale_to_residents=by(inc, bond),
             in_other=by(inc, ~imp & ~clr & ~bond),
             out_exports_current_and_old=by(out, out["item"] == "exports"),
             out_exports_via_asset_sale=by(out, (out["item"] == "exports") & (out.stage == "CLOSE_REDEMPTION_OF_CLAIM")),
             out_coupon_and_principal=by(out, out["item"].isin(["ROW_coupon", "ROW_principal"])),
             out_property=by(out, out["item"].str.startswith("property")),
             out_transfer=by(out, out["item"].str.contains("transfer")),
             deposit_close=d.close_asset, restricted_close=k.restriction_close,
             frozen_new=k.excluded_cash, lineage_release=k.get("lin_release"), lineage_weight=k.get("lin_w"),
             clearing_to_row=k.get("lin_clr_to_row"), own_released=k.get("own_released"), own_pending=k.get("own_pending"),
             eligible_cash=k.eligible_cash, cash_residual=k.cash_reconciliation_residual)
    o = pd.DataFrame(t, index=pd.Index(Y, name="year"))
    total_in = o[[n for n in o if n.startswith("in_")]].sum(axis=1)
    total_out = o[["out_exports_current_and_old", "out_coupon_and_principal", "out_property", "out_transfer"]].sum(axis=1)
    other = yr(out.groupby("year").cash.sum()) - total_out
    o.insert(o.columns.get_loc("deposit_close"), "out_other", other)
    o["identity_residual"] = o.deposit_close - o.deposit_open - total_in + total_out + other
    return o


def external_position(c):
    """Model-consistent external claims and liabilities at year end (not an IIP: no valuation, no opening stock)."""
    z = rd(c, "row_servicing"); f = funding(c); v = conversions(c)
    bs = rd(c, "Balance_Sheets"); d = bs[(bs.sector == "ROW") & (bs.instrument == "DEP")].set_index("year").close_asset
    a = z[z.debtor == "ROW"].assign(g=lambda t: t["item"].map(group)).groupby(["year", "g"]).unpaid_close.sum().unstack().reindex(Y).fillna(0.0)
    ex = yr(v.groupby("year").amount.sum()) if len(v) else pd.Series(0.0, index=Y)
    liab = yr(z[z.creditor == "ROW"].groupby("year").unpaid_close.sum())
    n = rd(c, "ROW_Capacity_Transactions"); n = n[n.stage == "NONCASH"]
    o = pd.DataFrame(dict(
        claim_export_receivables=a.get("exports", 0.0) - ex, claim_direct_dividend_unpaid=a.get("direct_dividend", 0.0),
        claim_other_property_unpaid=a.get("other_property", 0.0), claim_transfer_and_other_unpaid=a.get("transfer", 0.0) + a.get("other", 0.0),
        claim_row_securities_held_by_households=holders(c).query("holder == 'HH'").set_index("year").closing.reindex(Y).fillna(0.0),
        claim_row_securities_held_by_nonfinancial_corporations=holders(c).query("holder == 'NFC'").set_index("year").closing.reindex(Y).fillna(0.0),
        claim_row_securities_held_by_financial_institutions=holders(c).query("holder == 'FIN'").set_index("year").closing.reindex(Y).fillna(0.0),
        liability_row_yen_deposit=d.reindex(Y),
        liability_unpaid_to_row=liab,
        memo_reinvested_earnings_accrued_from_row_noncash=yr(n[n.payer == "ROW"].groupby("year").noncash.sum()).cumsum(),
        memo_reinvested_earnings_accrued_to_row_noncash=yr(n[n.payee == "ROW"].groupby("year").noncash.sum()).cumsum()),
        index=pd.Index(Y, name="year"))
    o["net_position_cash_and_claims"] = o[[n for n in o if n.startswith("claim_")]].sum(axis=1) - o.liability_row_yen_deposit - o.liability_unpaid_to_row
    return o


# cash coupon rate by holder used in sector mode (NativeROWFunding.CASH_RATE at default settings)
CASH_RATE = {"HH": 0.958 * 0.0363 + 0.042 * 0.0343, "NFC": 0.481 * 0.04519 + 0.203 * 0.0363 + 0.316 * 0.0343,
             "FIN": 0.218 * 0.04519 + 0.782 * 0.0343}


def holders(c):
    """Year x holder: roll of residents' holdings of ROW securities."""
    cols = ["opening", "issue", "principal_paid", "valuation", "reinvested", "closing", "coupon_accrued", "netted",
            "coupon_paid", "coupon_arrears_close"]
    x = rd(c, "ROW_Bonds", opt=True)
    if x is None or x.empty:
        return pd.DataFrame(columns=["year", "holder"] + cols)
    for n in cols:
        if n not in x:
            x[n] = 0.0
    if rd(c, "ROW_Funding").get("netted") is not None:   # sector mode: the cohort file keeps no such columns
        rate = 0.0 if c == "AD_SZQ" else x.holder.map(CASH_RATE)
        x["netted"] = x.opening * rate - x.coupon_accrued
        x["reinvested"] = x.closing - x.opening - x.issue + x.principal_paid - x.valuation
    return x.groupby(["year", "holder"])[cols].sum().reset_index()


def holder_table(c):
    t = holders(c)
    k = rd(c, "Kernel_ON_Annual").set_index("year").gdp_nominal
    z = rd(c, "ROW_Funding", opt=True)
    z = None if z is None else z.set_index("year")
    rows = []
    for y in Y:
        for h in ("HH", "NFC", "FIN"):
            g = t[(t.year == y) & (t.holder == h)]
            r = {n: (g[n].sum() if len(g) else 0.0) for n in t.columns if n not in ("year", "holder")}
            free = z.at[y, h.lower() + "_free"] if z is not None and h.lower() + "_free" in z and y in z.index else None
            rows.append(dict(year=y, holder=h, **r, free_opening_cash=free,
                             roll_residual=r["opening"] + r["issue"] - r["principal_paid"] + r["valuation"] + r["reinvested"] - r["closing"]))
    return pd.DataFrame(rows)


def annual(c):
    ix = lambda f: rd(c, f).set_index("year").reindex(Y)
    k, vm, cf, cr = ix("Kernel_ON_Annual"), ix("Volume_Measure_Annual"), ix("Corporate_Funding_Plan"), ix("Credit_Annual")
    hh, ex, ca = ix("HH_Asset_Annual"), ix("External_Finance_Annual"), ix("Cash_Annual")
    L, P = rd(c, "ledger"), rd(c, "repayments")
    by = lambda d, f="accrued": yr(d.groupby("year")[f].sum())
    wg = L[(L["item"] == "wage") & (L.payer == "NFC")]; wr = P[(P["item"] == "wage") & (P.payer == "NFC")]
    allY = sorted(set(L.year))
    wstock = (wg.groupby("year").accrued.sum() - wg.groupby("year").paid.sum()).reindex(allY).fillna(0.0).cumsum() \
        - wr.groupby("year").paid.sum().reindex(allY).fillna(0.0).cumsum()
    bs = rd(c, "Balance_Sheets"); dep = bs[bs.instrument == "DEP"]
    d = lambda s: dep[dep.sector == s].set_index("year").close_asset.reindex(Y)
    g = rd(c, "Native_Government_Scopes"); sc = lambda s: g[g.scope == s].set_index("year").reindex(Y)
    w = walk(c).groupby("year")[["close_after_acquisition"]].sum()
    f = funding(c)
    acct = row_account(c)
    exp = L[(L.payer == "ROW") & (L.payee == "NFC")]; got = P[(P.payer == "ROW") & (P.payee == "NFC")]
    t = dict(
        nominal_gdp=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price, gdp_price_ratio=k.gdp_nominal / vm.real_gdp_constant_price,
        nominal_household_consumption=k.HH_consumption, real_market_consumption=vm.market_volume_constant_price,
        consumption_unmet=vm.unmet_nominal,
        hh_cash_disposable=hh.cash_receipts - hh.other_current_paid - hh.interest_paid, hh_row_coupon=f.coupon_paid,
        business_investment=k.NFC_capex, capacity=k.capacity, capital_close=k.capital_close,
        nfc_deposit=cf.deposit_close, hh_deposit=d("HH"), row_deposit=d("ROW"), row_deposit_restricted=acct.restricted_close,
        unid_deposit=d("UNID"), ss_deposit=d("SS"),
        nfc_receivable_from_row_accrued=by(exp), nfc_receivable_from_row_collected_current=by(exp, "paid"),
        nfc_receivable_from_row_collected_old=by(got, "paid"), nfc_receivable_from_row_collected_by_asset_sale=f.issue,
        row_unpaid_stock=w.close_after_acquisition.reindex(Y), row_securities_held_by_households=f.hh_bond_face,
        bank_loans_nfc=cr.loans_nfc_close, bank_equity=cr.equity_close, bank_capital_ratio=cr.capital_ratio,
        bank_capital_cap=cr.cap_capital, bank_liquidity_cap=cr.cap_liquidity,
        nfc_credit_request=cf.credit_request, nfc_credit_approved=cr.approved_nfc,
        nfc_wage_accrued=by(wg), nfc_wage_unpaid_current=by(wg) - by(wg, "paid"), nfc_wage_arrears_stock=wstock.reindex(Y),
        government_debt=sc("CENTRAL").debt_close + sc("LOCAL").debt_close,
        government_unraised=rd(c, "Government_Market").set_index("year").reindex(Y).unraised,
        fin_deposit=ca.dep_FIN, clr_deposit=d("CLR"),
        row_exports_uncollected_stock=walk(c).query("group == 'exports'").groupby("year").close_after_acquisition.sum().reindex(Y),
        row_dividend_uncollected_stock=walk(c).query("group == 'direct_dividend'").groupby("year").close_after_acquisition.sum().reindex(Y),
        row_securities_total=holders(c).groupby("year").closing.sum().reindex(Y).fillna(0.0),
        **{f"row_securities_{h}": holders(c).query("holder == @h").set_index("year").closing.reindex(Y).fillna(0.0) for h in ("HH", "NFC", "FIN")},
        row_coupon_total=f.coupon_paid,
        iterations=ca.iterations)
    return pd.DataFrame(t, index=pd.Index(Y, name="year"))


def clearing_items(c):
    L = rd(c, "ledger"); L = L[L.year >= 2028]
    L = L.assign(group=L["item"].str.contains("transfer"))
    promised = L[L.payer == "CLR"].groupby(["year", "group"]).accrued.sum()
    owed = L[L.payee == "CLR"].groupby(["year", "group"]).accrued.sum().reindex(promised.index).fillna(0.0)
    fin = L[(L.payee == "FIN") & (L.payer == "CLR")]
    out, into = L[L.payer == "CLR"], L[L.payee == "CLR"]
    bs = rd(c, "Balance_Sheets"); d = bs[(bs.sector == "CLR") & (bs.instrument == "DEP")].set_index("year").close_asset
    return dict(clearing_promised=out.accrued.sum(), clearing_unpaid_to_creditors=(out.accrued - out.paid).sum(),
                clearing_unpaid_from_debtors=(into.accrued - into.paid).sum(), bank_unpaid_from_clearing=(fin.accrued - fin.paid).sum(),
                promised_without_payer=(promised - owed).clip(lower=0).sum(), owed_without_recipient=(owed - promised).clip(lower=0).sum(),
                clearing_deposit_end=d.get(2055))


A = {v["case"]: annual(v["case"]) for v in CASES}
meta = lambda v: {k: v[k] for k in META}
cat = lambda d: pd.concat([d[v["case"]].reset_index().assign(**meta(v)) for v in CASES])
front = lambda t: t[META + ["year"] + [n for n in t.columns if n not in META + ["year"]]]
save(front(cat(A)), "Annual_Comparison")

STOCK = ["fin_deposit", "clr_deposit", "row_exports_uncollected_stock", "row_dividend_uncollected_stock",
         "row_securities_total", "row_securities_HH", "row_securities_NFC", "row_securities_FIN","nfc_deposit", "hh_deposit", "row_deposit", "row_deposit_restricted", "unid_deposit", "ss_deposit", "row_unpaid_stock",
         "row_securities_held_by_households", "bank_loans_nfc", "bank_equity", "bank_capital_ratio", "nfc_wage_arrears_stock",
         "government_debt", "capital_close", "gdp_price_ratio", "iterations"]
rows = []
for v in CASES:
    t = A[v["case"]]; dep = t.nfc_deposit
    ex = next((int(y) for y, x in dep.items() if x < 1), "")
    for n in t.columns:
        rows.append(dict(**meta(v), measure=n, y2035=t.at[2035, n], y2045=t.at[2045, n], y2055=t.at[2055, n],
                         sum_2027_2055="" if n in STOCK else t[n].sum(min_count=1), nfc_deposit_exhausted_year=ex))
save(pd.DataFrame(rows), "Comparison_Cumulative")

num = [n for n in A[CASES[0]["case"]].columns if n != "iterations"]
have = {v["case"] for v in CASES}
pairs = []
for p, s_ in (("SQ", "Q"), ("F", "F"), ("N3", "N")):
    pairs += [("final_no_payer_removal_M24ac", f"AC_C{s_}", f"K{s_}"), ("external_connection_M24ac_HH_proxy", f"AC_R{s_}", f"AC_C{s_}"),
              ("sector_connection_M24ad", f"AD_S{s_}", f"AC_R{s_}"), ("external_total_M24ad", f"AD_S{s_}", f"AC_C{s_}")]
pairs += [("own_receipts_lag_alone", "AC_LQ", "AC_CQ"), ("HH_acquisition_alone", "AC_AQ", "AC_CQ"),
          ("sector_acquisition_alone", "AD_SAQ", "AC_CQ"), ("income_return", "AD_SQ", "AD_SZQ"),
          ("no_netting_upper", "AD_SNNQ", "AD_SQ"), ("share_half", "AD_SHQ", "AD_SQ"), ("share_total", "AD_STQ", "AD_SQ"),
          ("sector_weights_FY2024", "AD_SYQ", "AD_SQ"), ("original_creditor_claims", "AD_SOQ", "AD_SQ")]
D = [(A[a][num] - A[b][num]).reset_index().assign(contribution=l, case=a, minus=b) for l, a, b in pairs if a in have and b in have]
inter = (A["AD_SQ"][num] - A["AC_CQ"][num]) - (A["AC_LQ"][num] - A["AC_CQ"][num]) - (A["AD_SAQ"][num] - A["AC_CQ"][num])
D.append(inter.reset_index().assign(contribution="interaction_lag_x_sector_acquisition", case="AD_SQ", minus="AC_CQ"))
save(pd.concat(D)[["contribution", "case", "minus", "year"] + num], "Contribution_Decomposition")

rows = []
for var in dict.fromkeys(v["variant"] for v in CASES):
    key = {v["policy"]: v["case"] for v in CASES if v["variant"] == var}
    for p in ("F", "N3"):
        if p in key and "SQ" in key:
            rows.append((A[key[p]][num] - A[key["SQ"]][num]).reset_index().assign(policy=p, variant=var))
save(pd.concat(rows)[["policy", "variant", "year"] + num], "Policy_Difference_Annual")

save(front(cat({v["case"]: row_account(v["case"]) for v in CASES})), "ROW_Account_Annual")
save(front(cat({v["case"]: external_position(v["case"]) for v in CASES})), "External_Position_Annual")
W = {v["case"]: walk(v["case"]) for v in CASES}
save(front(pd.concat([W[v["case"]].assign(**meta(v)) for v in CASES])), "ROW_Arrears_Walk")
save(front(pd.concat([age(v["case"]).assign(**meta(v)) for v in CASES])), "ROW_Arrears_Age")

rows = []
for v in CASES:
    t = arrears_lines(v["case"]); t = t[t.year >= 2028]
    g = t.groupby(["group", "creditor"])[["accrued", "paid", "recovered", "extinguished_by_acquisition"]].sum()
    g["uncollected"] = g.accrued - g.paid - g.recovered - g.extinguished_by_acquisition
    rows.append(g.reset_index().assign(first_year=2028, last_year=2055, **meta(v)))
save(front(pd.concat(rows).assign(year=2055)).drop(columns="year"), "ROW_Uncollected_Reconciliation")

save(pd.DataFrame([dict(**meta(v), first_year=2028, last_year=2055, **clearing_items(v["case"])) for v in CASES]), "Clearing_Open_Items")
save(front(cat({v["case"]: funding(v["case"]) for v in CASES})), "Asset_Acquisition_Annual")
save(front(cat({v["case"]: holder_table(v["case"]).set_index("year") for v in CASES})), "Sector_External_Assets")

# ---- model flows next to the published statistics (different definitions; a reading aid, not a calibration) ----
def flows(c):
    """Cash-basis claims on ROW accrued in the year minus ROW's receipts from residents (reinvested earnings excluded)."""
    L = rd(c, "ledger"); L = L[~L["item"].str.contains("reinvested")]
    k = rd(c, "Kernel_ON_Annual").set_index("year").gdp_nominal.reindex(Y)
    due = yr(L[L.payer == "ROW"].groupby("year").accrued.sum()); got = yr(L[L.payee == "ROW"].groupby("year").accrued.sum())
    f = funding(c)
    return pd.DataFrame(dict(nominal_gdp=k, row_cash_obligations_accrued=due, row_receipts_from_residents_accrued=got,
                             current_account_analogue=due - got, asset_acquisition=f.issue, row_coupon=f.coupon_paid,
                             current_account_analogue_pct_gdp=100 * (due - got) / k, asset_acquisition_pct_gdp=100 * f.issue / k),
                        index=pd.Index(Y, name="year"))


save(front(cat({v["case"]: flows(v["case"]) for v in CASES})), "External_Flow_Annual")
