"""Self-checks of the dividend / liquidity structure runs (not independent verification).
(1) fixed M24at case checks (checks_ar.py one; tolerances unchanged) plus C21 (unpaid decomposition) and C29 (bank equity);
(2) invariants of the candidate rules.
usage: checks_cand.py M24AT_DELIVERY VIEW WORK_DIR CASE_VIEW_CSV OUT_DIR"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd

at, view, work, plan, out = map(Path, sys.argv[1:])
TOL = 1e-6
P = pd.read_csv(plan).query("status=='AVAILABLE'")
store = work / "check"; store.mkdir(parents=True, exist_ok=True)
pk = work / "extract"; pk.mkdir(parents=True, exist_ok=True)


def run_one(tag):
    for script, args, res in ((at / "Code/checks_ar.py", ["one", view, tag, store], store / (tag + ".check.json")),
                              (at / "Code/analyze_ar.py", ["extract", view, tag, pk], pk / (tag + ".pkl.gz"))):
        if not res.exists():
            r = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], capture_output=True, text=True)
            if r.returncode or not res.exists():
                return tag, r.stderr[-400:]
    return tag, ""


with ThreadPoolExecutor(2) as ex:
    errors = {t: e for t, e in ex.map(run_one, P.tag) if e}

flat, new = [], []
for m in P.itertuples():
    d = view / ("X_" + m.tag)
    base = dict(tag=m.tag, arm=m.arm, case=m.case)

    def add(table, check, n, bad, worst, note=""):
        table.append(dict(base, check=check, rows=int(n), failures=int(bad), max_value=worst, note=note))

    if m.tag in errors:
        add(flat, "CHECK_SCRIPT", 1, 1, "", errors[m.tag])
        continue
    j = json.loads((store / (m.tag + ".check.json")).read_text())
    for cid, v in sorted(j["agg"].items()):
        add(flat, cid, v[0], v[1], v[2])
    add(flat, "C01_last_year", 1, int(j["last_year"] != 2055), j["last_year"])
    x = pd.read_pickle(pk / (m.tag + ".pkl.gz"))
    res = x["d"].residual.abs()
    add(flat, "C21", len(res), (res > TOL).sum(), float(res.max()), "unpaid decomposition residual")
    K = pd.read_csv(d / "Credit_Annual.csv").set_index("year")
    eq = K.loc[2027:].equity_close.min()
    add(flat, "C29", 29, int(eq < -TOL), float(eq), "minimum year-end bank equity")
    gm = pd.read_csv(d / "Government_Market.csv")
    add(new, "no_underwriting", len(gm), (gm.boj_underwriting.abs() > TOL).sum(), float(gm.boj_underwriting.abs().max()))

    # conditional central-bank lending (reused B3 comparators): balance seen from both sides
    if m.arm.startswith("B3"):
        S = pd.read_csv(d / "Sector_Book.csv")
        claim = S[(S.sector == "BOJ") & (S.instrument == "BOJLOAN")].set_index("year").asset.reindex(range(2027, 2056))
        e = (claim - K.cb_loan_close.reindex(claim.index).fillna(0.)).abs()
        add(new, "CB_loan_claim_equals_bank_debt", len(e), (e > TOL).sum(), float(e.max()))
        k = K.fillna({c: 0 for c in ("cb_loan_open", "cb_interest")})
        e = (k.cb_interest - .015 * k.cb_loan_open).abs()
        add(new, "CB_interest_rate", len(e), (e > TOL).sum(), float(e.max()))

    E = pd.read_csv(d / "enterprise_profit.csv").query("sector=='NFC'").set_index("year")
    # C1 dividend rule rebuilt from the outputs (enterprise ledger and funding plan of the previous year)
    if m.arm.startswith(("C1", "C3")):
        R = pd.read_csv(d / "Dividend_Rule_Annual.csv").set_index("year")
        C = pd.read_csv(d / "Corporate_Funding_Plan.csv").set_index("year")
        yrs = list(range(2027, 2056))
        speed, target = (.15 if m.arm == "C1S15" else .3), (.45 if m.arm == "C1T45" else .60)
        prev = E.reindex([y - 1 for y in yrs]); prev.index = yrs
        D0 = prev.dividend_declared
        goal = target * (prev.entrepreneurial_profit - prev.tax_accrued).clip(lower=0.)
        smooth = (D0 + speed * (goal - D0)).clip(lower=0.); smooth.loc[2027] = D0.loc[2027]
        cash = prev.deposits_close - prev.deposits_open + prev.explicit_dividend_paid + prev.explicit_dividend_old_paid
        cash.loc[2027] = prev.deposits_close.loc[2027] - prev.deposits_open.loc[2027] + prev.dividend_declared.loc[2027]
        C1 = C.reindex([y - 1 for y in yrs]); C1.index = yrs
        floor = C1.operating_floor.fillna(0.).clip(lower=0.) * (0. if m.arm.endswith("NF") else 1.)
        unfunded = (C1.maintenance_demand - C1.investment_budget).clip(lower=0.).fillna(0.)
        cap = (R.deposit_open.reindex(yrs) + cash - floor - unfunded).clip(lower=0.)
        want = pd.concat([smooth, cap], axis=1).min(axis=1)
        e = (E.dividend_declared.reindex(yrs) - want).abs()
        add(new, "DIV_rule_rebuilt", len(e), (e > TOL).sum(), float(e.max()),
            "value = max deviation; years where payable cash binds: %d" % int((cap < smooth - TOL).sum()))
        e = (R.deposit_open.reindex(yrs) - E.deposits_open.reindex(yrs)).abs()
        add(new, "DIV_opening_deposit_matches_ledger", len(e), (e > TOL).sum(), float(e.max()))
        L = pd.read_csv(d / "ledger.csv")
        booked = L[(L.payer == "NFC") & (L["item"] == "profit_linked_dividend")].groupby("year").accrued.sum().reindex(yrs).fillna(0.)
        e = (booked - E.dividend_declared.reindex(yrs)).abs()
        add(new, "DIV_booked_equals_declared", len(e), (e > TOL).sum(), float(e.max()))
        e = (R.div_excess_passed.reindex(yrs) - (E.dividend_declared - E.dividend_proxy).reindex(yrs).clip(lower=0.)).abs()
        add(new, "DIV_excess_passed_to_recipients", len(e), (e > TOL).sum(), float(e.max()))

    # C2 liquidity basis: liquid bonds are the bank sector's opening holdings and the screen identity holds
    if m.arm.startswith(("C2", "C3")):
        S = pd.read_csv(d / "Sector_Book.csv")
        held = S[(S.sector == "BANK") & (S.instrument == "BOND")].set_index("year").asset
        k = K.loc[2027:]
        e = (k.bank_bonds_liquid_at_screen - held.reindex([y - 1 for y in k.index]).set_axis(k.index)).abs()
        add(new, "LIQ_bonds_are_opening_holdings", int(e.notna().sum()), (e > TOL).sum(), float(e.max()))
        e = (k.signed_liquidity_at_screen - (k.proxy_at_screen + k.bank_bonds_liquid_at_screen - k.proxy_encumbered
                                              - k.liq_min_parameter * k.deposits_at_screen)).abs()
        add(new, "LIQ_screen_identity", len(e), (e > TOL).sum(), float(e.max()))
        add(new, "LIQ_no_central_bank_funds", len(k), int("cb_draw" in k and k.cb_draw.fillna(0).abs().max() > TOL), 0.)
        if m.arm == "C3R":
            U = pd.read_csv(d / "Underwriting_Candidates.csv"); U = U[U.id == "GOV"].set_index("year")
            limit = (5. * K.equity_close.shift(1) - k.bank_bonds_liquid_at_screen).clip(lower=0.)
            e = U.approved - limit.reindex(U.index)
            add(new, "IRR_purchase_within_limit", len(e), (e > TOL).sum(), float(e.max()))

F = pd.DataFrame(flat); N = pd.DataFrame(new)
F.to_csv(out / "Checks_Fixed.csv", index=False); N.to_csv(out / "Checks_Candidate_Rules.csv", index=False)
for name, t in (("fixed", F), ("candidate rules", N)):
    bad = t[t.failures > 0]
    print(name, "runs:", t.tag.nunique(), "failing:", len(bad))
    if len(bad):
        print(bad[["tag", "check", "failures", "max_value"]].to_string(index=False))
