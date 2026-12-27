"""Self-checks of the post-M24 improvement runs (not independent verification).
(1) the fixed M24at case checks (checks_ar.py one, tolerances unchanged); (2) invariants of the new A-1 / A-2 / A-3 rules.
usage: check_new.py M24AT_DELIVERY RAW_DIR WORK_DIR OUT_DIR      RAW_DIR/<arm>_<growth>_<crisis>_P_<policy>/*.csv"""
import json, os, subprocess, sys
from pathlib import Path
import pandas as pd

at, raw, work, out = map(Path, sys.argv[1:])
TOL = 1e-6
flat, new = [], []


def add(run, check, n, bad, worst, note=""):
    new.append(dict(run=run, check=check, rows=int(n), failures=int(bad), max_value=float(worst), note=note))


for run in sorted(p for p in raw.iterdir() if p.is_dir()):
    arm, tag = run.name.split("_", 1)
    d = work / arm / "runs"; s = work / arm / "store"
    d.mkdir(parents=True, exist_ok=True); s.mkdir(parents=True, exist_ok=True)
    link = d / ("X_" + tag)
    if not link.is_symlink():
        os.symlink(run.resolve(), link)
    res = s / (tag + ".check.json")
    r = subprocess.run([sys.executable, "-I", "-B", str(at / "Code/checks_ar.py"), "one", str(d), tag, str(s)],
                       capture_output=True, text=True)
    if r.returncode or not res.exists():
        flat.append(dict(run=run.name, check="CHECK_SCRIPT", rows=1, failures=1, max_value="", note=r.stderr[-300:]))
    else:
        j = json.loads(res.read_text())
        for cid, v in sorted(j["agg"].items()):
            flat.append(dict(run=run.name, check=cid, rows=v[0], failures=v[1], max_value=v[2], note=""))
        flat.append(dict(run=run.name, check="C01_last_year", rows=1, failures=int(j["last_year"] != 2055), max_value=j["last_year"], note=""))
    K = pd.read_csv(run / "Credit_Annual.csv").set_index("year")
    eq = K.loc[2027:].equity_close.min()
    flat.append(dict(run=run.name, check="C29_bank_equity_min", rows=29, failures=int(eq < -TOL), max_value=eq, note="minimum year-end bank equity"))
    # A-1: repayment of last year's loan, interest, ceiling, collateral, solvency
    if "cb_loan_close" in K:
        k = K.fillna({"cb_loan_open": 0, "cb_loan_close": 0, "cb_repaid": 0, "cb_draw": 0, "cb_interest": 0})
        e = (k.cb_repaid - k.cb_loan_close.shift(1).fillna(0)).abs()
        add(run.name, "A1_repaid_next_year", len(e), (e > TOL).sum(), e.max())
        e = (k.cb_interest - .015 * k.cb_loan_open).abs()
        add(run.name, "A1_interest", len(e), (e > TOL).sum(), e.max())
        if "cb_ceiling" in k:
            drawn = k[k.cb_draw > TOL]
            add(run.name, "A1_draw_within_ceiling", len(drawn), (drawn.cb_draw > drawn.cb_ceiling + TOL).sum(), (drawn.cb_draw - drawn.cb_ceiling).max() if len(drawn) else 0)
            add(run.name, "A1_draw_within_collateral", len(drawn), (drawn.cb_draw > drawn.cb_collateral_capacity + TOL).sum(), (drawn.cb_draw - drawn.cb_collateral_capacity).max() if len(drawn) else 0)
            add(run.name, "A1_draw_only_if_solvent", len(drawn), (drawn.cb_solvent != 1).sum(), 0)
    # A-2: ratio in [0,1] and recorded cut = only when ratio < 1
    p = run / "Gov_Delivery_Annual.csv"
    if p.exists() and p.stat().st_size > 2:
        g = pd.read_csv(p)
        ratios = g[["gov_delivery_ratio", "ss_delivery_ratio"]]
        add(run.name, "A2_ratio_range", len(g), ((ratios < 0) | (ratios > 1)).any(axis=1).sum(), ratios.max().max())
        full = g[(g.gov_delivery_ratio >= 1) & (g.ss_delivery_ratio >= 1)]
        cut = full[["cut_supplies", "cut_capital", "cut_inkind"]].abs().sum(axis=1)
        add(run.name, "A2_no_cut_at_full_delivery", len(full), (cut > TOL).sum(), cut.max() if len(cut) else 0)
        neg = g[["cut_supplies", "cut_capital", "cut_inkind"]].min(axis=1)
        add(run.name, "A2_cut_not_negative", len(g), (neg < -TOL).sum(), -neg.min())
    # A-3: NFC dividends declared within the cap of the year
    p = run / "Dividend_Cap_Annual.csv"
    if p.exists() and p.stat().st_size > 2:
        c = pd.read_csv(p).set_index("year")
        e = pd.read_csv(run / "enterprise_profit.csv").query("sector=='NFC'").set_index("year").dividend_declared
        x = (e.reindex(c.index) - c.div_cap)
        add(run.name, "A3_dividend_within_cap", len(x), (x > TOL).sum(), x.max())
    # unchanged principle: no central-bank underwriting of government bonds
    m = pd.read_csv(run / "Government_Market.csv")
    add(run.name, "no_underwriting", len(m), (m.boj_underwriting.abs() > TOL).sum(), m.boj_underwriting.abs().max())

pd.DataFrame(flat).to_csv(out / "Checks_Fixed.csv", index=False)
pd.DataFrame(new).to_csv(out / "Checks_New_Rules.csv", index=False)
for name, t in (("fixed", pd.DataFrame(flat)), ("new", pd.DataFrame(new))):
    print(name, t.run.nunique(), "runs; failing rows:")
    print(t[t.failures > 0].groupby("check").run.agg(["size", lambda s: ";".join(s[:6])]).to_string() if (t.failures > 0).any() else "none")
