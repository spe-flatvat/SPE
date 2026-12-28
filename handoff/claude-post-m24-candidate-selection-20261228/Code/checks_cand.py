"""Self-checks of the B0-B4 comparison runs (not independent verification).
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

    # conditional central-bank lending
    if m.arm.startswith(("B2", "B3", "B4")):
        if "cb_loan_close" not in K:
            add(new, "CB_columns_present", 1, 1, "")
        else:
            k = K.fillna({c: 0 for c in ("cb_loan_open", "cb_loan_close", "cb_repaid", "cb_draw", "cb_interest")})
            rate = .0175 if m.arm == "B3CBR175" else .015
            e = (k.cb_repaid - k.cb_loan_close.shift(1).fillna(0)).abs()
            add(new, "CB_repaid_next_year", len(e), (e > TOL).sum(), float(e.max()))
            e = (k.cb_interest - rate * k.cb_loan_open).abs()
            add(new, "CB_interest_rate", len(e), (e > TOL).sum(), float(e.max()))
            drawn = k[k.cb_draw > TOL]
            add(new, "CB_within_ceiling", len(drawn), (drawn.cb_draw > drawn.cb_ceiling + TOL).sum(), float((drawn.cb_draw - drawn.cb_ceiling).max()) if len(drawn) else 0.)
            add(new, "CB_within_collateral_at_draw", len(drawn), (drawn.cb_draw > drawn.cb_collateral_capacity + TOL).sum(), float((drawn.cb_draw / drawn.cb_collateral_capacity).max()) if len(drawn) else 0., "value = max draw / collateral capacity")
            e = k.cb_loan_close - .93 * k.bonds_close
            add(new, "CB_collateral_still_held_at_year_end", len(e), (e > TOL).sum(), float(e.max()))
            add(new, "CB_draw_only_if_solvent", len(drawn), (drawn.cb_solvent != 1).sum(), 0.)
            if m.arm in ("B3CBP", "B4CBP"):
                v = k.cb_need_for_government.fillna(0).abs()
                add(new, "CB_no_government_demand", len(v), (v > TOL).sum(), float(v.max()))
            # reserves: the only change from the opening amount is the loan less the interest paid so far
            e = (k.reserves_close - k.reserves_close.iloc[0] - (k.cb_loan_close - k.cb_interest.cumsum())).abs()
            add(new, "CB_bank_reserve_identity", len(e), (e > TOL).sum(), float(e.max()))
            R = pd.read_csv(d / "Bank_Reserve_Entries.csv")
            for item, col, sign in (("central_bank_loan_draw", "cb_draw", 1), ("central_bank_loan_repayment", "cb_repaid", -1), ("central_bank_loan_interest", "cb_interest", -1)):
                s = R[R["item"] == item].groupby("year").signed_proxy_flow.sum().reindex(k.index).fillna(0.)
                e = (s - sign * k[col]).abs().loc[2027:]
                add(new, "CB_entries_match_" + col, len(e), (e > TOL).sum(), float(e.max()))

    # dividend cap from the previous year's operating cash (rebuilt from the output ledger and repayments)
    if m.arm.startswith(("B1", "B3", "B4")):
        L, Rp = pd.read_csv(d / "ledger.csv"), pd.read_csv(d / "repayments.csv")
        flow = []
        for T in (L, Rp):
            t = T[T.payer != T.payee]
            flow.append(t[t.payee == "NFC"].groupby("year").paid.sum())
            o = t[(t.payer == "NFC") & (t["item"] != "profit_linked_dividend") & ~t["item"].str.startswith("capex_purchase")]
            flow.append(-o.groupby("year").paid.sum())
        ocf = pd.concat(flow, axis=1).sum(axis=1)
        E = pd.read_csv(d / "enterprise_profit.csv").query("sector=='NFC'").set_index("year")
        yrs = range(2027, 2056)
        if m.arm == "B1STRICT":
            C = pd.read_csv(d / "Dividend_Cap_Annual.csv").set_index("year")
            e = (E.dividend_declared.reindex(C.index) - C.div_cap)
            add(new, "DIV_strict_within_cap", len(e), (e > TOL).sum(), float(e.max()))
        else:
            cap = ocf.reindex([y - 1 for y in yrs]).fillna(0.).clip(lower=0.)
            cap.index = list(yrs)
            # without the cap the declaration is the smaller of the existing payout and the after-tax profit (all B0 runs satisfy this)
            uncapped = pd.concat([E.dividend_proxy, (E.entrepreneurial_profit - E.tax_accrued).clip(lower=0.)], axis=1).min(axis=1).reindex(yrs)
            e = (E.dividend_declared.reindex(yrs) - uncapped.clip(upper=cap)).abs()
            add(new, "DIV_equals_min_of_uncapped_and_prior_cash", len(e), (e > TOL).sum(), float(e.max()),
                "value = max deviation; years where the cash cap binds: %d" % int((uncapped > cap + TOL).sum()))

    # government delivery held back for unpaid bills
    p = d / "Gov_Delivery_Annual.csv"
    if m.arm.startswith("B4"):
        if not (p.exists() and p.stat().st_size > 2):
            add(new, "GD_output_present", 1, 1, "")
        else:
            g = pd.read_csv(p)
            r = g[["gov_delivery_ratio", "ss_delivery_ratio"]]
            add(new, "GD_ratio_range", len(g), ((r < 0) | (r > 1)).any(axis=1).sum(), float(r.min().min()), "value = minimum ratio")
            full = g[(g.gov_delivery_ratio >= 1) & (g.ss_delivery_ratio >= 1)]
            cut = full[["cut_supplies", "cut_capital", "cut_inkind"]].abs().sum(axis=1)
            add(new, "GD_no_cut_at_full_delivery", len(full), (cut > TOL).sum(), float(cut.max()) if len(cut) else 0.)
            neg = g[["cut_supplies", "cut_capital", "cut_inkind"]].min(axis=1)
            add(new, "GD_cut_not_negative", len(g), (neg < -TOL).sum(), float((-neg).max()))

F = pd.DataFrame(flat); N = pd.DataFrame(new)
F.to_csv(out / "Checks_Fixed.csv", index=False); N.to_csv(out / "Checks_Candidate_Rules.csv", index=False)
for name, t in (("fixed", F), ("candidate rules", N)):
    bad = t[t.failures > 0]
    print(name, "runs:", t.tag.nunique(), "failing:", len(bad))
    if len(bad):
        print(bad[["tag", "check", "failures", "max_value"]].to_string(index=False))
