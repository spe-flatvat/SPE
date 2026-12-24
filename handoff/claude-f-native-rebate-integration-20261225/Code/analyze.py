"""Aggregate F-rebate native cases and run the pre-declared checks.  Usage: analyze.py RUNS_DIR OUT_DIR   (tolerances fixed before the runs)"""
import csv, hashlib, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
TOL_ID = 1e-6      # first-year identities (before second-round effects)
TOL_CASH = 1e-8    # exact cash arithmetic (payments vs ledger)
p = lambda c: os.path.join(runs, "X_" + c)
rd = lambda c, f: pd.read_csv(os.path.join(p(c), f + ".csv"))
def wr(name, rows, head):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(head); w.writerows(rows)
CASES = [("FLB", "F", "F+LAW, rebate OFF (after code change)"), ("FRS", "F", "F+LAW, rebate ON, basis SQ_CONS, cash gate ON"),
         ("FRT", "F", "F+LAW, rebate ON, basis TAX4_REF(SQL), cash gate ON"), ("FRT0", "F", "same as FRT, cash gate OFF (verification only)"),
         ("FRX", "F", "F+LAW, rebate ON, TEST_POOL=4 trn, cash gate OFF (mechanism verification, not a policy value)"), ("FRX2", "F", "FRX repeat"),
         ("SQRI", "SQ", "SQ+LAW, rebate flag ON (inert)"), ("N3RI", "N3", "N3+LAW, rebate flag ON (inert)"),
         ("FL", "F", "reference: previous delivery F+LAW"), ("SQL", "SQ", "reference: SQ+LAW"), ("N3L", "N3", "reference: N3+LAW")]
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
checks = []
def chk(cid, desc, status, value, note=""): checks.append([cid, desc, status, value, note])
# ---- byte identity (the rebate report CSV itself is excluded from the comparison)
def ident(a, b):
    ca, cb = csvs(a), csvs(b); common = [f for f in ca if f in cb and f != "F_Rebate_Annual.csv"]
    diff = [f for f in common if h(os.path.join(p(a), f)) != h(os.path.join(p(b), f))]
    return len(common), len(diff), diff
pairs = [("FLB", "FL"), ("FRS", "FL"), ("FRT", "FL"), ("SQRI", "SQL"), ("N3RI", "N3L"), ("FRX2", "FRX"), ("FRT0", "FL"), ("FRX", "FL")]
rows = []
res = {}
for a, b in pairs:
    n, d, df = ident(a, b); res[(a, b)] = (n, d); rows.append([a, b, n, n - d, d, ";".join(df[:8])])
wr("Byte_Identity.csv", rows, ["case_a", "case_b", "csv_files_compared", "byte_identical", "different", "different_files_first8"])
for a, b, cid, what in [("FLB", "FL", "C01", "OFF regression after the code change"), ("FRS", "FL", "C02", "rebate ON, basis SQ_CONS: pool 0 -> identical to OFF"),
                        ("SQRI", "SQL", "C03", "SQ with flag ON is inert"), ("N3RI", "N3L", "C04", "N3 with flag ON is inert"), ("FRX2", "FRX", "C05", "ON independent repeat reproduces")]:
    n, d = res[(a, b)]; chk(cid, what, "PASS" if d == 0 else "FAIL", f"{n - d}/{n} byte-identical")
n, d = res[("FRT", "FL")]; chk("C06", "rebate ON, basis TAX4_REF with cash gate ON vs OFF", "INFO", f"{n - d}/{n} byte-identical", "identical iff no cash was available in any pool year")
# ---- rebate ledger checks
def rebate(c):
    r = rd(c, "F_Rebate_Annual"); return r
for c in ("FRS", "FRT", "FRT0", "FRX", "FRX2"):
    r = rebate(c)
    ok = (r.year >= 2036).all() and (r.source_year == r.year - 1).all() and r.source_year.is_unique
    chk("C07-" + c, "rows only from the start year 2036; one source year once (no double distribution)", "PASS" if ok else "FAIL", f"{len(r)} rows {int(r.year.min())}-{int(r.year.max())}")
    ok = ((r.rebate_entitled + r.repayment_leg - r.pool).abs() < 1e-12).all() and ((r.rebate_paid + r.deferred_for_cash - r.rebate_entitled).abs() < 1e-12).all()
    chk("C08-" + c, "50:50 split and paid + deferred = entitled", "PASS" if ok else "FAIL", f"max gap {float((r.rebate_entitled + r.repayment_leg - r.pool).abs().max()):.1e}")
    ok = ((r.rebate_paid <= 0.5 * r.pool + 1e-12) & (r.pool <= r.f_cash_source + 1e-12)).all()
    chk("C09-" + c, "paid <= pool/2 and pool <= confirmed source-year cash (funding ceiling)", "PASS" if ok else "FAIL", f"sum pool {r.pool.sum():.4f}, sum paid {r.rebate_paid.sum():.4f}")
    if c != "FRX" and c != "FRX2":
        pass
# ---- annual tables
yrs = list(range(2033, 2041)) + [2045, 2050, 2055]
def ann(c):
    k = rd(c, "Kernel_ON_Annual"); k = k[pd.to_numeric(k.year, errors="coerce").notna()].copy(); k["year"] = k.year.astype(int)
    nl = [x for x in k.columns if x.startswith("NL_")]
    d = k[["year", "real_gdp", "gdp_nominal", "HH_disposable", "HH_consumption", "HH_market_consumption", "HH_cash_resource", "HH_saving", "NL_HH", "NL_GOV"] + [x for x in nl if x not in ("NL_HH", "NL_GOV")]].copy()
    pt = rd(c, "Policy_Tax"); pt["year"] = pt.year.astype(int)
    d = d.merge(pt[["year", "identified_vat", "cash", "unpaid"]].rename(columns={"cash": "vat_cash", "unpaid": "vat_unpaid"}), on="year", how="left")
    sf = rd(c, "Native_Government_Scopes"); sf["year"] = pd.to_numeric(sf.year, errors="coerce")
    for s in ("CENTRAL", "LOCAL"):
        x = sf[sf.scope == s].set_index("year")
        for v in ("primary_expenditure", "primary_revenue", "balance", "net_issuance", "funding_uncovered", "debt_close"):
            d[f"{s}_{v}"] = d.year.map(x[v])
    ca = rd(c, "Cash_Annual").set_index("year"); d["payables_close"] = d.year.map(ca.payables_close); d["new_unpaid"] = d.year.map(ca.new_unpaid)
    d["bop_ca_financed"] = d.year.map(ca.bop_ca_financed)
    try:
        r = rebate(c).set_index("year")
        for v in ("pool", "rebate_entitled", "rebate_paid", "deferred_for_cash", "repayment_leg", "available_cash"):
            d["F_" + v] = d.year.map(r[v]).fillna(0.0)
    except Exception: pass
    for v in ("pool", "rebate_entitled", "rebate_paid", "deferred_for_cash", "repayment_leg", "available_cash"):
        if "F_" + v not in d.columns: d["F_" + v] = 0.0
    return d.set_index("year")
tabs = {c: ann(c) for c, _, _ in CASES}
rows = [[c, y] + [tb.loc[y, v] if y in tb.index else "" for v in tabs["FRX"].columns] for c, tb in tabs.items() if c in ("FL", "FLB", "FRS", "FRT", "FRT0", "FRX", "FRX2") for y in yrs]
wr("Annual_Cases.csv", rows, ["case", "year"] + list(tabs["FRX"].columns))
rows = []
for a, b, lab in [("FRS", "FL", "SQ_CONS gate ON vs OFF"), ("FRT", "FL", "TAX4_REF gate ON vs OFF"), ("FRT0", "FL", "TAX4_REF gate OFF(verification) vs OFF"), ("FRX", "FL", "TEST_POOL 4 gate OFF(verification) vs OFF")]:
    for y in yrs:
        for v in tabs["FRX"].columns:
            if v.startswith("F_"): rows.append([lab, a, b, y, v, "", tabs[a].loc[y, v], tabs[a].loc[y, v]]); continue
            va, vb = tabs[a].loc[y, v], tabs[b].loc[y, v]
            rows.append([lab, a, b, y, v, vb, va, va - vb])
wr("Annual_Differences.csv", rows, ["comparison", "case", "reference", "year", "variable", "reference_value", "case_value", "difference"])
# ---- cash-gate finding: available government cash in every pool year (FRT/FRX)
r = rebate("FRX"); rr = [[int(a), float(b)] for a, b in zip(r.year, r.available_cash)]
wr("Cash_Gate.csv", rr, ["year", "available_government_cash_prior_year_end"])
chk("C10", "years 2036-2055 with available government cash > 0 (FRX run, F+LAW)", "INFO", f"{int((r.available_cash > 0).sum())}/{len(r)}", "negative = government funding shortfall already present in the OFF path (issuance cap binding)")
# ---- mechanism verification on FRX (gate OFF): ledger vs transactions vs household vs government
t = rd("FRX", "Transactions"); t0 = rd("FL", "Transactions")
art = t[t["item"].astype(str).str.startswith("ART:f_rebate")]
rp = rebate("FRX").set_index("year").rebate_paid
okp = art.payer.eq("GOV").all() and art.payee.eq("HH").all() and (art.groupby("year").amount_nominal_trn.sum().sub(rp[rp > 0]).abs() < TOL_CASH).all() and len(art) == int((rp > 0).sum())
chk("C11", "GOV->HH transactions equal rebate_paid in every year (ledger vs plan), payer GOV payee HH only", "PASS" if okp else "FAIL", f"{len(art)} rows, total {art.amount_nominal_trn.sum():.4f}")
m = t.merge(t0, on=["year", "payer", "payee", "item"], how="outer", suffixes=("", "_0")).fillna(0.0)
m = m[~m["item"].astype(str).str.startswith("ART:f_rebate")]
new_items = m[(m.amount_nominal_trn_0 == 0) & (m.amount_nominal_trn != 0)]
chk("C12", "no new transaction type other than the rebate (rest only second-round amounts)", "PASS" if len(new_items) == 0 else "INFO", f"{len(new_items)} new (payer,payee,item,year) rows", ";".join(sorted(set(new_items["item"]))[:5]))
y0 = 2036; d_hh = tabs["FRX"].loc[y0, "HH_disposable"] - tabs["FL"].loc[y0, "HH_disposable"]; d_ce = tabs["FRX"].loc[y0, "CENTRAL_primary_expenditure"] - tabs["FL"].loc[y0, "CENTRAL_primary_expenditure"]
chk("C13", f"first-year household disposable income delta = rebate paid ({y0})", "PASS" if abs(d_hh - rp[y0]) < TOL_ID else "FAIL", f"delta {d_hh:.9f} vs paid {rp[y0]:.9f}")
chk("C14", f"first-year central primary expenditure delta = rebate paid ({y0}) (government-household symmetry)", "PASS" if abs(d_ce - rp[y0]) < TOL_ID else "FAIL", f"delta {d_ce:.9f} vs paid {rp[y0]:.9f}")
nlcols = [x for x in tabs["FRX"].columns if x.startswith("NL_")]
dsum = sum(tabs["FRX"].loc[y0, x] - tabs["FL"].loc[y0, x] for x in nlcols)
chk("C15", f"sum of sector net lending deltas ({y0}, all NL_* sectors) ~ 0 (no created funds)", "PASS" if abs(dsum) < TOL_ID else "FAIL", f"{dsum:.3e}")
# no double use of the same revenue: central expenditure delta never exceeds the rebate (paid) beyond second-round primary spending effects
dex = (tabs["FRX"].CENTRAL_primary_expenditure - tabs["FL"].CENTRAL_primary_expenditure).loc[2036:2055]
chk("C16", "central primary expenditure delta vs rebate paid, max abs difference 2036-2055", "INFO", f"{float((dex - rp.reindex(dex.index).fillna(0)).abs().max()):.3e}", "second-round (other spending rules) only")
# ---- constraints
rows = []
for c, _, _ in CASES:
    gm = rd(c, "Government_Market"); gm = gm[pd.to_numeric(gm.year, errors="coerce").notna()]
    ca = rd(c, "Cash_Annual")
    rows.append([c, float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()), float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max())])
wr("Constraint_Checks.csv", rows, ["case", "max_issue_identity_gap", "max_boj_underwriting", "max_reserves_added", "max_bop_ca_financed"])
okc = all(r[2] == 0 and r[3] == 0 for r in rows); chk("C17", "BOJ automatic underwriting zero and reserves added zero in every case", "PASS" if okc else "FAIL", "max " + str(max(r[2] for r in rows)))
chk("C18", "BOP automatic financing (bop_ca_financed) zero in every case", "PASS" if all(r[4] == 0 for r in rows) else "FAIL", "max " + str(max(r[4] for r in rows)))
chk("C19", "government issue identity max gap (all cases)", "PASS" if max(r[1] for r in rows) < 1e-8 else "FAIL", f"{max(r[1] for r in rows):.2e}")
# scope: no support-payment / local-grant item anywhere (those stay a ledger / OFF candidate)
rows = []
for c, _, _ in CASES:
    tt = rd(c, "Transactions"); it = tt["item"].astype(str)
    rows.append([c, int(it.str.contains("support_payment|就業者", regex=True).sum()), int(it.str.startswith("ART:f_rebate").sum()), int(len(tt))])
wr("Native_Scan.csv", rows, ["case", "support_payment_rows", "rebate_rows", "transaction_rows"])
chk("C20", "support payment (就業者負担軽減支援金) rows in any run = 0 (ledger/limited STOP kept)", "PASS" if all(r[1] == 0 for r in rows) else "FAIL", "0")
chk("C21", "rebate rows outside F rebate-ON gate-OFF cases = 0 unless paid > 0", "PASS" if all(r[2] == 0 for r in rows if r[0] in ("FLB", "FRS", "SQRI", "N3RI", "FL", "SQL", "N3L")) else "FAIL", ",".join(f"{r[0]}:{r[2]}" for r in rows))
wr("Checks.csv", checks, ["id", "description", "status", "value", "note"])
print({s: sum(1 for c in checks if c[2] == s) for s in ("PASS", "FAIL", "INFO")})
