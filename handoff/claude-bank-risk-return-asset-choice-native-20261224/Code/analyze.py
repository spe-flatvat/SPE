"""Summaries of local raw runs (raw CSVs are not stored). Usage: analyze.py RUNS_DIR OUT_DIR
Cases (dirs X_<case> under RUNS_DIR): B0 baseline (overlay, all OFF), B (candidate B), B2 (repeat of B), BF (B with default
probability fixed at the floor: isolates the return effect), plus earlier-delivery cases R0, E, A, EA (existing results reused)."""
import csv, hashlib, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
CASES = ["B0", "B", "B2", "BF"]; OLD = ["R0", "E", "A", "EA"]
LABEL = {"B0": "baseline: overlay, all switches OFF", "B": "candidate B (booked rates + opening arrears)", "B2": "candidate B, repeat",
         "BF": "candidate B, default probability at floor (return effect only)", "R0": "previous delivery baseline", "E": "E (MEAN3)", "A": "A (PRORATA)", "EA": "E+A"}
RATE_NFC, RATE_DEP, COUPON, LGD, HOR = 0.0061, 0.0056, 0.00698, 0.5, 5.0
p = lambda c: os.path.join(runs, "X_" + c)
csvs = lambda d: sorted(f for f in os.listdir(d) if f.endswith(".csv")) if os.path.isdir(d) else []
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
rd = lambda c, n: pd.read_csv(os.path.join(p(c), n + ".csv"))
def wr(name, rows, cols):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(cols); w.writerows(rows)
times = {}
tf = os.path.join(runs, "..", "..", "times.txt")
for l in open(tf):
    t = l.split()
    if len(t) == 3 and t[1] == "exit=0": times[t[0]] = int(t[2].split("=")[1])
rows = []
for c in CASES + OLD:
    if not os.path.isdir(p(c)): continue
    y = sorted(rd(c, "Kernel_ON_Annual").year.astype(int))
    rows.append([c, LABEL[c], len(csvs(p(c))), y[0], y[-1], len(y), times.get(c, "")])
wr("Run_Status.csv", rows, ["case", "label", "csv_files", "first_year", "last_year", "years", "seconds_exit0"])
def ident(a, b):
    fa, fb = csvs(p(a)), csvs(p(b))
    same = [f for f in fa if f in fb and sha(os.path.join(p(a), f)) == sha(os.path.join(p(b), f))]
    return len(fa), len(same), [f for f in fa if f in fb and f not in same]
rows = []
for a, b in [("B0", "R0"), ("B2", "B"), ("B", "B0"), ("BF", "B0")]:
    if os.path.isdir(p(a)) and os.path.isdir(p(b)):
        n, s, d = ident(a, b); rows.append([a, b, n, s, len(d), ";".join(d[:10])])
wr("Byte_Identity.csv", rows, ["case_a", "case_b", "csv_files", "byte_identical", "different", "different_files_first10"])
def annual(c):
    k = rd(c, "Kernel_ON_Annual"); g = rd(c, "Government_Market"); cf = rd(c, "Corporate_Funding_Plan"); ch = rd(c, "Credit_Choice")
    d = k[["year", "real_gdp", "gdp_nominal", "I_nom"]].merge(g[["year", "offer", "fin_actual", "hh_actual", "ins_actual", "unraised"]], on="year", how="left")
    d = d.merge(cf[["year", "investment", "operating_cash", "credit_approval"]], on="year", how="left")
    nf = ch[ch.id == "NFC"][["year", "requested", "approved"]].rename(columns={"requested": "nfc_requested", "approved": "nfc_approved"})
    return d.merge(nf, on="year", how="left")
cols = ["real_gdp", "investment", "fin_actual", "hh_actual", "unraised", "nfc_approved"]
rows = []
for c in ["B", "BF", "E", "A", "EA"]:
    if not os.path.isdir(p(c)): continue
    m = annual("B0").merge(annual(c), on="year", suffixes=("_0", "_1"))
    for col in cols:
        for _, r in m.iterrows():
            rows.append([c, int(r.year), col, r[col + "_0"], r[col + "_1"], r[col + "_1"] - r[col + "_0"]])
wr("Annual_Differences.csv", rows, ["case", "year", "variable", "baseline", "case_value", "difference"])
rows = []
for c in ["B0", "B", "BF", "E", "A", "EA"]:
    if not os.path.isdir(p(c)): continue
    a = annual(c).set_index("year")
    for y in (2036, 2037, 2038, 2040, 2045, 2050, 2055):
        rows.append([c, y, a.at[y, "real_gdp"], a.at[y, "investment"], a.at[y, "fin_actual"], a.at[y, "hh_actual"], a.at[y, "unraised"], a.at[y, "nfc_approved"]])
    rows.append([c, "sum_2026_2055", a.real_gdp.sum(), a.investment.sum(), a.fin_actual.sum(), a.hh_actual.sum(), a.unraised.sum(), a.nfc_approved.sum()])
wr("Case_Summary.csv", rows, ["case", "year", "real_gdp", "investment", "bank_bond_executed", "hh_bond_executed", "gov_unraised", "nfc_loan_approved"])
# decision-time trace 2034-2040: opening arrears share -> default probability -> expected returns -> request/approval/execution -> constraints
rows = []
for c in ["B0", "B", "BF"]:
    ca = rd(c, "Credit_Annual").set_index("year"); cc = rd(c, "Capacity_Choice").set_index("year"); ch = rd(c, "Credit_Choice"); g = rd(c, "Government_Market").set_index("year")
    for y in range(2034, 2041):
        prev = ca.loc[y - 1] if (y - 1) in ca.index else None
        arr = float(prev.arrears_nfc_close) if prev is not None else float("nan"); nor = float(prev.normal_nfc_close) if prev is not None else float("nan")
        inc = arr + nor; share = arr / inc if inc > 1e-12 else 0.0
        pd_ = min(1.0, max(0.001, share)) if c != "BF" else 0.001
        e_loan = RATE_NFC - RATE_DEP - pd_ * LGD / HOR; e_bond = COUPON - RATE_DEP
        n = ch[(ch.year == y) & (ch.id == "NFC")].iloc[0]; b = ch[(ch.year == y) & (ch.id == "GOV")].iloc[0]
        rows.append([c, y, arr, inc, share, pd_, e_loan, e_bond, n.requested, n.approved, n.reason, b.requested, b.approved, b.reason,
                     g.at[y, "fin_actual"], g.at[y, "offer"], g.at[y, "unraised"], cc.at[y, "liquidity_before"], cc.at[y, "liquidity_after"], cc.at[y, "capital_before"], cc.at[y, "capital_after"]])
wr("Decision_Trace_2034_2040.csv", rows, ["case", "year", "opening_arrears_nfc", "opening_incremental_nfc", "arrears_share", "default_prob_used", "exp_net_return_loan", "exp_net_return_bond",
   "loan_requested", "loan_approved", "loan_reason", "bond_requested", "bond_approved", "bond_reason", "bond_executed", "gov_offer", "gov_unraised",
   "liquidity_before", "liquidity_after", "capital_before", "capital_after"])
# constraints on all cases
rows = []
for c in CASES:
    if not os.path.isdir(p(c)): continue
    g = rd(c, "Government_Market"); cc = rd(c, "Capacity_Choice").set_index("year"); ch = rd(c, "Credit_Choice")
    ident_ = (g.fin_actual + g.hh_actual + g.nfc_actual + g.ins_actual + g.unabsorbed - g.offer).abs().max()
    liq = ch.groupby("year").liq_used.sum(); cap = ch.groupby("year").cap_used.sum()
    rows.append([c, ident_, g.boj_underwriting.abs().max(), g.reserves_added.abs().max(), max(0.0, float((liq - cc.liquidity_before.reindex(liq.index)).max())),
                 max(0.0, float((cap - cc.capital_before.reindex(cap.index)).max())), float((ch.approved - ch.requested).max()),
                 float((g.fin_actual - g.fin_approved).abs().max())])
wr("Constraint_Checks.csv", rows, ["case", "max_issue_identity_gap", "max_boj_underwriting", "max_reserves_added", "max_liquidity_overuse", "max_capital_overuse", "max_approved_minus_requested", "max_bank_bond_executed_minus_approved"])
# booked rates actually used by the model
inv = rd("B0", "Bank_Interest_Invoices")
r = inv.groupby(["payer", "payee", "kind"]).rate.agg(["min", "max", "count"]).reset_index()
wr("Booked_Rates.csv", r.values.tolist(), ["payer", "payee", "kind", "rate_min", "rate_max", "years"])
print("analyze done")
