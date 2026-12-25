"""Summaries for M24 (run from the delivery root).  Reads Data/Annual_Comparison_M24.csv.  Descriptive only; no causal claim.
Writes Data/Control_Summary_M24.csv (per case key figures), Data/F_minus_SQ_Annual_M24.csv (F-SQ by year for REF), Data/Law_Definition_Sensitivity_M24.csv (LAW vs LAW_YEAR vs OFF)."""
import pandas as pd, numpy as np
d = pd.read_csv("Data/Annual_Comparison_M24.csv"); d["g"] = d.profile.str.split("_").str[0]; d["var"] = d.profile.str.split("_", n=1).str[1]
def at(x, y, c):
    s = x[x.year == y][c]; return float(s.iloc[0]) if len(s) and pd.notna(s.iloc[0]) else np.nan
rows = []
for (case, g, v, pol), x in d.groupby(["case", "g", "var", "policy"], sort=False):
    z = x[(x.year >= 2030) & (x.bank_liquidity_cap <= 0)]; n = x[(x.year >= 2030) & (x.nfc_deposit < 1)]
    w = x[x.year.between(2037, 2042)]
    rows.append(dict(case=case, policy=pol, growth=g, variant=v, real_gdp_2037=at(x, 2037, "gdp_real"), real_gdp_2042=at(x, 2042, "gdp_real"), real_gdp_2055=at(x, 2055, "gdp_real"),
        max_real_gdp_drop_2037_42_pct=100 * (w.gdp_real.min() / at(x, 2037, "gdp_real") - 1), nominal_tax_2033=at(x, 2033, "nominal_tax"), nominal_tax_2055=at(x, 2055, "nominal_tax"),
        nominal_tax_sum_2027_2055=float(x.nominal_tax.sum()), gov_debt_gg_2042=at(x, 2042, "gov_debt_gg"), gov_debt_gg_2055=at(x, 2055, "gov_debt_gg"),
        unfunded_sum_2030_2042=float(x[x.year.between(2030, 2042)].gov_unfunded_central_local.sum()), hh_consumption_2042=at(x, 2042, "hh_consumption"), hh_consumption_2055=at(x, 2055, "hh_consumption"),
        first_year_bank_liquidity_cap_zero=(int(z.year.min()) if len(z) else np.nan), first_year_nfc_deposit_below_1=(int(n.year.min()) if len(n) else np.nan)))
s = pd.DataFrame(rows); s.to_csv("Data/Control_Summary_M24.csv", index=False, float_format="%.10g", lineterminator="\n")
out = []
for g in ("0", "M05"):
    for y in range(2027, 2056):
        r = {"growth": g, "year": y}
        for v in ("gdp_real", "gdp_nominal", "nominal_tax", "hh_consumption", "hh_cash_income_Yd", "nfc_capex", "gov_debt_gg", "gov_unfunded_central_local", "gov_payable_close", "bank_liquidity_cap", "nfc_deposit", "row_debtor_close", "export_order", "all_new_unpaid", "tax_rate_standard", "tax_rate_food"):
            a = d[(d.g == g) & (d["var"] == "REF") & (d.policy == "F") & (d.year == y)][v]; b = d[(d.g == g) & (d["var"] == "REF") & (d.policy == "SQ") & (d.year == y)][v]
            r["F_" + v] = float(a.iloc[0]); r["SQ_" + v] = float(b.iloc[0]); r["F_minus_SQ_" + v] = float(a.iloc[0]) - float(b.iloc[0])
        out.append(r)
pd.DataFrame(out).to_csv("Data/F_minus_SQ_Annual_M24.csv", index=False, float_format="%.8g", lineterminator="\n")
lw = s[s.variant.isin(["REF", "LAW", "LAWYEAR"]) & s.policy.isin(["SQ", "N3"])].sort_values(["policy", "growth", "variant"])
lw.to_csv("Data/Law_Definition_Sensitivity_M24.csv", index=False, float_format="%.10g", lineterminator="\n")
pd.set_option("display.width", 250)
print(s[["case", "policy", "growth", "variant", "real_gdp_2042", "real_gdp_2055", "max_real_gdp_drop_2037_42_pct", "nominal_tax_sum_2027_2055", "gov_debt_gg_2055", "first_year_bank_liquidity_cap_zero"]].round(1).to_string())
