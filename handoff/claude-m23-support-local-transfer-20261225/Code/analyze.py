"""Aggregate the local-grant cases. Usage: analyze.py RUNS_DIR OUT_DIR"""
import csv, hashlib, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
p = lambda c: os.path.join(runs, "X_" + c)
rd = lambda c, f: pd.read_csv(os.path.join(p(c), f + ".csv"))
def wr(name, rows, head):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(head); w.writerows(rows)
CASES = [("M0B", "SQ", "all OFF after the code change"), ("SQLB", "SQ", "LAW only after the code change"), ("SQLG", "SQ", "LAW + local grant"), ("SQLG2", "SQ", "SQLG repeat"),
         ("FLG", "F", "F + LAW + local grant"), ("N3LG", "N3", "N3 + LAW + local grant"),
         ("M0", "SQ", "reference: previous delivery OFF"), ("SQL", "SQ", "reference: LAW only"), ("FL", "F", "reference: F + LAW"), ("N3L", "N3", "reference: N3 + LAW")]
h = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
csvs = lambda c: sorted(f for f in os.listdir(p(c)) if f.endswith(".csv"))
times = {}
tf = os.path.join(os.path.dirname(os.path.dirname(runs.rstrip("/"))), "times.txt")
for l in open(tf):
    t = l.split()
    if len(t) == 3 and t[1].startswith("exit="): times[t[0]] = t[2][4:]
rows = []
for c, pol, lab in CASES:
    k = rd(c, "Kernel_ON_Annual"); k = k[pd.to_numeric(k.year, errors="coerce").notna()]
    rows.append([c, pol, lab, len(csvs(c)), int(k.year.astype(int).min()), int(k.year.astype(int).max()), k.year.nunique(), times.get(c, "")])
wr("Run_Status.csv", rows, ["case", "policy", "label", "csv_files", "first_year", "last_year", "years", "seconds"])
pairs = [("M0B", "CR0"), ("M0B", "M0"), ("SQLB", "SQL"), ("SQLG2", "SQLG"), ("SQLG", "SQLB"), ("FLG", "FL"), ("N3LG", "N3L")]
rows = []
for a, b in pairs:
    pa, pb = p(a), p(b); common = [f for f in csvs(a) if f in csvs(b)]
    diff = [f for f in common if h(os.path.join(pa, f)) != h(os.path.join(pb, f))]
    rows.append([a, b, len(common), len(common) - len(diff), len(diff), ";".join(diff[:10])])
wr("Byte_Identity.csv", rows, ["case_a", "case_b", "csv_files", "byte_identical", "different", "different_files_first10"])
yrs = list(range(2026, 2033)) + [2035, 2040, 2055]
def ann(c):
    k = rd(c, "Kernel_ON_Annual"); k = k[pd.to_numeric(k.year, errors="coerce").notna()].copy(); k["year"] = k.year.astype(int)
    pt = rd(c, "Policy_Tax"); pt["year"] = pt.year.astype(int)
    d = k[["year", "real_gdp", "gdp_nominal", "HH_market_consumption", "HH_disposable", "NL_GOV", "NW_GOV"]].merge(pt[["year", "rate_food", "price_factor", "identified_vat", "cash"]], on="year", how="left")
    fs = rd(c, "Fiscal_Source_Components"); fs["year"] = pd.to_numeric(fs.year, errors="coerce")
    for s in ("CENTRAL", "LOCAL"):
        x = fs[fs.scope == s].set_index("year")
        d[f"{s}_transfer_in"] = d.year.map(x.transfer_in); d[f"{s}_transfer_out"] = d.year.map(x.transfer_out); d[f"{s}_consumption_tax"] = d.year.map(x.consumption_tax)
    sf = rd(c, "Native_Government_Scopes"); sf["year"] = pd.to_numeric(sf.year, errors="coerce")
    for s in ("CENTRAL", "LOCAL"):
        x = sf[sf.scope == s].set_index("year"); d[f"{s}_balance"] = d.year.map(x.balance); d[f"{s}_funding_uncovered"] = d.year.map(x.funding_uncovered); d[f"{s}_debt_close"] = d.year.map(x.debt_close)
    return d.set_index("year")
tabs = {c: ann(c) for c, _, _ in CASES}
rows = [[c, y] + [tb.loc[y, v] for v in tb.columns] for c, tb in tabs.items() for y in yrs if y in tb.index]
wr("Annual_Cases.csv", rows, ["case", "year"] + list(tabs["M0"].columns))
def diff(a, b, label):
    rows = []
    for y in yrs:
        for v in tabs[a].columns:
            rows.append([label, a, b, y, v, tabs[b].loc[y, v], tabs[a].loc[y, v], tabs[a].loc[y, v] - tabs[b].loc[y, v]])
    return rows
rows = []
for a, b, lab in [("SQLG", "SQLB", "local grant effect on SQ"), ("FLG", "FL", "local grant effect on F"), ("N3LG", "N3L", "local grant effect on N3"), ("SQLB", "M0B", "LAW effect on SQ (re-run)")]:
    rows += diff(a, b, lab)
wr("Annual_Differences.csv", rows, ["comparison", "case", "reference", "year", "variable", "reference_value", "case_value", "difference"])
# expected grant from the statutory rule and the stored food base: 0.22 x [vat_in_gross(base, 8%) - vat_in_gross(base, r)] with base = 0.25 x HH_market_consumption
def expected_grant(tb, y):
    if y < 2027 or y > 2029: return 0.0
    r = {2027: 0.0275, 2028: 0.01, 2029: 0.0625}[y]   # statutory path (hand-derived), independent of the policy's own rate (F's own 1 % is not compensated)
    base = 0.25 * tb.loc[y, "HH_market_consumption"]
    return 0.22 * (base * 0.08 / 1.08 - base * r / (1 + r))
rows = []
for c, ref in (("SQLG", "SQLB"), ("FLG", "FL"), ("N3LG", "N3L")):
    for y in yrs:
        din = tabs[c].loc[y, "LOCAL_transfer_in"] - tabs[ref].loc[y, "LOCAL_transfer_in"]
        dout = tabs[c].loc[y, "CENTRAL_transfer_out"] - tabs[ref].loc[y, "CENTRAL_transfer_out"]
        rows.append([c, y, din, dout, expected_grant(tabs[c], y), din - dout])
ll = []
for y in (2027, 2028, 2029, 2030):
    loss = tabs["M0B"].loc[y, "LOCAL_consumption_tax"] - tabs["SQLB"].loc[y, "LOCAL_consumption_tax"]
    g = tabs["SQLG"].loc[y, "LOCAL_transfer_in"] - tabs["SQLB"].loc[y, "LOCAL_transfer_in"]
    ll.append([y, loss, g, g - loss, g / loss if abs(loss) > 1e-12 else ""])
wr("Local_Loss_Coverage.csv", ll, ["year", "model_local_consumption_tax_loss_SQ", "grant_SQ", "grant_minus_loss", "grant_over_loss"])
wr("Grant_Check.csv", rows, ["case", "year", "local_transfer_in_delta", "central_transfer_out_delta", "expected_grant_from_rule", "symmetry_gap"])
rows = []
for c in tabs:
    gm = rd(c, "Government_Market"); gm = gm[pd.to_numeric(gm.year, errors="coerce").notna()]
    rows.append([c, float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()), float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max())])
wr("Constraint_Checks.csv", rows, ["case", "max_issue_identity_gap", "max_boj_underwriting", "max_reserves_added"])
rows = []
for c, _, _ in CASES:
    t = rd(c, "Transactions"); items = t["item"].astype(str)
    pt = rd(c, "Policy_Tax")
    rows.append([c, int(items.str.contains("rebate|support_payment|還元", case=False, regex=True).sum()), int(len(t)), int(sum("rebate" in x.lower() for x in pt.columns))])
wr("Native_Scan.csv", rows, ["case", "transaction_rows_with_rebate_or_support_item", "transaction_rows", "policy_tax_rebate_columns"])
print("analyze done")
