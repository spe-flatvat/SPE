"""M24ao before/after tables.  Baselines that were not re-run are read from the fixed M24an CSV (the regression runs show byte equality).
usage: python3 -I -B compare_ao.py <delivery dir> <M24an delivery dir>"""
import sys
from pathlib import Path
import pandas as pd

OUT, AN = Path(sys.argv[1]), Path(sys.argv[2])
new = pd.read_csv(OUT / "Data/Annual_Comparison.csv")
old = pd.read_csv(AN / "Data/Annual_Comparison.csv")
have = set(new.run)
A = pd.concat([new.assign(source="M24ao"), old[~old.run.isin(have)].assign(source="M24an")], ignore_index=True).set_index(["run", "year"])
runs = set(A.index.get_level_values(0))

FLOW = ["real_gdp", "nominal_gdp", "consumption_volume", "household_cash_income", "household_cash_income_real", "income_tax", "consumption_tax",
        "corporate_tax", "tax_total", "government_interest", "credit_new_nfc", "nfc_principal_paid", "negative_funding_cases",
        "medical_credit_net_payable", "care_output_vat", "care_input_credit", "cb_CARE_net_payable"]
STOCK = ["government_debt", "government_net_debt", "government_unpaid", "social_funds_unpaid", "financial_unpaid", "corporate_unpaid",
         "nfc_principal_arrears", "loans_nfc", "bank_equity", "financial_deposit", "corporate_deposit"]


def split(t):
    g, c, cond, p = t.split("_")
    return g, c, cond, p


PAIRS = []   # (effect, run after, run before)
for t in sorted(runs):
    g, c, cond, p = split(t)
    for effect, suf, new_suf in (("care_broadening", "CARE", ""), ("n3_corp20_direct", "CD20", ""), ("n3_corp20_stat", "CSTAT", ""),
                                 ("principal_opening_cash_vs_received_cash", "V2", "V1"), ("financial_cash_limit_V1", "V1", "")):
        if cond.endswith(suf):
            before = "_".join((g, c, cond[: -len(suf)] + new_suf, p))
            if before in runs and (t in have or before in have or suf in ("V2", "V1")):
                PAIRS.append((effect, t, before))

rows, cum = [], []
for effect, x, y in PAIRS:
    g, c, cond, p = split(x)
    ax, ay = A.loc[x], A.loc[y]
    for m in FLOW + STOCK:
        if m not in A.columns:
            continue
        vx, vy = ax[m].fillna(0.0), ay[m].fillna(0.0)
        for yr in vx.index:
            rows.append((effect, g, c, p, x, y, m, yr, vx[yr], vy[yr], vx[yr] - vy[yr]))
        kind = "sum_2027_2055" if m in FLOW else "level_2055"
        fx, fy = (vx.sum(), vy.sum()) if m in FLOW else (vx.loc[2055], vy.loc[2055])
        cum.append((effect, g, c, p, x, y, m, kind, fx, fy, fx - fy))
cols = ["effect", "growth", "scenario", "policy", "run_after", "run_before", "metric"]
pd.DataFrame(rows, columns=cols + ["year", "after", "before", "difference"]).to_csv(OUT / "Data/Before_After_Annual.csv", index=False, float_format="%.10g")
pd.DataFrame(cum, columns=cols + ["kind", "after", "before", "difference"]).to_csv(OUT / "Data/Before_After_Cumulative.csv", index=False, float_format="%.10g")

# policy gaps (F - SQ, N3 - SQ) inside each condition that has all three
annual, gap, used = [], [], sorted({x for _, x, y in PAIRS} | {y for _, x, y in PAIRS} | have)
for t in used:
    g, c, cond, p = split(t)
    base = "_".join((g, c, cond, "SQ"))
    if p == "SQ" or base not in runs:
        continue
    for m in FLOW + STOCK:
        if m in A.columns:
            vx, vy = A.loc[t][m].fillna(0.0), A.loc[base][m].fillna(0.0)
            v = (vx.sum() - vy.sum()) if m in FLOW else (vx.loc[2055] - vy.loc[2055])
            gap.append((g, c, cond, p + "-SQ", m, "sum_2027_2055" if m in FLOW else "level_2055", v))
            annual += [(g, c, cond, p + "-SQ", m, yr, vx[yr] - vy[yr]) for yr in vx.index]
pd.DataFrame(gap, columns=["growth", "scenario", "condition", "gap", "metric", "kind", "value"]).to_csv(OUT / "Data/Policy_Gap.csv", index=False, float_format="%.10g")
pd.DataFrame(annual, columns=["growth", "scenario", "condition", "gap", "metric", "year", "value"]).to_csv(OUT / "Data/Policy_Gap_Annual.csv", index=False, float_format="%.10g")
print("pairs", len(PAIRS))
