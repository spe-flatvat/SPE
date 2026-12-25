"""Sensitivity summary.  Usage: summarize_m24.py (run from the delivery root).  Reads Data/Annual_Comparison_M25.csv, writes Data/Sensitivity_Summary_M25.csv.
Missing values stay empty.  Ratios are descriptive; no causal claim."""
import pandas as pd, numpy as np
d = pd.read_csv("Data/Annual_Comparison_M25.csv")
rows = []
def at(x, y, col):
    s = x[x.year == y][col]
    return float(s.iloc[0]) if len(s) and pd.notna(s.iloc[0]) else np.nan
for (case, prof), x in d.groupby(["case", "profile"], sort=False):
    zero = x[(x.year >= 2030) & (x.bank_liquidity_cap <= 0)]
    nfc = x[(x.year >= 2030) & (x.nfc_deposit < 1)]
    rows.append(dict(case=case, profile=prof, policy=x.policy.iloc[0],
        real_gdp_2037=at(x, 2037, "gdp_real"), real_gdp_2042=at(x, 2042, "gdp_real"), real_gdp_2055=at(x, 2055, "gdp_real"),
        nominal_gdp_2038=at(x, 2038, "gdp_nominal"), nominal_gdp_2042=at(x, 2042, "gdp_nominal"), nominal_gdp_2055=at(x, 2055, "gdp_nominal"),
        hh_consumption_2038=at(x, 2038, "hh_consumption"), hh_consumption_2042=at(x, 2042, "hh_consumption"), hh_cash_income_2042=at(x, 2042, "hh_cash_income_Yd"),
        bank_liquidity_cap_2036=at(x, 2036, "bank_liquidity_cap"), bank_liquidity_cap_2038=at(x, 2038, "bank_liquidity_cap"), bank_liquidity_cap_2042=at(x, 2042, "bank_liquidity_cap"),
        first_year_bank_liquidity_cap_zero=(int(zero.year.min()) if len(zero) else np.nan), first_year_nfc_deposit_below_1=(int(nfc.year.min()) if len(nfc) else np.nan),
        nominal_tax_2042=at(x, 2042, "nominal_tax"), gov_debt_gg_2055=at(x, 2055, "gov_debt_gg"),
        unfunded_central_local_sum_2030_2042=float(x[x.year.between(2030, 2042)].gov_unfunded_central_local.sum()), all_new_unpaid_2038=at(x, 2038, "all_new_unpaid"),
        row_debtor_close_2055=at(x, 2055, "row_debtor_close")))
s = pd.DataFrame(rows)
sq = s[s.policy == "SQ"].set_index("profile").real_gdp_2055
s["real_gdp_2055_ratio_to_SQ_same_profile"] = [r.real_gdp_2055 / sq[r.profile] for r in s.itertuples()]
s.to_csv("Data/Sensitivity_Summary_M25.csv", index=False, float_format="%.10g")
print(s[["case", "profile", "real_gdp_2055", "bank_liquidity_cap_2038", "first_year_bank_liquidity_cap_zero", "first_year_nfc_deposit_below_1", "real_gdp_2055_ratio_to_SQ_same_profile"]].round(3).to_string())
