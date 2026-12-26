"""M24w tables.  analyze.py RUNS   (from the delivery root).  Python -I -B.  Trillion yen, nominal unless stated.
Every column comes from the run's own output files; missing items are left empty (never filled with zero)."""
import csv, sys
import pandas as pd
R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))


def annual(c):
    rd = lambda f: pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
    ix = lambda f: rd(f).set_index("year").reindex(Y)
    k, vm, cf, cr = ix("Kernel_ON_Annual"), ix("Volume_Measure_Annual"), ix("Corporate_Funding_Plan"), ix("Credit_Annual")
    hh, ex, ca = ix("HH_Asset_Annual"), ix("External_Finance_Annual"), ix("Cash_Annual")
    L = rd("ledger"); P = rd("repayments")
    by = lambda d, f="accrued": d.groupby("year")[f].sum().reindex(Y).fillna(0.0)   # an absent ledger line is a true zero
    wg = L[(L["item"] == "wage") & (L.payer == "NFC")]
    wr = P[(P["item"] == "wage") & (P.payer == "NFC")]
    # arrears stock needs 2026 as well: cumulative (current unpaid - old arrears repaid)
    allY = sorted(set(L.year))
    stock = (wg.groupby("year").accrued.sum() - wg.groupby("year").paid.sum()).reindex(allY).fillna(0.0).cumsum() \
        - wr.groupby("year").paid.sum().reindex(allY).fillna(0.0).cumsum()
    other = L[(L.payer == "NFC") & (L.payee != "NFC") & (~L["item"].str.startswith("capex_purchase"))]
    t = dict(
        nominal_gdp=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price,
        nominal_household_consumption=k.HH_consumption, nominal_market_consumption=vm.market_consumption_nominal,
        real_market_consumption=vm.market_volume_constant_price,
        consumption_target=vm.money_target, consumption_unmet=vm.unmet_nominal,
        hh_cash_receipts=hh.cash_receipts, hh_cash_disposable=hh.cash_receipts - hh.other_current_paid - hh.interest_paid,
        hh_accrual_disposable=k.HH_disposable, hh_deposit=hh.deposit_close, hh_borrow_plan=k.HH_borrow_plan,
        nfc_wage_accrued=by(wg), nfc_wage_paid=by(wg, "paid"), nfc_wage_unpaid_current=by(wg) - by(wg, "paid"),
        nfc_wage_arrears_stock=stock.reindex(Y), nfc_other_unpaid_current=by(other) - by(other, "paid"),
        nfc_cash_receipts_current=by(L[(L.payee == "NFC") & (L.payer != "NFC")], "paid"),
        nfc_cash_receipts_old=by(P[(P.payee == "NFC") & (P.payer != "NFC")], "paid"),
        nfc_cash_paid_current=by(L[(L.payer == "NFC") & (L.payee != "NFC")], "paid"),
        row_recovery_to_nfc=ex.export_old_recovery,
        nfc_deposit=cf.deposit_close, nfc_operating_cash=cf.operating_cash, nfc_investment_self_funds=cf.investment_self_funds,
        nfc_investment_budget=cf.investment_budget, business_investment=k.NFC_capex, firm_investment_order=k.I_firm,
        capital_close=k.capital_close, capacity=k.capacity,
        nfc_credit_request=cf.credit_request, nfc_credit_approved=cf.credit_approval, nfc_credit_executed=cf.credit_executed,
        nfc_principal_due=cr.scheduled_nfc, nfc_principal_paid=cr.principal_nfc, nfc_loan_arrears=cr.arrears_nfc_close,
        bank_loans_nfc=cr.loans_nfc_close, bank_liquidity_capacity=cr.cap_liquidity, boj_facility_interest=cr.facility_interest,
        government_debt=None, government_unpaid=None, iterations=ca.iterations)
    n = rd("Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year").reindex(Y)
    g = rd("Native_Government_Scopes"); sc = lambda s: g[g.scope == s].set_index("year").reindex(Y)
    t["government_debt"] = sc("CENTRAL").debt_close + sc("LOCAL").debt_close
    t["government_unpaid"] = pool.payables_close
    return pd.DataFrame(t, index=pd.Index(Y, name="year"))


FLOW = """nominal_gdp real_gdp nominal_household_consumption nominal_market_consumption real_market_consumption hh_cash_receipts
hh_cash_disposable hh_accrual_disposable hh_borrow_plan nfc_wage_accrued nfc_wage_paid nfc_wage_unpaid_current nfc_other_unpaid_current
nfc_cash_receipts_current nfc_cash_receipts_old nfc_cash_paid_current row_recovery_to_nfc business_investment firm_investment_order
nfc_credit_executed nfc_principal_paid boj_facility_interest consumption_unmet""".split()
STOCK = """nfc_wage_arrears_stock nfc_deposit hh_deposit bank_loans_nfc bank_liquidity_capacity capital_close nfc_loan_arrears
government_debt government_unpaid""".split()


def save(t, name):
    t.to_csv(f"Data/{name}_M24w.csv", index=False, float_format="%.10g"); print(name, len(t))


A = {v["case"]: annual(v["case"]) for v in CASES}
meta = lambda v: {k: v[k] for k in ("case", "policy", "variant", "employer", "inkind")}
save(pd.concat([A[v["case"]].reset_index().assign(**meta(v)) for v in CASES])[["case", "policy", "variant", "employer", "inkind", "year"] + list(A[CASES[0]["case"]].columns)], "Annual_Comparison")


def cum(t):
    r = {f + "_sum2027_55": t[f].sum(min_count=1) for f in FLOW}
    r.update({f + "_sum2027_45": t[f].loc[2027:2045].sum(min_count=1) for f in FLOW})   # before the liquidity / borrower limits bind
    r.update({f + "_2055": t[f].loc[2055] for f in STOCK})
    return r


save(pd.DataFrame([dict(**meta(v), **cum(A[v["case"]])) for v in CASES]), "Comparison_Cumulative")

# contribution of each step: annual and 2040-42, same policy, same employer end and in-kind method
key = {(v["policy"], v["variant"], v["employer"], v["inkind"]): v["case"] for v in CASES}
D = []
for (p, var, emp, ink), c in key.items():
    for var2, base, label in (("RETAINED", "BASE", "retained_unpaid_excluded"), ("NONCASH", "BASE", "noncash_excluded_alone"),
                              ("W", "BASE", "W_minus_base"), ("W", "RETAINED", "noncash_added_to_retained"), ("WC", "W", "boj_facility_added_to_W")):
        if var == var2 and (p, base, emp, ink) in key:
            b = key[(p, base, emp, ink)]
            d = A[c] - A[b]
            D.append(d.reset_index().assign(contribution=label, case=c, minus=b, policy=p, employer=emp, inkind=ink))
D = pd.concat(D)[["contribution", "case", "minus", "policy", "employer", "inkind", "year"] + list(A[CASES[0]["case"]].columns)]
save(D.drop(columns=["iterations"]), "Contribution_Decomposition")

# 2040-42 change against 2039, within one case
rows = []
ITEMS = """nominal_household_consumption real_market_consumption hh_cash_disposable nfc_wage_paid nfc_wage_unpaid_current business_investment
nfc_credit_executed nfc_principal_paid row_recovery_to_nfc real_gdp""".split()
for v in CASES:
    t = A[v["case"]]
    for y in (2040, 2041, 2042):
        rows.append(dict(**meta(v), year=y, **{i + "_vs2039": t[i].loc[y] - t[i].loc[2039] for i in ITEMS}))
save(pd.DataFrame(rows), "Change_2040_2042_vs2039")

# household cash bridge, 2039 to 2040-42: wage paid / other receipts / taxes and premiums / interest
rows = []
for v in CASES:
    t = A[v["case"]]
    for y in (2040, 2041, 2042):
        dw = t.nfc_wage_paid.loc[y] - t.nfc_wage_paid.loc[2039]; dr = t.hh_cash_receipts.loc[y] - t.hh_cash_receipts.loc[2039]
        dd = t.hh_cash_disposable.loc[y] - t.hh_cash_disposable.loc[2039]
        rows.append(dict(**meta(v), year=y, cash_disposable_change=dd, of_which_nfc_wage_paid=dw, of_which_other_receipts=dr - dw,
                         of_which_taxes_premiums_interest=dd - dr))
save(pd.DataFrame(rows), "HH_Cash_Bridge_2040_2042")

# policy differences against the SQ of the same variant
rows = []
for (p, var, emp, ink), c in key.items():
    if p != "SQ" and ("SQ", var, emp, ink) in key:
        d = A[c] - A[key[("SQ", var, emp, ink)]]
        rows.append(d.reset_index().assign(policy=p, variant=var, employer=emp, inkind=ink))
P = pd.concat(rows)[["policy", "variant", "employer", "inkind", "year"] + [x for x in A[CASES[0]["case"]].columns if x != "iterations"]]
save(P, "Policy_Difference_Annual")
