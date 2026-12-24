"""Aggregate the M23 cases. Usage: analyze.py RUNS_DIR OUT_DIR   (RUNS_DIR holds X_<case> directories with the 85 CSVs of each run)"""
import hashlib, os, sys, csv
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
p = lambda c: os.path.join(runs, "X_" + c)
rd = lambda c, f: pd.read_csv(os.path.join(p(c), f + ".csv"))
def wr(name, rows, head):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(head); w.writerows(rows)
CASES = [("M0", "SQ", "all OFF (previous fixed premise)"), ("SQL", "SQ", "SPE_M23_FOOD_VAT=LAW"), ("SQL2", "SQ", "SQL repeat"), ("SQY", "SQ", "SPE_M23_FOOD_VAT=LAW_YEAR (sensitivity)"),
         ("F0", "F", "F, all OFF"), ("FL", "F", "F + LAW"), ("FA", "F", "F, F start April only (SPE_M23_F_START=APR)"), ("FLA", "F", "F + LAW + F start April"),
         ("N30", "N3", "N3, all OFF"), ("N3L", "N3", "N3 + LAW"), ("N3L2", "N3", "N3L repeat")]
def h(path): return hashlib.sha256(open(path, "rb").read()).hexdigest()
def csvs(c): return sorted(f for f in os.listdir(p(c)) if f.endswith(".csv"))
# run status
times = {}
tf = os.path.join(os.path.dirname(os.path.dirname(runs.rstrip("/"))), "times.txt")
for l in open(tf):
    t = l.split()
    if len(t) == 3 and t[1].startswith("exit="): times[t[0]] = (t[1][5:], t[2][4:])
rows = []
for c, pol, lab in CASES:
    if not os.path.isdir(p(c)): rows.append([c, pol, lab, "MISSING", "", "", "", ""]); continue
    k = rd(c, "Kernel_ON_Annual"); k = k[pd.to_numeric(k.year, errors="coerce").notna()]
    rows.append([c, pol, lab, len(csvs(c)), int(k.year.astype(int).min()), int(k.year.astype(int).max()), k.year.nunique(), times.get(c, ("", ""))[1]])
wr("Run_Status.csv", rows, ["case", "policy", "label", "csv_files", "first_year", "last_year", "years", "seconds"])
# byte identity
pairs = [("M0", "CR0"), ("SQL2", "SQL"), ("N3L2", "N3L"), ("FL", "F0"), ("SQL", "M0"), ("SQY", "M0"), ("N3L", "N30"), ("FA", "F0"), ("FLA", "FL")]
rows = []
for a, b in pairs:
    pa = p(a); pb = p(b)
    if not (os.path.isdir(pa) and os.path.isdir(pb)): rows.append([a, b, "", "", "", "MISSING"]); continue
    fa, fb = csvs(a), csvs(b)
    common = [f for f in fa if f in fb]
    diff = [f for f in common if h(os.path.join(pa, f)) != h(os.path.join(pb, f))]
    rows.append([a, b, len(common), len(common) - len(diff), len(diff), ";".join(diff[:8])])
wr("Byte_Identity.csv", rows, ["case_a", "case_b", "csv_files", "byte_identical", "different", "different_files_first8"])
# annual comparison
yrs = [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2035, 2040, 2045, 2050, 2055]
def ann(c):
    k = rd(c, "Kernel_ON_Annual"); k = k[pd.to_numeric(k.year, errors="coerce").notna()].copy(); k["year"] = k.year.astype(int)
    pt = rd(c, "Policy_Tax"); pt["year"] = pt.year.astype(int)
    d = k[["year", "real_gdp", "gdp_nominal", "HH_market_consumption", "HH_disposable", "NL_GOV", "NW_GOV", "defl"]].merge(
        pt[["year", "rate_standard", "rate_food", "price_factor", "identified_vat", "remainder_held", "cash"]], on="year", how="left")
    return d.set_index("year")
tabs = {c: ann(c) for c, _, _ in CASES if os.path.isdir(p(c))}
rows = []
for c, tb in tabs.items():
    for y in yrs:
        if y in tb.index: rows.append([c, y] + [tb.loc[y, v] for v in tb.columns])
wr("Annual_Cases.csv", rows, ["case", "year"] + list(next(iter(tabs.values())).columns))
def diff(a, b, label):
    rows = []
    if a in tabs and b in tabs:
        for y in yrs:
            if y in tabs[a].index and y in tabs[b].index:
                for v in ("real_gdp", "gdp_nominal", "HH_market_consumption", "HH_disposable", "NL_GOV", "NW_GOV", "price_factor", "identified_vat", "cash", "rate_food"):
                    rows.append([label, a, b, y, v, tabs[b].loc[y, v], tabs[a].loc[y, v], tabs[a].loc[y, v] - tabs[b].loc[y, v]])
    return rows
rows = []
for a, b, lab in [("SQL", "M0", "common law effect on SQ"), ("N3L", "N30", "common law effect on N3"), ("FL", "F0", "law on F (expect none)"), ("FA", "F0", "F April start vs F January start"),
                  ("FLA", "FL", "F April start with law"), ("SQY", "SQL", "annual-start approximation vs month weighted"), ("F0", "M0", "F vs previous SQ"), ("FL", "SQL", "F vs SQ with law (F-specific)"),
                  ("N30", "M0", "N3 vs previous SQ"), ("N3L", "SQL", "N3 vs SQ with law (N3-specific)")]:
    rows += diff(a, b, lab)
wr("Annual_Differences.csv", rows, ["comparison", "case", "reference", "year", "variable", "reference_value", "case_value", "difference"])
# independent re-derivation of rates and the price factor
exp_sq_law = {2026: .08, 2027: .0275, 2028: .01, 2029: .0625}
rows = []
for c, tb in tabs.items():
    for y in tb.index:
        if y < 2027: continue
        rs, rf, pf = tb.loc[y, "rate_standard"], tb.loc[y, "rate_food"], tb.loc[y, "price_factor"]
        pf_exp = (1 + .75 * rs + .25 * rf) / (1.1 - .02 * .25)
        rows.append([c, y, rs, rf, pf, pf_exp, abs(pf - pf_exp)])
wr("Price_Factor_Check.csv", rows, ["case", "year", "rate_standard", "rate_food", "price_factor", "price_factor_expected", "abs_diff"])
# independent identity: identified VAT = household market consumption x (0.75 r_std/(1+r_std) + 0.25 r_food/(1+r_food)) (food share 0.25 of the gross base)
rows = []
for c, tb in tabs.items():
    for y in tb.index:
        if y < 2027: continue
        rs, rf = tb.loc[y, "rate_standard"], tb.loc[y, "rate_food"]
        exp = tb.loc[y, "HH_market_consumption"] * (.75 * rs / (1 + rs) + .25 * rf / (1 + rf))
        rows.append([c, y, rs, rf, tb.loc[y, "HH_market_consumption"], tb.loc[y, "identified_vat"], exp, abs(tb.loc[y, "identified_vat"] - exp)])
wr("VAT_Identity_Check.csv", rows, ["case", "year", "rate_standard", "rate_food", "HH_market_consumption", "identified_vat", "identified_vat_expected", "abs_diff"])
# constraint checks (same definitions as the previous deliveries)
rows = []
for c, pol, lab in CASES:
    if not os.path.isdir(p(c)): continue
    gm = rd(c, "Government_Market"); gm = gm[pd.to_numeric(gm.year, errors="coerce").notna()].copy()
    gap = (gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()
    rows.append([c, int(gm.shape[0]), float(gap), float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max())])
wr("Constraint_Checks.csv", rows, ["case", "government_market_rows", "max_issue_identity_gap", "max_boj_underwriting", "max_reserves_added"])
print("analyze done")
