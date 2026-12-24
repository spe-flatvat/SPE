"""Summaries of local raw runs (raw CSVs are not stored). Usage: analyze.py RUNS_DIR OUT_DIR
Cases (dirs X_<case>): CR0 baseline (overlay, all OFF), CRR risk only, CRP risk+price (no firm hurdle, sensitivity),
CR risk+price+hurdle (whole candidate), CR2 repeat of CR; earlier fixed cases B0, B, BF, E, A, EA are reused."""
import csv, hashlib, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
NEW = ["CR0", "CRR", "CRP", "CR", "CR2"]; OLD = ["B0", "B", "BF", "E", "A", "EA"]
LABEL = {"CR0": "baseline: all switches OFF", "CRR": "CR risk formation only", "CRP": "CR risk + pricing, firm hurdle OFF (sensitivity)",
         "CR": "CR whole: risk + pricing + firm hurdle", "CR2": "CR whole, repeat", "B0": "previous baseline", "B": "previous B", "BF": "previous BF", "E": "previous E", "A": "previous A", "EA": "previous E+A"}
p = lambda c: os.path.join(runs, "X_" + c)
csvs = lambda d: sorted(f for f in os.listdir(d) if f.endswith(".csv")) if os.path.isdir(d) else []
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
rd = lambda c, n: pd.read_csv(os.path.join(p(c), n + ".csv"), low_memory=False)
def wr(name, rows, cols):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(cols); w.writerows(rows)
times = {}
for l in open(os.path.join(runs, "..", "..", "times.txt")):
    t = l.split()
    if len(t) == 3 and t[1] == "exit=0": times[t[0]] = int(t[2].split("=")[1])
rows = []
for c in NEW + OLD:
    if os.path.isdir(p(c)):
        y = sorted(rd(c, "Kernel_ON_Annual").year.astype(int)); rows.append([c, LABEL[c], len(csvs(p(c))), y[0], y[-1], len(y), times.get(c, "")])
wr("Run_Status.csv", rows, ["case", "label", "csv_files", "first_year", "last_year", "years", "seconds_exit0"])
def ident(a, b):
    fa, fb = csvs(p(a)), csvs(p(b))
    same = [f for f in fa if f in fb and sha(os.path.join(p(a), f)) == sha(os.path.join(p(b), f))]
    return len(fa), len(same), [f for f in fa if f in fb and f not in same]
rows = []
for a, b in [("CR0", "B0"), ("CR2", "CR"), ("CRR", "CR0"), ("CRP", "CR0"), ("CR", "CR0"), ("CRR", "B")]:
    if os.path.isdir(p(a)) and os.path.isdir(p(b)):
        n, s, d = ident(a, b); rows.append([a, b, n, s, len(d), ";".join(d[:8])])
wr("Byte_Identity.csv", rows, ["case_a", "case_b", "csv_files", "byte_identical", "different", "different_files_first8"])
# numeric comparison of the real-economy files between CRR and B (same decisions? differences only in diagnostic columns?)
rows = []
if os.path.isdir(p("CRR")) and os.path.isdir(p("B")):
    for f in csvs(p("CRR")):
        if f in csvs(p("B")):
            a, b = rd("CRR", f[:-4]), rd("B", f[:-4])
            common = [c for c in a.columns if c in b.columns]
            if len(a) != len(b): rows.append([f, "ROWS_DIFFER", len(a), len(b), "", ""]); continue
            mx = 0.0; bad = 0
            for c in common:
                if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]) and not pd.api.types.is_bool_dtype(a[c]) and not pd.api.types.is_bool_dtype(b[c]):
                    d = float((a[c] - b[c]).abs().max()) if len(a) else 0.0
                    if d == d and d > 1e-9: bad += 1
                    mx = max(mx, d if d == d else 0.0)
            rows.append([f, "COMPARED", len(a), len(b), bad, mx])
wr("Numeric_CRR_vs_B.csv", rows, ["file", "status", "rows_a", "rows_b", "numeric_columns_over_1e-9", "max_abs_diff"])
def annual(c):
    k = rd(c, "Kernel_ON_Annual"); g = rd(c, "Government_Market"); cf = rd(c, "Corporate_Funding_Plan"); ca = rd(c, "Credit_Annual"); ca = ca[ca.status != "FIXED_ANCHOR"].copy()
    ca["year"] = ca.year.astype(int)
    d = k[["year", "real_gdp"]].merge(g[["year", "offer", "fin_actual", "hh_actual", "unraised"]], on="year", how="left").merge(cf[["year", "investment", "operating_cash"]], on="year", how="left")
    return d.merge(ca[["year", "demand_nfc", "approved_nfc", "executed_nfc", "arrears_nfc_close", "incremental_loans_close", "provision"]], on="year", how="left")
cols = ["real_gdp", "investment", "fin_actual", "unraised", "demand_nfc", "executed_nfc"]
rows = []
for c in ["CRR", "CRP", "CR", "B"]:
    if os.path.isdir(p(c)):
        m = annual("CR0").merge(annual(c), on="year", suffixes=("_0", "_1"))
        for col in cols:
            for _, r in m.iterrows(): rows.append([c, int(r.year), col, r[col + "_0"], r[col + "_1"], r[col + "_1"] - r[col + "_0"]])
wr("Annual_Differences.csv", rows, ["case", "year", "variable", "baseline", "case_value", "difference"])
rows = []
for c in ["CR0", "CRR", "CRP", "CR", "B", "BF"]:
    if not os.path.isdir(p(c)): continue
    a = annual(c).set_index("year")
    for y in (2036, 2037, 2038, 2040, 2045, 2050, 2055):
        rows.append([c, y, a.at[y, "real_gdp"], a.at[y, "investment"], a.at[y, "fin_actual"], a.at[y, "unraised"], a.at[y, "executed_nfc"]])
    rows.append([c, "sum_2026_2055", a.real_gdp.sum(), a.investment.sum(), a.fin_actual.sum(), a.unraised.sum(), a.executed_nfc.sum()])
wr("Case_Summary.csv", rows, ["case", "year", "real_gdp", "investment", "bank_bond_executed", "gov_unraised", "nfc_loan_executed"])
# decision/credit trace 2033-2042 for the CR cases
rows = []
for c in ["CRR", "CRP", "CR"]:
    if not os.path.isdir(p(c)): continue
    ca = rd(c, "Credit_Annual"); ca = ca[ca.status != "FIXED_ANCHOR"].copy(); ca["year"] = ca.year.astype(int); ca = ca.set_index("year")
    inv = rd(c, "Bank_Interest_Invoices"); inv = inv[(inv.payer == "NFC") & (inv.kind == "loan")].set_index("year")
    bi = rd(c, "Bank_Income_Annual").set_index("year"); cc = rd(c, "Capacity_Choice").set_index("year"); g = rd(c, "Government_Market").set_index("year")
    for y in range(2033, 2043):
        r = ca.loc[y]
        rows.append([c, y, r.cr_status, r.cr_pcum, r.cr_loss_given, r.cr_el, r.cr_quote, r.cr_demand_plan, r.cr_hurdle_rho, r.cr_hurdle_declined,
                     r.demand_nfc, r.approved_nfc, r.executed_nfc, r.new_arrears, r.arrears_nfc_close, r.provision, inv.at[y, "stock_open"], inv.at[y, "rate"], inv.at[y, "accrued"], inv.at[y, "cash"],
                     bi.at[y, "fin_profit"], bi.at[y, "capital_ratio_close"], cc.at[y, "liquidity_before"], cc.at[y, "liquidity_after"], g.at[y, "fin_actual"], g.at[y, "unraised"]])
wr("Credit_Trace_2033_2042.csv", rows, ["case", "year", "risk_status", "p_cum", "loss_given", "el_annual", "quote", "firm_request_plan", "firm_return_rho", "firm_declined",
   "demand_to_bank", "approved", "executed", "new_arrears", "arrears_close", "provision", "nfc_loan_stock_open", "contract_rate_invoiced", "interest_accrued", "interest_cash",
   "fin_profit", "bank_capital_ratio", "liquidity_before", "liquidity_after", "bank_bond_executed", "gov_unraised"])
# constraints on all new cases
rows = []
for c in NEW:
    if not os.path.isdir(p(c)): continue
    g = rd(c, "Government_Market"); cc = rd(c, "Capacity_Choice").set_index("year"); ch = rd(c, "Credit_Choice")
    liq = ch.groupby("year").liq_used.sum(); cap = ch.groupby("year").cap_used.sum()
    rows.append([c, (g.fin_actual + g.hh_actual + g.nfc_actual + g.ins_actual + g.unabsorbed - g.offer).abs().max(), g.boj_underwriting.abs().max(), g.reserves_added.abs().max(),
                 max(0.0, float((liq - cc.liquidity_before.reindex(liq.index)).max())), max(0.0, float((cap - cc.capital_before.reindex(cap.index)).max())),
                 float((ch.approved - ch.requested).max()), float((g.fin_actual - g.fin_approved).abs().max())])
wr("Constraint_Checks.csv", rows, ["case", "max_issue_identity_gap", "max_boj_underwriting", "max_reserves_added", "max_liquidity_overuse", "max_capital_overuse", "max_approved_minus_requested", "max_bank_bond_executed_minus_approved"])
# interest ledger consistency: accrued NFC loan interest per year = booked + premium, cash <= accrued
rows = []
for c in ["CR0", "CRP", "CR"]:
    if not os.path.isdir(p(c)): continue
    inv = rd(c, "Bank_Interest_Invoices"); n = inv[(inv.payer == "NFC") & (inv.kind == "loan")]
    f = inv[(inv.payer == "HH") & (inv.kind == "loan")]
    rows.append([c, float((n.accrued - n.potential).abs().max()), float((n.cash - n.accrued).max()), float(n.unpaid.max()), float(n.rate.max()), float(n.rate.min()), float(n.accrued.sum())])
wr("Interest_Ledger.csv", rows, ["case", "max_abs_accrued_minus_potential", "max_cash_minus_accrued", "max_unpaid", "max_invoiced_rate", "min_invoiced_rate", "sum_accrued_nfc_loan_interest"])
print("analyze done")
