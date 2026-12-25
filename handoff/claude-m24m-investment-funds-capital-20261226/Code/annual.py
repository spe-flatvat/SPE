"""M24m annual tracking: firm funds, payments and unpaid bills, investment, capital and capacity, bank liquidity.
annual.py RUNS  (from the delivery root).  Missing values stay empty."""
import sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import PURCHASES, Y, rd, cases, is_run
R = sys.argv[1]; new, old, ALL = cases()
GROUPS = dict(wages=("wage", "employer_contribution"), taxes=("corporate_tax", "consumption_tax", "other_production_tax", "import_consumption_tax"),
              interest=("direct_loan_interest", "property_income_paid"), dividends=("profit_linked_dividend",))
def group(item):
    if item.startswith("capex_purchase"): return "capex_import"
    if "import_content" in item: return "import_content"
    for g, names in GROUPS.items():
        if item in names: return g
    return "other"
tabs = dict(Firm_Funds=[], Firm_Payments=[], Investment_Capital=[], Bank_Liquidity=[])
for c, v in ALL.items():
    if not is_run(v): continue
    k = rd(R, c, "Kernel_ON_Annual").set_index("year").reindex(Y); p = rd(R, c, "Corporate_Funding_Plan").set_index("year").reindex(Y)
    L = rd(R, c, "ledger"); L = L[(L.year >= 2027)]; n = rd(R, c, "noncash"); U = rd(R, c, "unpaid_lines"); rp = rd(R, c, "repayments"); tx = rd(R, c, "Transactions")
    ca = rd(R, c, "Cash_Annual").set_index("year"); cr = rd(R, c, "Credit_Annual").set_index("year").reindex(Y)
    z = lambda col: k[col] if col in k else pd.Series(float("nan"), index=Y)
    s = lambda d, col="amount": d.groupby("year")[col].sum().reindex(Y).fillna(0.0)
    mine = L[L.payer == "NFC"]; ret = mine[~mine["item"].str.startswith(PURCHASES)]
    retained = s(ret, "accrued") - s(ret, "paid")
    noncash = s(n[n.payee == "NFC"]) - s(n[n.payer == "NFC"])
    base = dict(case=c, policy=v["policy"], year=Y)
    gap = z("INV_cash_gap_ledger") if "INV_cash_gap_ledger" in k else z("D_nfc_cash_gap")
    tabs["Firm_Funds"].append(pd.DataFrame(dict(**base, internal_funds=k.F_IF, cash_flow_adjustment=gap, of_which_unpaid_bills_retained=retained, noncash_receipts_in_internal_funds=noncash,
        operating_cash_used_for_investment=p.operating_cash, deposit_open=p.opening, operating_floor=p.operating_floor, commitments_principal_etc=p.contract_commitments,
        own_funds_for_investment=p.investment_self_funds, unapproved_borrowing_room=p.legacy_room, credit_requested=p.credit_request, credit_approved=p.credit_approval, credit_executed=p.credit_executed,
        investment_budget=p.investment_budget, borrowing_planned=k.F_borrow_plan, borrowing_planned_above_executed=(k.F_borrow_plan - p.credit_executed).clip(lower=0.0), deposit_close=p.deposit_close), index=Y))
    pay = {"case": c, "policy": v["policy"], "year": Y}
    mine = mine.assign(g=mine["item"].map(group)); u = U[U.payer == "NFC"].assign(g=U[U.payer == "NFC"]["item"].map(group))
    for g in ("wages", "taxes", "interest", "dividends", "import_content", "capex_import", "other"):
        pay[f"accrued_{g}"] = s(mine[mine.g == g], "accrued"); pay[f"paid_{g}"] = s(mine[mine.g == g], "paid"); pay[f"unpaid_{g}"] = s(u[u.g == g], "unpaid")
    pay["old_arrears_paid"] = s(rp[rp.payer == "NFC"], "paid"); pay["principal_repaid"] = cr.principal_nfc; pay["principal_arrears_close"] = cr.arrears_nfc_close
    tabs["Firm_Payments"].append(pd.DataFrame(pay, index=Y))
    sh = k.D_business_share
    own = s(tx[(tx.payer == "NFC") & (tx.payee == "NFC") & (tx["item"] == "capex_purchase")], "amount_nominal_trn")
    vm = rd(R, c, "Volume_Measure_Annual").set_index("year").reindex(Y)
    ip = rd(R, c, "Investment_Price_Annual").set_index("year").reindex(Y)
    tabs["Investment_Capital"].append(pd.DataFrame(dict(**base, replacement_wanted=p.maintenance_demand, expansion_wanted=p.expansion_demand, investment_budget=p.investment_budget,
        replacement_ordered=k.F_fin_repl * sh, expansion_ordered=k.F_fin_exp * sh, orders_above_budget=(k.F_fin_repl * sh + k.F_fin_exp * sh - p.investment_budget).clip(lower=0.0),
        funded_replacement_shift_from_consumption=z("native_replacement_transfer"), business_investment=k.I_firm, own_account_supply=own, unpaid_investment_orders_removed=z("cash_delivery_unpaid_capital_orders"),
        investment_price=ip.investment_price, business_investment_real=k.capital_firm_real, total_formation_real=k.capital_formation_gross_real, depreciation_real=k.b10_depreciation,
        capital_open=k.capital_open, capital_close=k.capital_close, capacity=k.capacity, real_gdp=vm.real_gdp_constant_price, nominal_gdp=k.gdp_nominal, fill_ratio=k.RAT_scale), index=Y))
    tabs["Bank_Liquidity"].append(pd.DataFrame(dict(**base, lending_room_from_liquidity=cr.cap_liquidity, liquidity_ratio=cr.liquidity_ratio, capital_ratio=cr.capital_ratio, firm_credit_demand=cr.demand_nfc,
        firm_credit_approved=cr.approved_nfc, firm_loans_close=cr.loans_nfc_close, financial_sector_deposit=ca.dep_FIN.reindex(Y), binding=cr.binding), index=Y))
for name, t in tabs.items():
    pd.concat(t).to_csv(f"Data/{name}_M24m.csv", index=False, float_format="%.10g")
    print(name, len(pd.concat(t)))
