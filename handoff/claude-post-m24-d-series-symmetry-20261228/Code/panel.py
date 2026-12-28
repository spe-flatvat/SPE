"""Annual causal panel of fixed/new runs.  usage: panel.py OUT.csv label=rawdir ..."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
YRS = pd.Index(range(2026, 2056), name="year")


def rd(d, n):
    p = d / (n + ".csv")
    return pd.read_csv(p, low_memory=False, keep_default_na=False, na_values=[""]) if p.exists() and p.stat().st_size > 2 else None


def yr(t):
    return t.drop_duplicates("year").set_index("year").reindex(YRS)


def one(d):
    v = yr(rd(d, "Volume_Measure_Annual")); k = yr(rd(d, "Kernel_ON_Annual")); ip = yr(rd(d, "Investment_Price_Annual"))
    cp = yr(rd(d, "Corporate_Funding_Plan")); cr = yr(rd(d, "Credit_Annual")); h = yr(rd(d, "HH_Asset_Annual"))
    cap = yr(rd(d, "Capacity_Choice")); ca = yr(rd(d, "Cash_Annual"))
    ep = rd(d, "enterprise_profit"); ep = yr(ep[ep.sector == "NFC"])
    f = rd(d, "Kernel_ON_Fiscal"); f = yr(f[f.scope == "GENERAL_GOVERNMENT"])
    fr = rd(d, "F_Rebate_Annual"); fr = yr(fr) if fr is not None else None
    r = pd.DataFrame(index=YRS)
    r["rgdp"] = v.real_gdp_constant_price; r["ngdp"] = v.gdp_nominal; r["defl"] = v.gdp_deflator_current
    r["market_vol"] = v.market_volume_constant_price; r["unmet_nom"] = v.unmet_nominal
    r["capacity"] = k.capacity; r["util"] = r.rgdp / k.capacity
    r["K_open"] = ip.capital_open; r["K_close"] = ip.capital_close; r["dep"] = ip.depreciation
    r["formation"] = ip.realised_formation
    r["firm_formation"] = ip.firm_real_formation; r["inv_authorized"] = ip.b12_real_authorized
    r["inv_wanted"] = ip.firm_real_wanted_replacement + ip.firm_real_wanted_expansion
    r["inv_financed"] = ip.firm_real_financed; r["exp_output"] = ip.firm_expected_output
    for c in ("opening", "operating_floor", "opening_discretionary", "contract_commitments", "operating_cash", "unfunded_prior_uses",
              "investment_self_funds", "maintenance_demand", "expansion_demand", "legacy_room", "credit_request", "credit_approval",
              "investment_budget", "credit_executed", "bank_liquidity_capacity", "bank_borrower_capacity", "borrower_base",
              "deposit_close", "investment"):
        r["f_" + c] = cp[c]
    r["f_binding"] = cp.credit_binding
    for c in ("os_net", "cfc", "entrepreneurial_profit", "tax_accrued", "dividend_declared", "explicit_dividend_paid",
              "retention_accrual", "property_payable_nondiv", "property_receivable", "capex"):
        r["n_" + c] = ep[c]
    r["n_deposits"] = ep.deposits_close
    r["loans_nfc"] = cr.loans_nfc_close; r["arrears_nfc"] = cr.arrears_nfc_close; r["loans_hh"] = cr.loans_hh_close
    r["bank_cap_ratio"] = cr.capital_ratio; r["bank_liq"] = cr.signed_liquidity_at_screen; r["bank_bonds"] = cr.bonds_close
    r["credit_binding"] = cr.binding
    for c in ("cash_receipts", "cash_living", "living_due", "accrual_disposable_income", "accrual_consumption", "deposit_close",
              "floor_shortfall", "living_first_debt_unpaid", "debt_first_living_unpaid"):
        r["h_" + c] = h[c]
    r["C_hh"] = k.C_hh; r["I_nom"] = k.I_nom; r["I_firm_nom"] = k.I_firm if "I_firm" in k else np.nan
    r["wage_bill"] = k.comp_total; r["P_wage"] = k.P_old_wage_bill; r["os_total"] = k.os_total
    r["gov_debt"] = f.debt_close; r["gov_interest"] = f.interest_paid; r["gov_pb"] = f.pb; r["gov_rate"] = f.effective_interest_rate
    r["gov_frame"] = f.frame_cap_nominal
    r["total_unpaid"] = ca.payables_close; r["new_unpaid"] = ca.new_unpaid
    for who in ("GOV", "ROW"):
        r[who.lower() + "_arrears"] = ca["pay_" + who].fillna(0.) if "pay_" + who in ca else 0.
    if fr is not None:
        for c in ("planned_rebate", "planned_repayment", "rebate_cash_paid", "repayment_paid", "deferred_balance", "free_cash"):
            r["F_" + c] = fr[c] if c in fr else 0.
    return r


out = []
for a in sys.argv[2:]:
    lab, path = a.split("=", 1)
    t = one(Path(path)); t.insert(0, "case", lab); out.append(t.reset_index())
pd.concat(out).to_csv(sys.argv[1], index=False)
print(len(out), "cases")
