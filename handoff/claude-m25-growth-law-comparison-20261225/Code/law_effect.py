"""LAW effect table: (LAW ON) - (LAW OFF) at the same growth path and policy.  Run from the delivery root.  Reads Data/Annual_Comparison_M25.csv, writes Data/LAW_Effect_M25.csv.
Only pairs for which both runs exist are written; nothing is imputed."""
import pandas as pd, numpy as np
d = pd.read_csv("Data/Annual_Comparison_M25.csv")
d["g"] = d.profile.str.split("_").str[1]; d["law"] = d.profile.str.split("_").str[2]
cols = ["gdp_real", "gdp_nominal", "hh_consumption", "hh_cash_income_Yd", "nominal_tax", "gov_unfunded_central_local", "gov_debt_gg", "nfc_deposit", "bank_liquidity_cap", "row_debtor_close", "tax_rate_food"]
rows = []
for (g, pol), x in d.groupby(["g", "policy"]):
    on = x[x.law == "LAW"].set_index("year"); off = x[x.law == "OFF"].set_index("year")
    if not len(on) or not len(off): continue
    for y in (2027, 2028, 2029, 2030, 2037, 2038, 2042, 2055):
        if y in on.index and y in off.index:
            r = dict(growth=g, policy=pol, year=y)
            for c in cols: r["d_" + c] = float(on.loc[y, c] - off.loc[y, c]) if pd.notna(on.loc[y, c]) and pd.notna(off.loc[y, c]) else np.nan
            r["food_rate_off"] = float(off.loc[y, "tax_rate_food"]); r["food_rate_on"] = float(on.loc[y, "tax_rate_food"])
            rows.append(r)
pd.DataFrame(rows).to_csv("Data/LAW_Effect_M25.csv", index=False, float_format="%.10g"); print(len(rows), "rows")
