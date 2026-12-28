"""Self-checks of the common-settlement runs (not independent verification).
(1) fixed M24at case checks (checks_ar.py one; tolerances unchanged) plus C21 (unpaid decomposition) and C29 (bank equity);
(2) invariants of the three switches (A external bid, B dividend, C conditional lending) and the supply cap.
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
    if len(d.name.split("_")) != 5:
        continue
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


JOBS = {l.split()[0]: l for f in sorted((out / "Config").glob("Representative.txt")) for l in f.read_text().splitlines() if l.strip()}
JOBS.update({line.split()[0]: line for line in (out / "Config/Main.txt").read_text().splitlines()})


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

    env = dict(x.split("=", 1) for x in JOBS[d.name].split()[2:] if "=" in x)
    V = V.reset_index().set_index("year")
    if env.get("SPE_ROW_FA_HH") == "WITHIN":
        F = rd(d, "ROW_Funding.csv").set_index("year")
        yrs = F.index[F.fa_limit.notna()]
        F = F.loc[yrs]
        over = F.hh_bid + F.nfc_bid + F.fin_bid - F.fa_limit
        add(new, "A_total_bid_within_existing_limit", len(F), (over > TOL).sum(), float(over.max()))
        e = F.fa_limit - .023 * V.gdp_nominal.shift(1).reindex(yrs)
        e = e[e.index > 2027]
        add(new, "A_limit_unchanged_from_rule", len(e), (e.abs() > 1e-4).sum(), float(e.abs().max()))
        for k in ("hh", "nfc", "fin"):
            o = F[k + "_issue"] - F[k + "_free"]
            add(new, "A_" + k + "_purchase_within_own_cash", len(F), (o > TOL).sum(), float(o.max()))
        o = F.issue - F.request
        add(new, "A_issue_within_identified_claims_request", len(F), (o > TOL).sum(), float(o.max()))
        o = (F.hh_issue + F.nfc_issue + F.fin_issue - F.issue).abs()
        add(new, "A_holders_sum_to_issue", len(F), (o > TOL).sum(), float(o.max()))
    if env.get("SPE_CB_FACILITY") == "COND":
        K = rd(d, "Credit_Annual.csv").set_index("year")
        K = K[K.cb_draw.notna()]
        ceil = float(env.get("SPE_CB_CEILING", ".10")); rate = float(env.get("SPE_CB_RATE", ".015"))
        o = K.cb_draw - .93 * K.cb_bank_bonds_open
        add(new, "C_draw_within_collateral", len(K), (o > TOL).sum(), float(o.max()))
        o = K.cb_draw - ceil * K.deposits_open
        add(new, "C_draw_within_ceiling", len(K), (o > 1e-4).sum(), float(o.max()))
        o = (K.cb_interest - rate * K.cb_repaid).abs()
        add(new, "C_interest_is_rate_times_repaid_loan", len(K), (o > TOL).sum(), float(o.max()))
        o = (K.cb_repaid - K.cb_draw.shift(1).fillna(0.)).abs().iloc[1:]
        add(new, "C_loan_repaid_next_year", len(o), (o > TOL).sum(), float(o.max()))
        add(new, "C_no_draw_when_insolvent", len(K), ((K.cb_draw > TOL) & (K.cb_solvent != 1)).sum(), float(K.cb_solvent.min()))
        sb = rd(d, "Sector_Book.csv")
        a = sb[(sb.sector == "BOJ") & (sb.instrument == "BOJLOAN")].set_index("year").asset
        l = sb[(sb.sector == "BANK") & (sb.instrument == "BOJLOAN")].set_index("year").liability
        o = pd.concat([(a - l).abs(), (a.reindex(K.index) - K.cb_draw).abs()])
        add(new, "C_loan_symmetric_in_books", len(o), (o > TOL).sum(), float(o.max()))
        if env.get("SPE_CB_DEMAND") == "PRIVATE":
            o = K.cb_draw - K.cb_need_private
            add(new, "C_private_scope_respected", len(K), (o > TOL).sum(), float(o.max()))
    if env.get("SPE_DIV_SYMMETRIC") == "ON":
        E = rd(d, "enterprise_profit.csv").query("sector=='NFC'").set_index("year")
        yrs = list(range(2027, 2056))
        L = rd(d, "ledger.csv")
        booked = L[(L.payer == "NFC") & (L["item"] == "profit_linked_dividend")].groupby("year").accrued.sum().reindex(yrs).fillna(0.)
        e = (booked - E.dividend_declared.reindex(yrs)).abs()
        add(new, "B_booked_equals_declared", len(e), (e > TOL).sum(), float(e.max()),
            "years with declared below the envelope: %d" % int((E.dividend_declared - E.dividend_proxy).reindex(yrs).lt(-TOL).sum()))

F = pd.DataFrame(flat); N = pd.DataFrame(new)
F.to_csv(out / "Checks_Fixed.csv", index=False); N.to_csv(out / "Checks_Switch_Rules.csv", index=False)
for name, t in (("fixed", F), ("switch rules", N)):
    bad = t[t.failures > 0]
    print(name, "runs:", t.tag.nunique(), "failing rows:", len(bad))
    if len(bad):
        print(bad[["tag", "check", "failures", "max_value"]].head(60).to_string(index=False))
