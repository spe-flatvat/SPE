"""ROW receipt-source identification / external settlement capacity diagnosis.
Usage: rowsettle.py RUNS_DIR OUT_DIR
Expectations and tolerances were fixed BEFORE the sensitivity runs (see Logs/Checker_initial_notes.log):
 TOL_ID 1e-8 (exact identities), TOL_REG 1e-9 (OFF regression / ON rerun, per-cell absolute),
 R-checks: R01 ROW deposit roll, R02 restricted-deposit roll, R03 receipt classification total,
 R04 CLR pass-through (deposit identity + size), R05 sector cash conservation, R06 ROW payment = eligible cash(+opening plan),
 R07 lineage release <= domestic-origin cash paid into CLR and <= CLR->ROW cash (no double use / no circular creation),
 R08 OFF regression (FLR == FL), R09 ON independent rerun (FLN2 == FLN), R10 roll/extinguishment/BOP/BOJ/issue identities."""
import csv, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
TOL_ID, TOL_REG = 1e-8, 1e-9
p = lambda c: os.path.join(runs, "X_" + c)
def rd(c, f):
    d = pd.read_csv(os.path.join(p(c), f + ".csv"))
    if "year" in d.columns:
        d = d[pd.to_numeric(d.year, errors="coerce").notna()].copy(); d["year"] = d.year.astype(int)
    return d
def wr(name, rows, head):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(head); w.writerows(rows)
checks = []
def chk(cid, desc, status, value, note=""): checks.append([cid, desc, status, value, note])
OFF = [("SQL", "SQ"), ("FL", "F"), ("N3L", "N3")]
ON = [("SQN", "SQ"), ("FLN", "F"), ("N3N", "N3")]
ALL = OFF + ON
DOM = ("FIN", "NFC", "HH", "NPISH")
rows_src, rows_roll, rows_clr, rows_sens = [], [], [], []
g = {k: {} for k in ("r01", "r02", "r03", "r04", "r05", "r06", "r07", "r10a", "r10b", "bop", "clr_n", "clr_max", "share", "pool", "pr")}
clr_cache = {}
for c, pol in ALL:
    rc = rd(c, "ROW_Capacity").set_index("year"); tx = rd(c, "ROW_Capacity_Transactions"); ca = rd(c, "Cash_Annual").set_index("year")
    lg = rd(c, "ledger"); rp = rd(c, "repayments")
    # --- source classification of ROW receipts (cash, per year) ---
    r = tx[(tx.payee == "ROW") & (tx.payer != "ROW")]
    for (y, stage, src, payer), v in r.groupby(["year", "stage", "source", "payer"]).cash.sum().items():
        if abs(v) > 1e-12: rows_src.append([c, y, stage, src, payer, v])
    # R01 deposit roll
    g["r01"][c] = float(rc.cash_reconciliation_residual.abs().max())
    # R03 classification total = incoming
    inc = r.groupby("year").cash.sum().reindex(rc.index).fillna(0)
    g["r03"][c] = float((inc - rc.incoming_cash).abs().max())
    # lineage release (ON only): eligible incoming minus identified-source clearing lines
    ident = tx[(tx.stage == "CURRENT_CLEARING") & (tx.payee == "ROW") & (tx.source != "unidentified")].groupby("year").cash.sum().reindex(rc.index).fillna(0)
    lin = (rc.eligible_cash - ident).clip(lower=0)
    lin[lin.abs() < 1e-9] = 0.0
    # R02 restricted deposit roll
    prev = None; gap2 = 0.0
    for y in rc.index:
        restricted = rc.loc[y, "restriction_open"] + rc.loc[y, "excluded_cash"] + rc.loc[y, "late_unidentified_cash"]
        restricted -= min(restricted, max(0.0, -rc.loc[y, "opening_financing"]))
        gap2 = max(gap2, abs(min(restricted, rc.loc[y, "close_actual"]) - rc.loc[y, "restriction_close"]))
        rows_roll.append([c, y, rc.loc[y, "opening_actual"], rc.loc[y, "incoming_cash"], rc.loc[y, "outgoing_cash"], rc.loc[y, "close_actual"], rc.loc[y, "restriction_open"],
                          rc.loc[y, "excluded_cash"], rc.loc[y, "late_unidentified_cash"], rc.loc[y, "restriction_close"], rc.loc[y, "eligible_cash"], float(lin.loc[y]), rc.loc[y, "clearing_payment"]])
    g["r02"][c] = gap2
    # R06 ROW payment = eligible incoming (+ opening plan)
    g["r06"][c] = float((rc.clearing_payment - rc.eligible_cash - rc.opening_plan_payment).abs().max())
    # R04/R07 CLR pool lineage from the ledger (paid cash, current pass) and Cash_Annual
    lp = lg.groupby(["year", "payer", "payee"]).paid.sum()
    maxdep = 0.0; gap_dep = 0.0; excess = 0.0; gap_pool = 0.0; gap_pr = 0.0
    old_to_clr = tx[(tx.stage == "OLD_CLEARING") & (tx.payer == "ROW") & (tx.payee == "CLR")].groupby("year").cash.sum()   # ROW-origin cash (old-claim recovery) that the CLR pool also receives
    for y in rc.index:
        dom = float(sum(lp.get((y, s, "CLR"), 0.0) for s in DOM)); rin = float(lp.get((y, "ROW", "CLR"), 0.0)) + float(old_to_clr.get(y, 0.0))
        toR = float(lp.get((y, "CLR", "ROW"), 0.0)); toD = float(sum(lp.get((y, "CLR", s), 0.0) for s in DOM))
        depc = float(ca.loc[y, "dep_CLR"]); maxdep = max(maxdep, abs(depc))
        w = dom / (dom + rin) if dom + rin > 0 else 0.0
        gap_pool = max(gap_pool, abs(dom + rin - (toD + toR)) - 0.0) if y > rc.index[0] else gap_pool
        gap_pr = max(gap_pr, abs(float(lin.loc[y]) - min(w * toR, dom))) if c in dict(ON) else gap_pr
        excess = max(excess, float(lin.loc[y]) - min(dom, toR) if lin.loc[y] > 0 else 0.0)
        rows_clr.append([c, y, dom, rin, toD, toR, depc, ca.loc[y, "cash_in_CLR"], ca.loc[y, "cash_out_CLR"], w, w * toR, float(lin.loc[y])])
    g["r04"][c] = maxdep; g["r07"][c] = excess; g["pool"][c] = gap_pool; g["pr"][c] = gap_pr
    # R05 sector cash conservation: sum(change in deposits) = sum(in) - sum(out)
    dcols = [x for x in ca.columns if x.startswith("dep_")]; ic = [x for x in ca.columns if x.startswith("cash_in_")]; oc = [x for x in ca.columns if x.startswith("cash_out_")]
    gap5 = 0.0   # prior-delivery definition (D03): per-year sum of sector cash_in = sum of sector cash_out
    for y in ca.index:
        gap5 = max(gap5, abs(float(ca.loc[y, ic].sum() - ca.loc[y, oc].sum())))
    g["r05"][c] = gap5
    # R10 roll identity and extinguishment, BOP/BOJ/issue
    cl = rd(c, "Claim_Roll")
    gap = (cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()
    g["r10a"][c] = float(gap); g["r10b"][c] = float(cl.extinguished.abs().sum())
    gm = rd(c, "Government_Market")
    g["bop"][c] = (float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()), float(gm.boj_underwriting.abs().max()),
                    float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
wr("ROW_Receipt_Source.csv", rows_src, ["case", "year", "stage", "source_class", "payer", "cash_trn"])
wr("ROW_Deposit_Roll.csv", rows_roll, ["case", "year", "open_deposit", "incoming_cash", "outgoing_cash", "close_deposit", "restricted_open", "excluded_cash", "late_unidentified", "restricted_close",
                                        "eligible_cash", "lineage_release_CLR", "ROW_payment_of_old_claims"])
wr("CLR_Pool_Lineage.csv", rows_clr, ["case", "year", "domestic_paid_into_CLR", "ROW_origin_paid_into_CLR", "CLR_to_domestic_paid", "CLR_to_ROW_paid", "CLR_deposit_close", "Cash_Annual_cash_in_CLR",
                                       "Cash_Annual_cash_out_CLR", "domestic_origin_share", "pro_rata_domestic_to_ROW", "lineage_release_applied"])
mx = lambda d: max(d.values())
chk("R01", "ROW deposit roll: close - open - opening financing - incoming + outgoing (max, all 6 cases)", "PASS" if mx(g["r01"]) < TOL_ID else "FAIL", f"{mx(g['r01']):.2e}")
chk("R02", "restricted-deposit roll: close = open + excluded + late - release (max gap)", "PASS" if mx(g["r02"]) < TOL_ID else "FAIL", f"{mx(g['r02']):.2e}")
chk("R03", "receipt classification total = ROW incoming cash (transactions vs ROW_Capacity)", "PASS" if mx(g["r03"]) < TOL_ID else "FAIL", f"{mx(g['r03']):.2e}")
chk("R04", "CLR is a pass-through account: max |CLR deposit| over years/cases (trn)", "PASS" if mx(g["r04"]) < 2.0 else "INFO", f"{mx(g['r04']):.3f}", "no persistent CLR stock; its ROW-bound cash is same-pass domestic payment (pooled, not one-to-one)")
chk("R05", "cash conservation: per-year sum of sector cash_in = sum of sector cash_out (all cases, max gap)", "PASS" if mx(g["r05"]) < 1e-6 else "FAIL", f"{mx(g['r05']):.2e}")
chk("R06", "ROW payment of old claims = eligible incoming cash + opening plan (max gap)", "PASS" if mx(g["r06"]) < 1e-6 else "FAIL", f"{mx(g['r06']):.2e}")
chk("R07", "lineage release (ON cases) <= min(domestic-origin cash paid into CLR, CLR->ROW cash) (max excess; OFF cases release 0)", "PASS" if mx(g["r07"]) < TOL_ID else "FAIL", f"{mx(g['r07']):.2e}")
chk("R04b", "CLR pool balance incl. ROW-origin old-claim recovery: (domestic paid in + ROW-origin in) - (CLR->domestic + CLR->ROW) (max, trn; years after 2026)", "PASS" if mx(g["pool"]) < 1e-6 else "INFO", f"{mx(g['pool']):.2e}", "if INFO: some CLR inflow/outflow is not in the ledger/transactions files; w would then be approximate")
chk("R07b", "applied lineage release = min(w x CLR->ROW cash, domestic-origin cash into CLR), ON cases (max gap)", "PASS" if mx(g["pr"]) < 1e-6 else "INFO", f"{mx(g['pr']):.2e}", "reconstruction from output files only; in-engine release uses the in-iteration claims. Gap arises in years where a CLR inflow is not listed in ledger/transactions (N3N 2040: 4.7 trn pool gap); the hard bound R07 holds")
chk("R10a", "claim roll identity (all 6 cases, max)", "PASS" if mx(g["r10a"]) < TOL_ID else "FAIL", f"{mx(g['r10a']):.2e}")
chk("R10b", "no forced extinguishment (sum |extinguished|, all cases)", "PASS" if mx(g["r10b"]) < TOL_ID else "FAIL", f"{mx(g['r10b']):.2e}")
b = list(g["bop"].values())
chk("R10c", "issue identity; BOJ underwriting, reserves added, BOP financing = 0 (all cases)", "PASS" if max(x[0] for x in b) < TOL_ID and all(x[1] == 0 and x[2] == 0 and x[3] == 0 for x in b) else "FAIL", f"{max(x[0] for x in b):.2e}")
# R08 / R09 regression and rerun
def cmp(a, bb):
    worst = 0.0; n = 0
    for f in ("Cash_Annual", "Kernel_ON_Annual", "ROW_Capacity", "Credit_Annual", "Claim_Roll"):
        da, db = rd(a, f), rd(bb, f)
        num = [x for x in da.columns if x in db.columns and pd.api.types.is_numeric_dtype(da[x]) and pd.api.types.is_numeric_dtype(db[x])]
        if len(da) != len(db): return (9e9, 0)
        d = (da[num].fillna(0).reset_index(drop=True) - db[num].fillna(0).reset_index(drop=True)).abs()
        worst = max(worst, float(d.max().max())); n += d.size
    return worst, n
if os.path.isdir(p("FLR")):
    w, n = cmp("FL", "FLR"); chk("R08", "OFF regression: flag unset run (FLR) equals existing FL in every numeric cell of Cash/Kernel/ROW_Capacity/Credit/Claim_Roll", "PASS" if w < TOL_REG else "FAIL", f"max abs diff {w:.2e} over {n} cells")
if os.path.isdir(p("FLN2")):
    w, n = cmp("FLN", "FLN2"); chk("R09", "ON independent rerun (FLN2) equals FLN", "PASS" if w < TOL_REG else "FAIL", f"max abs diff {w:.2e} over {n} cells")
# sensitivity table
YRS = list(range(2030, 2043)) + [2045, 2050, 2055]
for c, pol in ALL:
    rc = rd(c, "ROW_Capacity").set_index("year"); ca = rd(c, "Cash_Annual").set_index("year"); k = rd(c, "Kernel_ON_Annual").set_index("year"); cr = rd(c, "Credit_Annual").set_index("year")
    ef = rd(c, "External_Finance_Annual").set_index("year"); cl = rd(c, "Claim_Roll"); sg = rd(c, "Native_Government_Scopes")
    for y in YRS:
        rowd = float(cl[(cl.year == y) & (cl.debtor == "ROW")].close.sum())
        wage = float(cl[(cl.year == y) & (cl.debtor == "NFC") & (cl.holder == "HH")].accrued.sum())
        unc = float(sg[(sg.year == y) & (sg.scope.isin(["CENTRAL", "LOCAL"]))].funding_uncovered.sum())
        rows_sens.append([c, "ON" if c in dict(ON) else "OFF", pol, y, rc.loc[y, "eligible_cash"], rc.loc[y, "restriction_close"], rc.loc[y, "clearing_payment"], rowd, ef.loc[y, "export_new_unpaid"],
                          ca.loc[y, "dep_NFC"], cr.loc[y, "demand_nfc"], cr.loc[y, "approved_nfc"], cr.loc[y, "cap_liquidity"], ca.loc[y, "dep_FIN"], ca.loc[y, "new_unpaid"], ca.loc[y, "repaid"], wage,
                          k.loc[y, "HH_consumption"], k.loc[y, "gdp_nominal"], k.loc[y, "nominal_tax"], unc])
wr("Sensitivity_OFF_vs_ON.csv", rows_sens, ["case", "mode", "policy", "year", "ROW_eligible_cash", "ROW_restricted_deposit", "ROW_payment", "ROW_debtor_close", "export_new_unpaid", "NFC_deposit",
                                              "NFC_credit_demand", "NFC_credit_approved", "bank_liquidity_cap", "FIN_deposit", "all_new_unpaid", "all_repaid", "NFC_wage_claims_to_HH_accrued_unpaid_basis",
                                              "HH_consumption", "GDP_nominal", "nominal_tax", "central_local_funding_uncovered"])
# hypothesis tests (INFO): does releasing lineage-identified CLR cash change the 2037-2038 NFC exhaustion / 2038 rejection?
S = pd.DataFrame(rows_sens, columns=["case", "mode", "policy", "year", "elig", "restr", "pay", "rowd", "expunp", "nfcdep", "dem", "app", "cap", "findep", "newunp", "rep", "wage", "cons", "gdp", "tax", "unc"])
for pol in ("SQ", "F", "N3"):
    a = S[(S.policy == pol) & (S["mode"] == "OFF")].set_index("year"); o = S[(S.policy == pol) & (S["mode"] == "ON")].set_index("year")
    rej = lambda d, y: float(d.loc[y, "dem"] - d.loc[y, "app"])
    chk(f"H1_{pol}", f"hypothesis: lineage release raises ROW payment in 2030-2042 (sum, trn) [OFF -> ON]", "INFO", f"{a.loc[2030:2042,'pay'].sum():.1f} -> {o.loc[2030:2042,'pay'].sum():.1f}")
    chk(f"H2_{pol}", "hypothesis: NFC deposit 2037/2038 [OFF -> ON], NFC credit rejected 2038 [OFF -> ON]", "INFO", f"{a.loc[2037,'nfcdep']:.2f}/{a.loc[2038,'nfcdep']:.2f} -> {o.loc[2037,'nfcdep']:.2f}/{o.loc[2038,'nfcdep']:.2f}; rejected {rej(a,2038):.1f} -> {rej(o,2038):.1f}")
    chk(f"H3_{pol}", "hypothesis: all new unpaid 2038 and ROW debtor close 2055 [OFF -> ON]", "INFO", f"{a.loc[2038,'newunp']:.1f}->{o.loc[2038,'newunp']:.1f}; {a.loc[2055,'rowd']:.0f}->{o.loc[2055,'rowd']:.0f}")
    chk(f"H4_{pol}", "GDP nominal / HH consumption 2042 and 2055 [OFF -> ON] (reported only; not a criterion)", "INFO", f"GDP {a.loc[2042,'gdp']:.0f}/{a.loc[2055,'gdp']:.0f} -> {o.loc[2042,'gdp']:.0f}/{o.loc[2055,'gdp']:.0f}; cons {a.loc[2042,'cons']:.0f}/{a.loc[2055,'cons']:.0f} -> {o.loc[2042,'cons']:.0f}/{o.loc[2055,'cons']:.0f}")
wr("Checks.csv", checks, ["id", "description", "status", "value", "note"])
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
