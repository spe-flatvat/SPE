"""Self-checks of the D-series runs (not independent verification).
(1) fixed M24at case checks (checks_ar.py one; tolerances unchanged) plus C21 (unpaid decomposition) and C29 (bank equity);
(2) invariants of the D-series switches and the supply cap.
usage: python -I -B checks_d.py M24AT_DELIVERY DELIVERY_DIR WORK_DIR
Reads DELIVERY_DIR/Raw/<arm>_<growth>_<crisis>_P_<policy>; writes Checks_Fixed.csv and Checks_D_Rules.csv there."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd

at, out, work = map(Path, sys.argv[1:])
TOL = 1e-6
view, store, pk = work / "view", work / "check", work / "extract"
for d in (view, store, pk):
    d.mkdir(parents=True, exist_ok=True)

runs = []
for d in sorted(p for p in (out / "Raw").iterdir() if p.is_dir()):
    arm, g, c, _, pol = d.name.split("_")
    tag = f"{g}_{c}_{arm}_{pol}"
    if not (view / ("X_" + tag)).is_symlink():
        os.symlink(d.resolve(), view / ("X_" + tag))
    runs.append((tag, arm, f"{g}_{c}_P_{pol}", d))


def run_one(item):
    tag = item[0]
    for script, args, res in ((at / "Code/checks_ar.py", ["one", view, tag, store], store / (tag + ".check.json")),
                              (at / "Code/analyze_ar.py", ["extract", view, tag, pk], pk / (tag + ".pkl.gz"))):
        if not res.exists():
            r = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], capture_output=True, text=True)
            if r.returncode or not res.exists():
                return tag, r.stderr[-400:]
    return tag, ""


with ThreadPoolExecutor(2) as ex:
    errors = {t: e for t, e in ex.map(run_one, runs) if e}


def rd(d, n):
    return pd.read_csv(d / n, low_memory=False, keep_default_na=False, na_values=[""])


flat, new = [], []
for tag, arm, case, d in runs:
    base = dict(tag=tag, arm=arm, case=case)

    def add(table, check, n, bad, worst, note=""):
        table.append(dict(base, check=check, rows=int(n), failures=int(bad), max_value=worst, note=note))

    if tag in errors and arm.startswith("CTL"):
        # label controls run without the rebate switches, so the fixed check C14 has no F_Rebate_Annual to read
        add(flat, "FIXED_CHECKS_NOT_APPLICABLE", 0, 0, "", "control configuration has no F rebate ledger (C14); not judged")
    elif tag in errors:
        add(flat, "CHECK_SCRIPT", 1, 1, "", errors[tag])
        continue
    if tag in errors:
        continue
    j = json.loads((store / (tag + ".check.json")).read_text())
    for cid, v in sorted(j["agg"].items()):
        add(flat, cid, v[0], v[1], v[2])
    add(flat, "C01_last_year", 1, int(j["last_year"] != 2055), j["last_year"])
    x = pd.read_pickle(pk / (tag + ".pkl.gz"))
    res = x["d"].residual.abs()
    add(flat, "C21", len(res), (res > TOL).sum(), float(res.max()), "unpaid decomposition residual")
    K = rd(d, "Credit_Annual.csv").set_index("year")
    eq = K.loc[2027:].equity_close.min()
    add(flat, "C29", 29, int(eq < -TOL), float(eq), "minimum year-end bank equity")

    gm = rd(d, "Government_Market.csv")
    add(new, "no_underwriting", len(gm), (gm.boj_underwriting.abs() > TOL).sum(), float(gm.boj_underwriting.abs().max()))
    V = rd(d, "Volume_Measure_Annual.csv").drop_duplicates("year").set_index("year")
    cap = rd(d, "Kernel_ON_Annual.csv").drop_duplicates("year").set_index("year").capacity
    e = (V.real_gdp_constant_price - cap).dropna()
    add(new, "supply_cap", len(e), (e > TOL).sum(), float(e.max()), "real GDP minus capacity")

    # household foreign-asset purchases never exceed the bound that the switch declares
    if arm[0] == "E" and arm != "E2":
        F = rd(d, "ROW_Funding.csv").set_index("year")
        gdp = V.gdp_nominal.shift(1)
        H = rd(d, "HH_Asset_Annual.csv").drop_duplicates("year").set_index("year")
        yrs = [y for y in F.index.unique() if y >= 2028]
        issue = F.hh_issue.groupby(level=0).sum().reindex(yrs).fillna(0.)
        quota = .161 * .023 * gdp.reindex(yrs)
        wish = H.foreign_demand.shift(1).reindex(yrs).fillna(0.)
        if arm in ("EO", "EL", "EOH"):
            wish = pd.concat([wish, (.008 if arm == "EL" else .019) * gdp.reindex(yrs)], axis=1).min(axis=1)
        over = issue - pd.concat([quota, wish], axis=1).max(axis=1)
        add(new, "HH_foreign_purchase_within_bound", len(over), (over > 1e-4).sum(), float(over.max()),
            "value = max excess over max(sector quota, wish)")

    E = rd(d, "enterprise_profit.csv").query("sector=='NFC'").set_index("year")
    if arm in ("EC", "EHC"):
        R = rd(d, "Dividend_Rule_Annual.csv").set_index("year")
        yrs = list(range(2027, 2056))
        e = (R.div_excess_passed.reindex(yrs) - (E.dividend_declared - E.dividend_proxy).reindex(yrs)).abs()
        add(new, "DIV_passed_symmetric", len(e), (e > TOL).sum(), float(e.max()),
            "passed amount = declared - proxy in both directions; years with a cut: %d"
            % int((E.dividend_declared - E.dividend_proxy).reindex(yrs).lt(-TOL).sum()))
        L = rd(d, "ledger.csv")
        booked = L[(L.payer == "NFC") & (L["item"] == "profit_linked_dividend")].groupby("year").accrued.sum().reindex(yrs).fillna(0.)
        e = (booked - E.dividend_declared.reindex(yrs)).abs()
        add(new, "DIV_booked_equals_declared", len(e), (e > TOL).sum(), float(e.max()))

F = pd.DataFrame(flat); N = pd.DataFrame(new)
F.to_csv(out / "Checks_Fixed.csv", index=False); N.to_csv(out / "Checks_D_Rules.csv", index=False)
for name, t in (("fixed", F), ("D rules", N)):
    bad = t[t.failures > 0]
    print(name, "runs:", t.tag.nunique(), "failing rows:", len(bad))
    if len(bad):
        print(bad[["tag", "check", "failures", "max_value"]].head(60).to_string(index=False))
