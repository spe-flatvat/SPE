"""Summaries of the local raw runs (raw CSVs are not stored). Usage: analyze.py RUNS_DIR OUT_DIR
Runs: X_T0 (original stage, same environment), X_R0 (overlay, all flags off), X_E, X_A, X_EA, X_EA2,
plus the earlier M22 CM_ON (path given by --prev)."""
import csv, hashlib, os, sys
import pandas as pd

runs, out = sys.argv[1], sys.argv[2]
prev = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out, exist_ok=True)
CASES = ["T0", "R0", "E", "A", "EA", "EA2"]
LABEL = {"T0": "original stage (no overlay)", "R0": "overlay, all flags OFF", "E": "expectation MEAN3 only",
         "A": "bank allocation PRORATA only", "EA": "both", "EA2": "both, repeat"}
def p(c): return os.path.join(runs, "X_" + c)
def csvs(d): return sorted(f for f in os.listdir(d) if f.endswith(".csv")) if os.path.isdir(d) else []
def sha(f): return hashlib.sha256(open(f, "rb").read()).hexdigest()
def rd(c, name):
    f = os.path.join(p(c), name + ".csv")
    return pd.read_csv(f) if os.path.exists(f) else None
def wr(name, rows, cols):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(cols); w.writerows(rows)

# 1. status + byte identity
times = {}
tf = os.path.join(runs, "..", "..", "times.txt")
if os.path.exists(tf):
    for l in open(tf):
        t = l.split()
        if len(t) == 3 and t[0] in CASES and t[1] == "exit=0": times[t[0]] = int(t[2].split("=")[1])
rows = []
for c in CASES:
    ann = rd(c, "Kernel_ON_Annual")
    yrs = sorted(ann.year.astype(int).tolist()) if ann is not None else []
    rows.append([c, LABEL[c], len(csvs(p(c))), yrs[0] if yrs else "", yrs[-1] if yrs else "", len(yrs), times.get(c, "")])
wr("Run_Status.csv", rows, ["case", "label", "csv_files", "first_year", "last_year", "years", "seconds_exit0"])

def identity(a, b):
    fa, fb = csvs(a), csvs(b)
    same = [f for f in fa if f in fb and sha(os.path.join(a, f)) == sha(os.path.join(b, f))]
    diff = [f for f in fa if f in fb and f not in same]
    return len(fa), len(fb), len(same), diff
pairs = [("R0", "T0", p("R0"), p("T0")), ("EA2", "EA", p("EA2"), p("EA")), ("T0", "M22_CM_ON", p("T0"), prev), ("R0", "M22_CM_ON", p("R0"), prev)]
rows = []
for a, b, pa, pb in pairs:
    if pb and os.path.isdir(pa) and os.path.isdir(pb):
        na, nb, ns, diff = identity(pa, pb)
        rows.append([a, b, na, nb, ns, len(diff), ";".join(diff[:12])])
wr("Byte_Identity.csv", rows, ["case_a", "case_b", "csv_a", "csv_b", "byte_identical", "different", "different_files_first12"])

# 2. annual summary and differences
def annual(c):
    k = rd(c, "Kernel_ON_Annual"); g = rd(c, "Government_Market"); cr = rd(c, "Credit_Annual"); cf = rd(c, "Corporate_Funding_Plan")
    d = k[["year", "gdp_nominal", "real_gdp", "I_nom", "C_hh"]].copy()
    d = d.merge(g[["year", "offer", "fin_actual", "hh_actual", "nfc_actual", "ins_actual", "unraised", "unabsorbed"]], on="year", how="left")
    d = d.merge(cf[["year", "operating_cash", "credit_request", "credit_approval", "investment", "expected_real_gdp", "opening_application", "usable_new_approval"]], on="year", how="left")
    return d
base = annual("R0")
cols = ["gdp_nominal", "real_gdp", "I_nom", "C_hh", "fin_actual", "hh_actual", "unraised", "credit_approval", "investment", "operating_cash"]
rows = []; first = []
for c in ["E", "A", "EA"]:
    if not os.path.isdir(p(c)): continue
    a = annual(c); m = base.merge(a, on="year", suffixes=("_0", "_1"))
    fd = {}
    for col in cols:
        d = (m[col + "_1"] - m[col + "_0"])
        for _, r in m.assign(d=d).iterrows():
            rows.append([c, int(r.year), col, r[col + "_0"], r[col + "_1"], r.d])
        nz = m.year[(d.abs() > 1e-8)]
        fd[col] = int(nz.min()) if len(nz) else ""
    first.append([c] + [fd[col] for col in cols])
wr("Annual_Differences.csv", rows, ["case", "year", "variable", "R0", "case_value", "difference"])
wr("First_Divergence.csv", first, ["case"] + cols)

# interaction: EA - R0 vs (E-R0)+(A-R0)
rows = []
if all(os.path.isdir(p(c)) for c in ["E", "A", "EA"]):
    Aa = {c: annual(c).set_index("year") for c in ["R0", "E", "A", "EA"]}
    for col in cols:
        for y in Aa["R0"].index:
            e = Aa["E"].at[y, col] - Aa["R0"].at[y, col]; a = Aa["A"].at[y, col] - Aa["R0"].at[y, col]; b = Aa["EA"].at[y, col] - Aa["R0"].at[y, col]
            rows.append([col, int(y), e, a, b, b - e - a])
wr("Effect_Decomposition.csv", rows, ["variable", "year", "E_only", "A_only", "both", "interaction_both_minus_sum"])

# 3. 2035-2039 trace
rows = []
for c in ["R0", "E", "A", "EA"]:
    if not os.path.isdir(p(c)): continue
    g = rd(c, "Government_Market"); cc = rd(c, "Capacity_Choice"); ch = rd(c, "Credit_Choice")
    for y in range(2035, 2040):
        gm = g[g.year == y].iloc[0]; cp = cc[cc.year == y].iloc[0]
        nfc = ch[(ch.year == y) & (ch.id == "NFC")].iloc[0]; gov = ch[(ch.year == y) & (ch.id == "GOV")].iloc[0]
        rows.append([c, y, gm.offer, gm.fin_order, gm.fin_actual, gm.hh_actual, gm.nfc_actual, gm.ins_actual, gm.unraised,
                     nfc.requested, nfc.approved, nfc.reason, gov.requested, gov.approved, gov.reason,
                     cp.liquidity_before, cp.liquidity_after, cp.capital_before, cp.capital_after])
wr("Trace_2035_2039.csv", rows, ["case", "year", "gov_offer", "bank_gov_order", "bank_gov_actual", "hh_actual", "nfc_actual", "ins_actual", "unraised",
   "nfc_loan_requested", "nfc_loan_approved", "nfc_loan_reason", "gov_requested", "gov_approved", "gov_reason",
   "liquidity_before", "liquidity_after", "capital_before", "capital_after"])

# 4. constraint / conservation checks on every completed case
rows = []
for c in CASES:
    if not os.path.isdir(p(c)): continue
    g = rd(c, "Government_Market"); cc = rd(c, "Capacity_Choice"); ch = rd(c, "Credit_Choice")
    if g is None: continue
    ident = (g.fin_actual + g.hh_actual + g.nfc_actual + g.ins_actual + g.unabsorbed - g.offer).abs().max()
    boj = g.boj_underwriting.abs().max(); res = g.reserves_added.abs().max()
    liq = ch.groupby("year").liq_used.sum(); cap = ch.groupby("year").cap_used.sum()
    cm = cc.set_index("year")
    vl = max(0.0, float((liq - cm.liquidity_before.reindex(liq.index)).max()))
    vc = max(0.0, float((cap - cm.capital_before.reindex(cap.index)).max()))
    ap = ch[ch.id != "GOV"]; over = float((ch.approved - ch.requested).max())
    rows.append([c, ident, boj, res, vl, vc, over])
wr("Constraint_Checks.csv", rows, ["case", "max_abs_issue_identity_gap", "max_abs_boj_underwriting", "max_abs_reserves_added",
   "max_liquidity_overuse", "max_capital_overuse", "max_approved_minus_requested"])

# 5. expectation error (opening-only forms, accepted R0 cash history)
cf = rd("R0", "Corporate_Funding_Plan")
oc = cf.set_index("year").operating_cash
rows = []
ys = [y for y in oc.index if y >= 2029]
for y in ys:
    h = [oc.get(k) for k in range(y - 3, y) if k in oc.index and oc.get(k) == oc.get(k)]
    last = oc.get(y - 1); mean3 = sum(h[-3:]) / len(h[-3:]) if h else None
    rows.append([y, oc[y], last, mean3, oc[y] - last if last is not None else "", oc[y] - mean3 if mean3 is not None else ""])
wr("Expectation_Forms_R0_History.csv", rows, ["year", "realised_operating_cash_R0", "expect_LAST", "expect_MEAN3", "error_LAST", "error_MEAN3"])
# 6. totals 2026-2055 and selected years
rows = []
for c in ["R0", "E", "A", "EA"]:
    a = annual(c).set_index("year")
    for y in (2036, 2037, 2040, 2045, 2050, 2055):
        rows.append([c, y, a.at[y, "real_gdp"], a.at[y, "investment"], a.at[y, "fin_actual"], a.at[y, "hh_actual"], a.at[y, "unraised"], a.at[y, "credit_approval"]])
    rows.append([c, "sum_2026_2055", a.real_gdp.sum(), a.investment.sum(), a.fin_actual.sum(), a.hh_actual.sum(), a.unraised.sum(), a.credit_approval.sum()])
wr("Case_Summary.csv", rows, ["case", "year", "real_gdp", "investment", "bank_gov_actual", "hh_gov_actual", "gov_unraised", "credit_approval"])
print("analyze done")
