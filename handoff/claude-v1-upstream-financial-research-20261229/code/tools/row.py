"""Rest-of-world yen budget from the accepted ledger. usage: row.py RUN_DIR [years...]"""
import sys, numpy as np, pandas as pd
d = sys.argv[1]; R = lambda f: pd.read_csv(f"{d}/{f}", keep_default_na=False, na_values=[""], low_memory=False)
years = [int(x) for x in sys.argv[2:]] or [2027, 2035, 2045, 2050, 2055]
led, rep = R("ledger.csv"), R("repayments.csv")
def grp(x, col):
    x = x.copy(); 
    x["cat"] = np.where(x["item"].str.startswith("property"), "property", np.where(x["item"].isin(["exports"]), "exports", np.where(x["item"].str.contains("import"), "imports", "other:" + x["item"])))
    return x.groupby(["year", "cat"])[col].sum()
for side, mask in (("ROW pays", led.payer == "ROW"), ("ROW receives", led.payee == "ROW")):
    x = led[mask]
    a, c = grp(x, "accrued"), grp(x, "paid")
    print("==", side, "(accrued / cash)")
    for y in years:
        cats = a.loc[y].sort_values(ascending=False) if y in a.index.get_level_values(0) else []
        print(y, {k[:40]: (round(float(v), 1), round(float(c.loc[(y, k)]), 1)) for k, v in cats.items() if abs(v) > .5}, "TOTAL", round(float(a.loc[y].sum()), 1), round(float(c.loc[y].sum()), 1))
for side, mask in (("old arrears paid by ROW", rep.payer == "ROW"), ("old arrears paid to ROW", rep.payee == "ROW")):
    s = rep[mask].groupby("year").paid.sum(); print(side, {y: round(float(s.get(y, 0)), 1) for y in years})
f = R("ROW_Funding.csv").set_index("year")
cols = [c for c in ("fa_limit", "agreement", "issue", "hh_issue", "nfc_issue", "fin_issue", "coupon_paid", "reinvested", "netted", "row_bond_face", "hh_free", "nfc_free", "fin_free", "hh_demand_prior") if c in f.columns]
print(f.loc[years, cols].round(1).T.to_string())
bs = R("Balance_Sheets.csv"); r = bs[(bs.sector == "ROW") & bs.year.isin(years)]
print(r.pivot_table(index="instrument", columns="year", values=["close_asset", "close_liability"]).round(1).to_string())
e = R("External_Finance_Annual.csv").set_index("year"); print(e.loc[years].round(1).T.to_string())
