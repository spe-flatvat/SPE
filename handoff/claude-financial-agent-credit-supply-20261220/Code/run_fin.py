"""usage: run_fin.py <Data> <Results>"""
import sys, pandas as pd, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import fin_credit as fc
D, O = sys.argv[1:3]
d = pd.read_csv(D + "/FIN_Annual_Inputs.csv").set_index("year"); het = pd.read_csv(D + "/BOJ_Heterogeneity_2026Q1.csv"); sna = pd.read_csv(D + "/SNA_FIN_Income_FY2024.csv").set_index("item").value_trn
H = lambda sub, it: float(het[(het.subsector.str.startswith(sub)) & (het["item"].str.startswith(it))].value_trn.iloc[0])
bank_dep = H("BANK", "A/L"); bank_res_proxy = H("BOJ", "Ab/L"); fin_assets = H("FIN_ALL", "Z/A"); fin_eq = H("FIN_ALL", "Ea/L")
sigma = d.deposits_fin[2026] / bank_dep                                    # scale BOJ bank stocks to model FIN deposits (assumption)
res0 = bank_res_proxy * sigma
assets0 = d.loans_hh[2026] + d.loans_nfc[2026] + d.loans_other_borrowers[2026] + d.bonds_fin[2026] + res0
eq_ratio = fin_eq / fin_assets; eq0 = eq_ratio * assets0
liq0 = res0 / d.deposits_fin[2026]
pd.DataFrame([dict(item="scale_sigma_model_deposits_over_BOJ_bank_deposits", value=sigma), dict(item="reserves_open_scaled_trn", value=res0), dict(item="equity_proxy_ratio_FIN_equity_liab_over_assets_BOJ", value=eq_ratio),
              dict(item="equity_proxy_open_trn", value=eq0), dict(item="model_assets_open_trn", value=assets0), dict(item="liquidity_ratio_open_reserves_over_deposits", value=liq0),
              dict(item="BOJ_bank_loans_over_deposits", value=H("BANK", "C/A") / bank_dep), dict(item="BOJ_bank_liquid_over_deposits", value=(H("BANK", "A/A") + H("BANK", "D/A")) / bank_dep),
              dict(item="model_loans_over_deposits_2026", value=(d.loans_hh[2026] + d.loans_nfc[2026]) / d.deposits_fin[2026])]).to_csv(O + "/FIN_Opening_Proxies.csv", index=False)
rate_hh = (d.direct_loan_interest_hh / d.loans_hh.shift(1)).loc[2027:].mean(); rate_nfc = (d.direct_loan_interest_nfc / d.loans_nfc.shift(1)).loc[2027:].mean()
rate_dep = ((d.direct_deposit_interest_hh + d.direct_deposit_interest_nfc) / d.deposits_fin.shift(1)).loc[2027:].mean()
BASE = dict(k_min=0.5 * eq_ratio, liq_min=0.5 * liq0, rate_hh=rate_hh, rate_nfc=rate_nfc, rate_dep=rate_dep)
CASES = {"F0_existing_frame": dict(existing_credit_frame_on=True), "F1_fin_fund_link": dict(existing_credit_frame_on=True), "F2_credit_constraint": {}, 
         "S1_tight_capital": dict(k_min=eq_ratio), "S2_tight_liquidity": dict(liq_min=liq0)}
rows = []
for c, p in CASES.items():
    pp = {**BASE, **p}
    if c == "F0_existing_frame": pp.update(k_min=0.0, liq_min=0.0)                     # no FIN capital/liquidity constraint, as in the existing core
    s = fc.initial_state(eq0, res0, d.deposits_fin[2026], d.loans_hh[2026], d.loans_nfc[2026], d.bonds_fin[2026]); sess = fc.Session(pp, s)
    for y in range(2027, 2056):
        x = dict(d_loans_hh_exist=d.loans_hh[y] - d.loans_hh[y - 1], d_loans_nfc_exist=d.loans_nfc[y] - d.loans_nfc[y - 1], d_bonds_exist=d.bonds_fin[y] - d.bonds_fin[y - 1],
                 d_deposits_exist=d.deposits_fin[y] - d.deposits_fin[y - 1], cash_net_fin=d.FINL_cash_net[y], retention_fin=d.FIN_retention_accrual[y], div_declared_fin=d.FIN_dividend_declared[y],
                 demand_hh=0.0, demand_nfc=(d.F_unfunded[y] if c in ("F2_credit_constraint", "S1_tight_capital", "S2_tight_liquidity") else 0.0),
                 hh_income=d.HH_disposable[y], nfc_base=d.NFC_after_tax_profit[y] + d.NFC_cfc[y], hh_funds=d.HH_cash_resource[y], nfc_funds=max(0.0, d.NFC_after_tax_profit[y] + d.NFC_cfc[y]))
        sess.trial(y, x); o = sess.commit(); o.update(year=y, case=c); rows.append(o)
A = pd.DataFrame(rows); A.to_csv(O + "/FIN_Credit_Scenarios_Annual.csv", index=False)
b = A[A.case == "F0_existing_frame"].set_index("year"); dl = []
for c in CASES:
    a = A[A.case == c].set_index("year"); z = pd.DataFrame({"year": a.index, "case": c})
    for col in ("approved_total", "deposits_close", "loans_nfc_close", "equity_close", "reserves_close", "dividends_paid", "capital_ratio", "liquidity_ratio", "arrears_close", "provision"): z["d_" + col] = (a[col] - b[col]).values
    dl.append(z)
pd.concat(dl).to_csv(O + "/FIN_Credit_Delta_vs_F0.csv", index=False)
sm = []
for c in CASES:
    a = A[A.case == c].set_index("year")
    sm.append(dict(case=c, demand_total=a.demand_nfc.sum() + a.demand_hh.sum(), approved_total=a.approved_total.sum(), rejected_total=a.rejected.sum(), years_demand=int(((a.demand_nfc + a.demand_hh) > 0).sum()),
                   years_binding_capital=int((a.binding == "capital").sum()), years_binding_liquidity=int((a.binding == "liquidity").sum()), years_binding_borrower=int((a.binding == "borrower").sum()),
                   min_capital_ratio=a.capital_ratio.min(), min_liquidity_ratio=a.liquidity_ratio.min(), end_equity=a.equity_close.iloc[-1], end_reserves=a.reserves_close.iloc[-1], end_deposits=a.deposits_close.iloc[-1],
                   cum_dividends_paid=a.dividends_paid.sum(), end_dividends_payable=a.dividends_payable_close.iloc[-1], end_arrears=a.arrears_close.iloc[-1], cum_provision=a.provision.sum()))
pd.DataFrame(sm).to_csv(O + "/FIN_Credit_Summary.csv", index=False)
# --- income attribution (diagnostic, fixed input; no new money) ---
i = lambda k: float(sna[k])
tot = i("prop_paid_total"); cls = dict(interest=i("interest_paid"), dividends=i("dividends_paid") + i("quasi_withdrawals_paid"), fdi_reinvested=i("fdi_reinvested_paid"),
        invest_income_policyholders=i("invest_inc_policyholders"), invest_income_pension=i("invest_inc_pension"), invest_income_fund=i("invest_inc_fund_investors"), rent=i("rent_paid"))
hh_share = {"invest_income_policyholders": {"HH": 1.0}, "invest_income_pension": {"HH": 1.0}, "fdi_reinvested": {"ROW": 1.0}}
rows = []; chk = []
for y in range(2027, 2056):
    paid = d.fin_property_paid_clr[y] + d.direct_deposit_interest_hh[y] + d.direct_deposit_interest_nfc[y] + d.gg_interest_from_fin[y]
    att = fc.attribute(paid, cls, hh_share)
    for (c, h), v in att.items(): rows.append(dict(year=y, income_class=c, holder=h, amount=v))
    chk.append(dict(year=y, paid=paid, sum_attributed=sum(att.values()), hh_attributed=sum(v for (c, h), v in att.items() if h == "HH"), hh_prop_received_model=d.hh_property_received_clr[y] + d.direct_deposit_interest_hh[y]))
at = pd.DataFrame(rows); at.to_csv(O + "/FIN_Income_Attribution.csv", index=False); ck = pd.DataFrame(chk); ck["hh_attributed_share_of_hh_model_receipts"] = ck.hh_attributed / ck.hh_prop_received_model
ck["sna_hh_other_investment_income_fy2024_scaled"] = i("hh_other_investment_income") / 642.4147 * d.gdp_nominal.loc[2027:].values
ck.to_csv(O + "/FIN_Income_Attribution_Check.csv", index=False)
print(pd.DataFrame(sm).round(3).T.to_string()); print(ck.round(2).iloc[[0, 14, 28]].to_string())
