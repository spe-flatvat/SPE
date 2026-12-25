"""Static forecast from the reused baselines' own gross (no new run).  static_forecast.py RUNS STAGE OUT_CSV"""
import sys, csv, pandas as pd
R, S, out = sys.argv[1:4]; sys.path.insert(0, S)
import tax_policy as tp, CommonBase as C
T = C.validate(list(csv.DictReader(open("Data/Common_Base_Input_IO2020_M24e.csv", encoding="utf-8"))), True); rows = []
for base, p in (("W0Q", "SQ"), ("W0F", "F"), ("W0N", "N3")):
    d = pd.read_csv(f"{R}/X_{base}/Policy_Tax.csv")
    for v, m, b, c in [("SEP_HOLD", "HOLD", (), False), ("SEP_TRUE", "TRUE", (), False)] + ([("SEP_BROAD", "HOLD", ("EDU", "RENT"), False), ("SEP_BROAD_CREDIT", "HOLD", ("EDU", "RENT"), True), ("SEP_BROAD_EDU", "HOLD", ("EDU",), False)] if p == "F" else []):
        k = C.CommonBase(T, m, p, .25, b, c)
        for r in d.itertuples():
            g = r.identified_vat / (.75 * r.rate_standard / (1 + r.rate_standard) + .25 * r.rate_food / (1 + r.rate_food))
            z = k.terms(r.year, g, r.rate_standard); rows.append([base, p, v, r.year, g, z["adjust"], z["new_net"], k.price_factor(r.year, [r.rate_standard, r.rate_food], r.price_factor) - r.price_factor])
f = pd.DataFrame(rows, columns=["baseline", "policy", "variant", "year", "gross", "static_tax_change", "of_which_broadening_net", "price_factor_change"]); f.to_csv(out, index=False, float_format="%.10g")
print(f.groupby(["policy", "variant"]).static_tax_change.sum().round(2)); print(f[f.year.isin([2027, 2030, 2035, 2040, 2055])].pivot_table(index=["policy", "variant"], columns="year", values=["static_tax_change", "price_factor_change"]).round(4).to_string())
