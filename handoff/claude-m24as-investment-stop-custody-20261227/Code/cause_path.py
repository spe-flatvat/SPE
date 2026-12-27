"""M24as: annual cause path of the investment stop, from the fixed M24ar outputs (no recomputation).
usage: python -I -B cause_path.py <dir with <tag>/*.csv raw outputs> <M24ar Data/Annual_Comparison.csv> <out Data dir>
Amounts are model trillion yen.  real_gdp is the M24ar comparison column."""
import sys
from pathlib import Path
import pandas as pd

raw, annual, out = Path(sys.argv[1]), pd.read_csv(sys.argv[2]), Path(sys.argv[3])
tags = [f"{g}_{c}_P_{p}" for g in ("GM", "G0") for c in ("PZ", "NA", "TW", "CP") for p in ("SQ", "F", "N3")]
tags += [f"GM_PZ_M_{p}" for p in ("SQ", "F", "N3")]
TAKE = {
    "Corporate_Funding_Plan.csv": ["operating_cash", "operating_floor", "investment_self_funds", "maintenance_demand",
                                   "expansion_demand", "contract_commitments", "investment_budget", "deposit_close"],
    "Credit_Annual.csv": ["demand_nfc", "approved_nfc", "screening_base_nfc", "debt_nfc_limit", "debt_nfc_at_screen",
                          "bank_nfc_screen_reason", "principal_nfc", "scheduled_nfc", "arrears_nfc_close",
                          "loans_nfc_close", "cap_capital", "cap_liquidity", "equity_close", "provision"],
    "Investment_Price_Annual.csv": ["firm_nominal_recognised", "realised_formation", "capital_close"],
    "Kernel_ON_Annual.csv": ["capacity", "gdp_expenditure_side", "HH_consumption", "X", "M", "RAT_scale",
                             "RAT_unrealised_C_hh", "RAT_unrealised_X"],
}
rows, events = [], []
for t in tags:
    x = annual[annual.run == t].set_index("year")[["real_gdp", "nominal_gdp", "consumption_volume", "corporate_tax",
                                                   "wage_bill", "bank_equity", "government_unpaid", "government_debt"]]
    for f, cols in TAKE.items():
        d = pd.read_csv(raw / t / f).set_index("year")
        x = x.join(d[[c for c in cols if c in d.columns]], how="left")
    x = x.loc[2027:2055]
    x.insert(0, "run", t)
    rows.append(x.reset_index())

    def first(mask):
        y = x.index[mask.fillna(False)]
        return int(y[0]) if len(y) else None

    zero = first((x.investment_budget.abs() < 1e-6) & (x.demand_nfc > 1.0))
    events.append(dict(
        run=t,
        own_funds_below_1=first(x.investment_self_funds < 1.0),
        credit_above_1=first(x.approved_nfc > 1.0),
        principal_arrears=first(x.arrears_nfc_close > 1e-6),
        limit_cuts_approval=first((x.demand_nfc - x.approved_nfc > 0.5) & (x.demand_nfc > 1.0) & (x.approved_nfc > 1e-6)),
        investment_stop=zero,
        real_gdp_change_at_stop_pct=None if zero is None else round(100 * (x.real_gdp[zero] / x.real_gdp[zero - 1] - 1), 2),
        loans_2049=round(float(x.loans_nfc_close[2049]), 1),
        limit_2049=round(float(x.debt_nfc_limit[2049]), 1),
        bank_equity_min=round(float(x.equity_close.min()), 1),
        government_unpaid_max=round(float(x.government_unpaid.max()), 6)))
pd.concat(rows).to_csv(out / "Cause_Path_Annual.csv", index=False)
e = pd.DataFrame(events)
for c in ("own_funds_below_1", "credit_above_1", "principal_arrears", "limit_cuts_approval", "investment_stop"):
    e[c] = e[c].astype("Int64")
e.to_csv(out / "Cause_Path_Events.csv", index=False)

# Where the firm sector cash differs between N3 and SQ (same growth, no crisis), sums over 2028-2043.
def flows(t):
    d = pd.read_csv(raw / t / "ledger.csv")
    d = d[(d.year >= 2028) & (d.year <= 2043)]
    i = d[d.payee == "NFC"].groupby(["item", "payer"]).paid.sum()
    o = d[d.payer == "NFC"].groupby(["item", "payee"]).paid.sum()
    s = pd.concat({"in": i, "out": -o})
    s.index = pd.MultiIndex.from_tuples(s.index, names=["direction", "item", "counterparty"])
    return s

f = pd.concat({p: flows(f"GM_PZ_P_{p}") for p in ("SQ", "F", "N3")}, axis=1).fillna(0.0)
f["N3_minus_SQ"] = f.N3 - f.SQ
f.reindex(f.N3_minus_SQ.abs().sort_values(ascending=False).index).round(4).reset_index().to_csv(out / "NFC_Cash_Flows_2028_2043.csv", index=False)
print(e.to_string(index=False))
t_ = f.N3_minus_SQ
print("total N3-SQ", round(float(t_.sum()), 1)); print(f.reindex(t_.abs().sort_values(ascending=False).index).head(12).round(1).to_string())
