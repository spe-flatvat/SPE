"""F-minus-SQ decomposition by control runs (run from the delivery root).  Reads Data/Annual_Comparison_M24.csv, writes Data/F_Decomposition_M24.csv.
For growth g in {0, M05}:  gap_total = F_REF - SQ_REF.  F_SQRATES = F with SQ's rates (everything else F-specific left connected).
element effect_k = F_REF - F_without_k (k = FOOD1, CUT33, BROAD).  interaction = (F_REF - F_SQRATES) - sum_k effect_k  (non-additivity, not attributed).
other_F_mechanisms = F_SQRATES - SQ_REF (what is left once F's rates are replaced; near numerical noise means no other F-specific mechanism is effective).
Differences are descriptive; they are not causal contributions."""
import pandas as pd, numpy as np
d = pd.read_csv("Data/Annual_Comparison_M24.csv"); d["g"] = d.profile.str.split("_").str[0]; d["var"] = d.profile.str.split("_", n=1).str[1]
VARS = ["gdp_real", "gdp_nominal", "nominal_tax", "hh_consumption", "hh_cash_income_Yd", "nfc_capex", "gov_debt_gg", "gov_unfunded_central_local", "gov_payable_close", "bank_liquidity_cap", "row_debtor_close", "export_order"]
rows = []
def val(g, case_var, pol, y, v):
    s = d[(d.g == g) & (d["var"] == case_var) & (d.policy == pol) & (d.year == y)][v]
    return float(s.iloc[0]) if len(s) and pd.notna(s.iloc[0]) else np.nan
for g in ("0", "M05"):
    for y in (2027, 2030, 2033, 2035, 2037, 2040, 2042, 2045, 2050, 2055):
        for v in VARS:
            sq, f, fs = val(g, "REF", "SQ", y, v), val(g, "REF", "F", y, v), val(g, "F_SQRATES", "F", y, v)
            e = {k: f - val(g, "F_" + k, "F", y, v) for k in ("NOFOOD1", "NOCUT33", "NOBROAD")}
            tot = f - fs
            rows.append(dict(growth=g, year=y, variable=v, SQ=sq, F=f, F_with_SQ_rates=fs, gap_F_minus_SQ=f - sq, F_minus_F_with_SQ_rates=tot,
                             effect_remove_food1=e["NOFOOD1"], effect_remove_cut33=e["NOCUT33"], effect_remove_broaden=e["NOBROAD"],
                             sum_single_effects=sum(e.values()), interaction_nonadditive=tot - sum(e.values()), other_F_mechanisms_FsqRates_minus_SQ=fs - sq))
pd.DataFrame(rows).to_csv("Data/F_Decomposition_M24.csv", index=False, float_format="%.8g", lineterminator="\n")
x = pd.DataFrame(rows); x = x[x.variable.isin(["gdp_real", "nominal_tax", "gov_debt_gg", "hh_consumption"]) & x.year.isin([2033, 2042, 2055])]
print(x[["growth", "year", "variable", "gap_F_minus_SQ", "effect_remove_food1", "effect_remove_cut33", "effect_remove_broaden", "interaction_nonadditive", "other_F_mechanisms_FsqRates_minus_SQ"]].round(2).to_string())
