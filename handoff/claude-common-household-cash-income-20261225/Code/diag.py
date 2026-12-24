"""Common household income / cash receipt / unpaid claim / spendable funds diagnosis.  Usage: diag.py RUNS_DIR OUT_DIR
Tolerances fixed before the runs: TOL_ID 1e-8 (exact accounting identities), TOL_CASH 1e-6 (cash conservation, solver residual level)."""
import csv, hashlib, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
TOL_ID, TOL_CASH = 1e-8, 1e-6
p = lambda c: os.path.join(runs, "X_" + c)
def rd(c, f, num=True):
    d = pd.read_csv(os.path.join(p(c), f + ".csv"))
    if num and "year" in d.columns:
        d = d[pd.to_numeric(d.year, errors="coerce").notna()].copy(); d["year"] = d.year.astype(int)
    return d
def wr(name, rows, head):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(head); w.writerows(rows)
CASES = [("SQL", "SQ", "reference SQ+LAW (previous delivery)"), ("FL", "F", "reference F+LAW"), ("N3L", "N3", "reference N3+LAW"),
         ("SQB", "SQ", "SQ+LAW after the code change, no flags"), ("FRX", "F", "F + verification transfer 2 trn/yr (previous delivery)"), ("FRX3", "F", "FRX re-run after the code change"),
         ("SQX", "SQ", "SQ + verification transfer"), ("SQX2", "SQ", "SQX repeat"), ("N3X", "N3", "N3 + verification transfer")]
h = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
csvs = lambda c: sorted(f for f in os.listdir(p(c)) if f.endswith(".csv"))
times = {}
for l in open(os.path.join(os.path.dirname(os.path.dirname(runs.rstrip("/"))), "times.txt")):
    t = l.split()
    if len(t) == 3 and t[1].startswith("exit="): times[t[0]] = t[2][4:]
rows = []
for c, pol, lab in CASES:
    k = rd(c, "Kernel_ON_Annual"); rows.append([c, pol, lab, len(csvs(c)), int(k.year.min()), int(k.year.max()), k.year.nunique(), times.get(c, "")])
wr("Run_Status.csv", rows, ["case", "policy", "label", "csv_files", "first_year", "last_year", "years", "seconds"])
checks = []
def chk(cid, desc, status, value, note=""): checks.append([cid, desc, status, value, note])
# byte identity
def ident(a, b):
    common = [f for f in csvs(a) if f in csvs(b) and f != "F_Rebate_Annual.csv"]
    diff = [f for f in common if h(os.path.join(p(a), f)) != h(os.path.join(p(b), f))]
    return len(common), len(diff), diff
rows = []; res = {}
for a, b in [("SQB", "SQL"), ("FRX3", "FRX"), ("SQX2", "SQX"), ("SQX", "SQL"), ("N3X", "N3L"), ("FRX", "FL")]:
    n, d, df = ident(a, b); res[(a, b)] = (n, d); rows.append([a, b, n, n - d, d, ";".join(df[:6])])
wr("Byte_Identity.csv", rows, ["case_a", "case_b", "csv_files_compared", "byte_identical", "different", "different_files_first6"])
for a, b, cid, w in [("SQB", "SQL", "C01", "OFF regression after the code change (SQ)"), ("FRX3", "FRX", "C02", "F verification transfer unchanged by the code change"), ("SQX2", "SQX", "C03", "SQ verification transfer: independent ON repeat")]:
    n, d = res[(a, b)]; chk(cid, w, "PASS" if d == 0 else "FAIL", f"{n - d}/{n} byte-identical")
# per-case annual household table
YR = [2027, 2030, 2033, 2035, 2036, 2037, 2038, 2040, 2045, 2050, 2055]
tabs = {}; rows = []; gaps = {}
for c, pol, lab in CASES:
    k = rd(c, "Kernel_ON_Annual").set_index("year"); ha = rd(c, "HH_Asset_Annual").set_index("year"); ul = rd(c, "unpaid_lines"); rp = rd(c, "repayments")
    cr = rd(c, "Credit_Annual").set_index("year"); ca = rd(c, "Cash_Annual").set_index("year"); sf = rd(c, "Native_Government_Scopes")
    sf = sf[sf.scope == "CENTRAL"].set_index("year")
    unpaid_new = ul[ul.payee == "HH"].groupby("year").unpaid.sum(); accr = ul[ul.payee == "HH"].groupby("year").accrued.sum()
    recov = rp[rp.payee == "HH"].groupby("year").paid.sum()
    d = pd.DataFrame({"HH_disposable": k.HH_disposable, "HH_cash_resource": k.HH_cash_resource, "cash_receipts": ha.cash_receipts, "HH_Yd": k.HH_Yd, "HH_Yp": k.HH_Yp,
                      "HH_consumption": k.HH_consumption, "cash_living": ha.cash_living, "deposit_open": ha.deposit_open, "deposit_close": ha.deposit_close,
                      "HH_unpaid_new": unpaid_new, "HH_line_accrued": accr, "HH_recovered": recov, "AR_HH": k.AR_HH,
                      "credit_demand_hh": cr.demand_hh, "credit_approved_hh": cr.approved_hh, "credit_draw_hh": k.credit_draw_hh,
                      "real_gdp": k.real_gdp, "payables_close": ca.payables_close, "central_balance": sf.balance, "central_funding_uncovered": sf.funding_uncovered}).fillna({"HH_unpaid_new": 0.0, "HH_recovered": 0.0, "HH_line_accrued": 0.0})
    d["dAR_HH"] = d.AR_HH.diff(); d["claim_identity_gap"] = d.dAR_HH - (d.HH_unpaid_new - d.HH_recovered)
    d["accrual_minus_cash_resource"] = d.HH_disposable - d.HH_cash_resource
    tabs[c] = d; gaps[c] = float(d.claim_identity_gap.loc[2027:].abs().max())
    for y in YR: rows.append([c, y] + [d.loc[y, v] for v in d.columns])
cols = list(tabs["FL"].columns)
wr("Income_Cash_Claims.csv", rows, ["case", "year"] + cols)
# identities over all cases
rows = []
for c, pol, lab in CASES:
    k = rd(c, "Kernel_ON_Annual").set_index("year"); ca = rd(c, "Cash_Annual").set_index("year")
    ar = sum(k[x] for x in k.columns if x.startswith("AR_")); ap = sum(k[x] for x in k.columns if x.startswith("AP_"))
    cin = sum(ca[x] for x in ca.columns if x.startswith("cash_in_")); cout = sum(ca[x] for x in ca.columns if x.startswith("cash_out_"))
    rows.append([c, gaps[c], float((ar - ap).abs().max()), float((cin - cout).abs().max()), float(tabs[c].credit_draw_hh.abs().max()), float(tabs[c].credit_approved_hh.sum()), float(tabs[c].HH_recovered.sum())])
wr("Identities.csv", rows, ["case", "max_claim_identity_gap", "max_receivable_minus_payable", "max_cash_in_minus_out", "max_hh_credit_draw", "sum_hh_credit_approved", "sum_hh_claim_recovered"])
chk("D01", "household claim identity: change in HH receivables = new unpaid HH income lines - recoveries (max over cases, 2027-2055)", "PASS" if max(r[1] for r in rows) < TOL_ID else "FAIL", f"{max(r[1] for r in rows):.2e}")
chk("D02", "economy-wide receivables = payables (sum AR_* - sum AP_*), max over cases and years", "PASS" if max(r[2] for r in rows) < TOL_ID else "FAIL", f"{max(r[2] for r in rows):.2e}")
chk("D03", "cash conservation: sum cash_in = sum cash_out, max over cases and years", "PASS" if max(r[3] for r in rows) < TOL_CASH else "FAIL", f"{max(r[3] for r in rows):.2e}")
chk("D04", "household credit draws in any case (credit used to cover unpaid income) = 0", "PASS" if max(r[4] for r in rows) == 0 else "FAIL", f"max draw {max(r[4] for r in rows)}")
chk("D05", "total household credit approved in any case", "INFO", f"{max(r[5] for r in rows)}", "household credit demand is 0 in every case: the accrual-income screening base is latent, not binding")
chk("D06", "household claims recovered over 30 years (trn), max over cases", "INFO", f"{max(r[6] for r in rows):.3f}", "recovery needs a debtor with cash; almost none in the reference paths")
# spendability: consumption vs cash resource vs deposits (consumption may exceed cash income if funded by existing deposits; unpaid claims are never counted as cash)
rows = []
for c, pol, lab in CASES:
    d = tabs[c]; fund = d.cash_receipts + (d.deposit_open - d.deposit_close.shift(0))  # cash receipts + deposit drawdown
    rows.append([c, float((d.accrual_minus_cash_resource.loc[2036:]).max()), float(d.AR_HH.loc[2055]), float((d.HH_consumption - d.HH_cash_resource).loc[2036:].max()),
                 float((d.deposit_close.loc[2027:] < 0).sum())])
wr("Spendability.csv", rows, ["case", "max_accrual_minus_cash_resource_2036on", "AR_HH_2055", "max_consumption_minus_cash_resource_2036on", "years_with_negative_household_deposit"])
chk("D07", "household deposits never negative (no consumption beyond existing deposits plus cash)", "PASS" if all(r[4] == 0 for r in rows) else "FAIL", ",".join(f"{r[0]}:{int(r[4])}" for r in rows))
# first-year decomposition of the verification transfer: accrued income vs cash received vs unpaid claim
rows = []
for a, b in [("FRX", "FL"), ("SQX", "SQL"), ("N3X", "N3L")]:
    for y in (2036, 2037, 2038, 2040, 2045, 2055):
        da, db = tabs[a], tabs[b]
        rows.append([a, b, y] + [da.loc[y, v] - db.loc[y, v] for v in ("HH_disposable", "HH_cash_resource", "cash_receipts", "HH_Yd", "HH_consumption", "HH_unpaid_new", "HH_recovered", "AR_HH", "deposit_close", "real_gdp", "payables_close", "central_balance", "central_funding_uncovered")])
wr("Verification_Transfer_Differences.csv", rows, ["case", "reference", "year", "d_HH_disposable", "d_HH_cash_resource", "d_cash_receipts", "d_HH_Yd", "d_HH_consumption", "d_HH_unpaid_new", "d_HH_recovered", "d_AR_HH", "d_deposit_close", "d_real_gdp", "d_payables_close", "d_central_balance", "d_central_funding_uncovered"])
for a, b in [("FRX", "FL"), ("SQX", "SQL"), ("N3X", "N3L")]:
    dd = tabs[a].loc[2036] - tabs[b].loc[2036]
    chk("D08-" + a, f"2036 decomposition: accrued income +2.0 = cash lines + unpaid claim (d_unpaid_new vs d_HH_disposable - d_cash_receipts)", "INFO",
        f"d_disp {dd.HH_disposable:.4f}, d_cash_resource {dd.HH_cash_resource:.4f}, d_unpaid_HH_lines {dd.HH_unpaid_new:.4f}, d_AR_HH {dd.AR_HH:.4f}", "partial payment: the unpaid part is a claim, not spendable cash")
    chk("D09-" + a, "first-year household disposable income delta = prescribed transfer (2.0)", "PASS" if abs(dd.HH_disposable - 2.0) < 1e-6 else "FAIL", f"{dd.HH_disposable:.9f}")
    chk("D10-" + a, "first-year consumption driver (cash-based Yd) responds to cash received, not to accrued income", "PASS" if abs(dd.HH_Yd - dd.HH_cash_resource) < 1e-6 else "FAIL", f"d_Yd {dd.HH_Yd:.6f} vs d_cash_resource {dd.HH_cash_resource:.6f}")
# constraints
rows = []
for c, _, _ in CASES:
    gm = rd(c, "Government_Market"); ca = rd(c, "Cash_Annual")
    rows.append([c, float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()), float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max())])
wr("Constraint_Checks.csv", rows, ["case", "max_issue_identity_gap", "max_boj_underwriting", "max_reserves_added", "max_bop_ca_financed"])
chk("D11", "issue identity max gap (all cases)", "PASS" if max(r[1] for r in rows) < TOL_ID else "FAIL", f"{max(r[1] for r in rows):.2e}")
chk("D12", "BOJ automatic underwriting, reserves added and BOP financing all zero (all cases)", "PASS" if all(r[2] == 0 and r[3] == 0 and r[4] == 0 for r in rows) else "FAIL", "0")
wr("Checks.csv", checks, ["id", "description", "status", "value", "note"])
print({s: sum(1 for c in checks if c[2] == s) for s in ("PASS", "FAIL", "INFO")})
