"""M24as: tables of the one-factor diagnostics against the fixed main line.
usage: python -I -B diag_tables.py <store with diagnostic pkl/check files> <M24ar store> <out Data dir>"""
import gzip, json, pickle, sys
from pathlib import Path
import pandas as pd

diag, main, out = map(Path, sys.argv[1:4])
CASES = [  # id, store tag, main tag, what was changed, runner settings
    ("D1a", "GM_PZ_DSEEDA_N3", "GM_PZ_P_N3", "start value of NFC approval 145 in 2050-2055 (equations unchanged)", "SPE_DIAG_SEED=145,-1 SPE_DIAG_YEAR=2050..2055"),
    ("D1b", "GM_PZ_DSEEDB_N3", "GM_PZ_P_N3", "start value of NFC approval 100 in 2050-2055 (equations unchanged)", "SPE_DIAG_SEED=100,-1 SPE_DIAG_YEAR=2050..2055"),
    ("D1c", "GM_TW_DSEED_N3", "GM_TW_P_N3", "start value of NFC approval 158 in 2050-2055, Taiwan (equations unchanged)", "SPE_DIAG_SEEDMAP=2050:158,...,2055:158"),
    ("D2", "GM_PZ_DLAG_N3", "GM_PZ_P_N3", "borrower-limit income base = accepted previous year (all years)", "SPE_DIAG_LAG_BASE=ON"),
    ("D3", "GM_PZ_DLEV8_N3", "GM_PZ_P_N3", "borrower limit 8 x income base instead of 6 (all years)", "SPE_DIAG_LEV_NFC=8"),
]
COLS = ["real_gdp", "consumption_volume", "credit_demand_nfc", "credit_new_nfc", "loans_nfc", "nfc_principal_arrears",
        "firm_investment_nominal", "bank_equity"]
load = lambda p: pickle.load(gzip.open(p, "rb"))["a"]
ann, summ = [], []
for cid, t, m, what, settings in CASES:
    a, b = load(diag / f"{t}.pkl.gz"), load(main / f"{m}.pkl.gz")
    v = json.loads((diag / f"{t}.check.json").read_text())
    failed = [k for k, (n, f, w) in v["agg"].items() if f]
    for y in range(2027, 2056):
        r = dict(diagnostic=cid, main_run=m, year=y)
        for c in COLS:
            r["main_" + c], r["diag_" + c] = round(float(b[c][y]), 6), round(float(a[c][y]), 6)
        ann.append(r)
    stops = lambda x: [int(y) for y in x.index if x.credit_demand_nfc[y] > 1 and x.credit_new_nfc[y] < 1e-6]
    summ.append(dict(diagnostic=cid, main_run=m, change=what, settings=settings,
        main_zero_credit_years=" ".join(map(str, stops(b))), diag_zero_credit_years=" ".join(map(str, stops(a))),
        main_cum_real_gdp_2027_55=round(float(b.real_gdp.loc[2027:].sum()), 1), diag_cum_real_gdp_2027_55=round(float(a.real_gdp.loc[2027:].sum()), 1),
        main_real_gdp_2055=round(float(b.real_gdp[2055]), 1), diag_real_gdp_2055=round(float(a.real_gdp[2055]), 1),
        diag_arrears_2055=round(float(a.nfc_principal_arrears[2055]), 1),
        check_items=len(v["agg"]), check_items_failed=len(failed), reached=v["last_year"]))
pd.DataFrame(ann).to_csv(out / "Diagnostics_Annual.csv", index=False)
pd.DataFrame(summ).to_csv(out / "Diagnostics_Summary.csv", index=False)
print(pd.DataFrame(summ).drop(columns=["change", "settings"]).T.to_string())
