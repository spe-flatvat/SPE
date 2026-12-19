"""Create fiscal cash/accrual crosswalks and native comparison from actual runs."""
from pathlib import Path
import sys
import pandas as pd

run, prior, base, out = map(Path, sys.argv[1:])
cash = pd.read_csv(run / "ledger.csv")
tx = pd.read_csv(run / "Transactions.csv").rename(columns={"amount_nominal_trn": "accrued"})
fiscal = pd.read_csv(run / "Kernel_ON_Fiscal.csv")
out.mkdir(exist_ok=True)
recs = []
for y, f in fiscal[fiscal.scope.eq("GENERAL_GOVERNMENT")].set_index("year").iterrows():
    rec = {"year": y, **f.to_dict()}
    for label, table in (("accrual", tx), ("cash", cash)):
        t = table[table.year.eq(y) & table.payer.ne(table.payee)]
        payer = t.payer.eq("GOV") | t.payer.str.startswith("SS")
        payee = t.payee.eq("GOV") | t.payee.str.startswith("SS")
        val = "paid" if label == "cash" else "accrued"
        rec[label + "_primary_outlay"] = t.loc[payer & ~payee & t.item.ne("gg_interest_paid"), val].sum()
        rec[label + "_primary_revenue"] = t.loc[payee & ~payer & t.item.ne("gg_interest_received"), val].sum()
        rec[label + "_interest_paid"] = t.loc[payer & t.item.eq("gg_interest_paid"), val].sum()
        rec[label + "_interest_received"] = t.loc[payee & t.item.eq("gg_interest_received"), val].sum()
        rec[label + "_internal_transfer"] = t.loc[payer & payee & t.item.eq("gov_to_ss_transfer"), val].sum()
    rec["cash_primary_balance"] = rec["cash_primary_revenue"] - rec["cash_primary_outlay"]
    rec["accrual_revenue_gap"] = rec["primary_revenue"] - rec["accrual_primary_revenue"]
    rec["accrual_outlay_gap"] = rec["primary_expenditure"] - rec["accrual_primary_outlay"]
    recs.append(rec)
pd.DataFrame(recs).to_csv(out / "Fiscal_Reconciliation.csv", index=False)
ss = []
for name in ("SS_PEN", "SS_MED", "SS_LTC", "SS_OTH"):
    for side in ("payer", "payee"):
        g = cash[cash[side].eq(name)].groupby(["year", "item"])[["accrued", "paid"]].sum().reset_index()
        g["scheme"] = name
        g["direction"] = "out" if side == "payer" else "in"
        ss.append(g)
pd.concat(ss).to_csv(out / "SS_Flows.csv", index=False)
on = pd.read_csv(run / "Kernel_ON_Annual.csv")
old = pd.read_csv(prior / "Kernel_ON_Annual.csv")
off = pd.read_csv(base / "Native_Annual_C_NEGATIVE_M05__BACKGROUND.csv")
if "policy" in off:
    off = off[off.policy.eq("SQ")]
comparison = old[["year", "real_gdp", "gdp_nominal", "gg_pb"]].merge(
    on[["year", "real_gdp", "gdp_nominal", "gg_pb"]], on="year", how="left",
    suffixes=("_prior_on", "_fiscal_on"))
comparison = comparison.merge(off[["year", "real_gdp_trn", "nominal_gdp_trn"]],
                              on="year", how="left", validate="one_to_one")
comparison.to_csv(out / "Comparison.csv", index=False)
