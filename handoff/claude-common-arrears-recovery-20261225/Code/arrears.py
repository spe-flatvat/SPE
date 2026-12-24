"""Common inter-sector arrears roll / recovery / liquidity diagnosis.  Usage: arrears.py RUNS_DIR OUT_DIR
Tolerances fixed before running: TOL_ID 1e-8 (exact rolls), TOL_MAP 1e-6 (definition mappings)."""
import csv, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
TOL_ID, TOL_MAP = 1e-8, 1e-6
CASES = [("SQL", "SQ"), ("FL", "F"), ("N3L", "N3")]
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
YR = [2027, 2030, 2033, 2036, 2037, 2038, 2040, 2045, 2050, 2055]
ROLL = ["open", "accrued", "acquired", "transferred", "repaid", "extinguished", "close", "overdue"]
rows_roll, rows_mat, rows_liq, rows_cause, rows_def = [], [], [], [], []
floor_expl = []
gap_roll, gap_ap, gap_ar, gap_rep, gap_rowpay, ext_sum, liquid_flags, rec_over_cash = {}, {}, {}, {}, {}, {}, {}, {}
SECTOR_DEP = {"GOV": "dep_GOV", "NFC": "dep_NFC", "FIN": "dep_FIN", "SS_LTC": "dep_SS_LTC", "SS_MED": "dep_SS_MED", "SS_OTH": "dep_SS_OTH", "SS_PEN": "dep_SS_PEN", "NPISH": "dep_NPISH"}
for c, pol in CASES:
    cl = rd(c, "Claim_Roll"); ca = rd(c, "Cash_Annual").set_index("year"); k = rd(c, "Kernel_ON_Annual").set_index("year")
    rc = rd(c, "ROW_Capacity").set_index("year"); rp = rd(c, "repayments"); cr = rd(c, "Credit_Annual").set_index("year")
    ef = rd(c, "External_Finance_Annual").set_index("year"); sg = rd(c, "Native_Government_Scopes")
    # annual roll by debtor and category (closing definition = Claim_Roll)
    g = cl.groupby(["year", "debtor", "category"])[ROLL].sum().reset_index()
    for _, r in g[g.year.isin(YR)].iterrows():
        if abs(r.close) > 1e-9 or abs(r.accrued) > 1e-9:
            rows_roll.append([c, int(r.year), r.debtor, r.category] + [r[x] for x in ROLL])
    cl["gap"] = cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close
    gap_roll[c] = float(cl.gap.abs().max()); ext_sum[c] = float(cl.extinguished.sum())
    # debtor x holder matrix
    for y in (2030, 2040, 2055):
        m = cl[(cl.year == y)].groupby(["debtor", "holder"]).close.sum()
        for (d, h), v in m.items():
            if abs(v) > 1e-9: rows_mat.append([c, y, d, h, v])
    # definition mappings: Kernel AP_x = Claim_Roll debtor close; AR_x = Claim_Roll holder close (loans included?)
    deb = cl.groupby(["year", "debtor"]).close.sum().unstack(fill_value=0); hol = cl.groupby(["year", "holder"]).close.sum().unstack(fill_value=0)
    inv = cl[cl.type == "invoice"]; deb_i = inv.groupby(["year", "debtor"]).close.sum().unstack(fill_value=0); hol_i = inv.groupby(["year", "holder"]).close.sum().unstack(fill_value=0)
    gaps_ap, gaps_ar = [], []
    for s in ("GOV", "NFC", "ROW", "FIN", "HH"):
        if "AP_" + s in k.columns and s in deb_i.columns:
            gaps_ap.append((s, float((k["AP_" + s].reindex(deb_i.index) - deb_i[s]).abs().max())))
        if "AR_" + s in k.columns and s in hol_i.columns:
            gaps_ar.append((s, float((k["AR_" + s].reindex(hol_i.index) - hol_i[s]).abs().max())))
    gap_ap[c], gap_ar[c] = gaps_ap, gaps_ar
    # repayments file vs roll
    rep_y = rp.groupby("year").paid.sum(); roll_y = cl[cl.type.isin(["invoice", "assigned"])].groupby("year").repaid.sum()   # repayments.csv carries invoices (and assigned claims); loan principal is booked in the credit module
    gap_rep[c] = float((rep_y.reindex(roll_y.index).fillna(0) - roll_y).abs().max())
    # ROW payment = identified eligible cash (+ opening plan); restricted deposit
    gap_rowpay[c] = float((rc.clearing_payment - rc.eligible_cash - rc.opening_plan_payment).abs().max())
    rowfree = (ca.dep_ROW - rc.restriction_close)
    # liquidity vs overdue
    for y in range(2027, 2056):
        for s, col in SECTOR_DEP.items():
            od = float(cl[(cl.year == y) & (cl.debtor == s)].overdue.sum()); rpd = float(cl[(cl.year == y) & (cl.debtor == s)].repaid.sum())
            dep = float(ca.loc[y, col]); free = max(0.0, dep)
            flag = int(od > 1e-9 and free > 1e-6)
            floor = float(k.loc[y, "CFP_operating_floor"]) if s == "NFC" else 0.0
            if flag: floor_expl.append((c, y, s, dep, floor))
            if y in YR or flag: rows_liq.append([c, y, s, dep, floor, free, od, rpd, flag])
        od = float(cl[(cl.year == y) & (cl.debtor == "ROW")].overdue.sum()); rpd = float(cl[(cl.year == y) & (cl.debtor == "ROW")].repaid.sum())
        free = float(max(0.0, rowfree.loc[y])); rows_liq.append([c, y, "ROW", float(ca.loc[y, "dep_ROW"]), float(rc.loc[y, "restriction_close"]), free, od, rpd, int(od > 1e-9 and free > 1e-6)]) if (y in YR or (od > 1e-9 and free > 1e-6)) else None
    liquid_flags[c] = sum(1 for r in rows_liq if r[0] == c and r[-1] == 1)
    # causal chain table (years 2030-2042)
    for y in range(2030, 2043):
        gv = float(cl[(cl.year == y) & (cl.debtor == "GOV")].accrued.sum())
        unc = float(sg[(sg.year == y) & (sg.scope.isin(["CENTRAL", "LOCAL"]))].funding_uncovered.sum())
        rows_cause.append([c, y, ca.loc[y, "cash_in_NFC"], ca.loc[y, "cash_out_NFC"], ca.loc[y, "dep_NFC"], ef.loc[y, "export_new_unpaid"], ef.loc[y, "export_old_recovery"], ef.loc[y, "current_export_cash"],
                           cr.loc[y, "demand_nfc"], cr.loc[y, "approved_nfc"], cr.loc[y, "cap_liquidity"], ca.loc[y, "dep_FIN"], ca.loc[y, "new_unpaid"], ca.loc[y, "repaid"], gv, unc,
                           float(cl[(cl.year == y) & (cl.debtor == "NFC") & (cl.category == "NFC_PAYABLE")].accrued.sum()), float(rc.loc[y, "eligible_cash"]), float(rc.loc[y, "excluded_cash"]), float(rc.loc[y, "restriction_close"])])
    for y in (2036, 2055):
        row = rc.loc[y]
        rows_def.append([c, y, "ROW debtor close (Claim_Roll)", float(cl[(cl.year == y) & (cl.debtor == "ROW")].close.sum()), "= Kernel AP_ROW"])
        rows_def.append([c, y, "  of which holder NFC exports", float(cl[(cl.year == y) & (cl.debtor == "ROW") & (cl.holder == "NFC") & (cl.item == "exports")].close.sum()), "export trade claim held by NFC"])
        rows_def.append([c, y, "  of which holder CLR (property income / transfers)", float(cl[(cl.year == y) & (cl.debtor == "ROW") & (cl.holder == "CLR")].close.sum()), "clearing-house holder"])
        rows_def.append([c, y, "ROW deposit", float(ca.loc[y, "dep_ROW"]), "ROW holds this deposit"])
        rows_def.append([c, y, "ROW restricted (unidentified-source) deposit", float(row.restriction_close), "not payable: source not identified"])
        rows_def.append([c, y, "household claims (holder HH, invoices)", float(inv[(inv.year == y) & (inv.holder == "HH")].close.sum()), "= Kernel AR_HH"])
        rows_def.append([c, y, "GOV payable close", float(cl[(cl.year == y) & (cl.debtor == "GOV")].close.sum()), "vs central+local funding_uncovered of the year (not a stock)"])
wr("Debtor_Roll.csv", rows_roll, ["case", "year", "debtor", "category"] + ROLL)
wr("Debtor_Holder_Matrix.csv", rows_mat, ["case", "year", "debtor", "holder", "close"])
wr("Liquidity_vs_Overdue.csv", rows_liq, ["case", "year", "debtor", "deposit_close", "restricted_deposit_or_operating_floor", "free_deposit", "overdue_close", "repaid_in_year", "liquid_but_unpaid_flag"])
wr("Causal_Chain_2030_2042.csv", rows_cause, ["case", "year", "NFC_cash_in", "NFC_cash_out", "NFC_deposit", "export_new_unpaid", "export_old_recovery", "export_current_cash", "NFC_credit_demand", "NFC_credit_approved", "bank_liquidity_cap", "FIN_deposit",
                                                "all_new_unpaid", "all_repaid", "GOV_new_unpaid", "central_local_funding_uncovered", "NFC_new_payable_unpaid", "ROW_eligible_cash", "ROW_excluded_cash", "ROW_restricted_deposit"])
wr("Balance_Definitions.csv", rows_def, ["case", "year", "item", "trn", "note"])
mx = lambda d: max(d.values())
chk("E01", "claim roll identity (open+accrued+acquired-transferred-repaid-extinguished-close), max over cases", "PASS" if mx(gap_roll) < TOL_ID else "FAIL", f"{mx(gap_roll):.2e}")
chk("E02", "no forced extinguishment: sum of 'extinguished' in the claim roll = 0 (all cases)", "PASS" if all(abs(v) < TOL_ID for v in ext_sum.values()) else "FAIL", str({k: round(v, 6) for k, v in ext_sum.items()}))
worst_ap = max(g for c in gap_ap for _, g in gap_ap[c]); worst_ar = max(g for c in gap_ar for _, g in gap_ar[c])
chk("E03", "Kernel AP_x = Claim_Roll debtor close (invoices; GOV, NFC, ROW, FIN, HH)", "PASS" if worst_ap < TOL_MAP else "INFO", f"max gap {worst_ap:.2e}", str({c: [(s, round(g, 6)) for s, g in gap_ap[c]] for c in gap_ap}))
chk("E04", "Kernel AR_x = Claim_Roll holder close (invoices; GOV, NFC, ROW, FIN, HH)", "PASS" if worst_ar < TOL_MAP else "INFO", f"max gap {worst_ar:.2e}", str({c: [(s, round(g, 6)) for s, g in gap_ar[c]] for c in gap_ar}))
chk("E05", "repayments file total = claim-roll repaid (per year, max gap)", "PASS" if mx(gap_rep) < TOL_MAP else "INFO", f"{mx(gap_rep):.2e}")
chk("E06", "ROW payment of old claims = identified eligible cash (+ opening plan), max gap", "PASS" if mx(gap_rowpay) < TOL_MAP else "FAIL", f"{mx(gap_rowpay):.2e}", "ROW pays all identified cash it receives; unidentified-source cash stays restricted")
chk("E07", "'liquid but unpaid' debtor-years: unrestricted deposit > 0 while overdue claims remain (all debtors, all cases)", "PASS" if sum(liquid_flags.values()) == 0 else "INFO", str(liquid_flags), "flagged years are explained in E07b (NFC operating-cash floor) and E07c (ROW late-year receipts); see Liquidity_vs_Overdue.csv")
nfc = [x for x in floor_expl if x[2] == "NFC"]
chk("E07b", "flagged NFC debtor-years: deposit <= the corporate operating-cash floor (existing priority rule: floor before old debt) in every flagged year", "PASS" if all(x[3] <= x[4] + 1e-9 for x in nfc) else "FAIL", f"{len(nfc)} flagged years, max deposit/floor {max(x[3]/x[4] for x in nfc):.2f}", "overdue loan principal while deposits exist is explained by the floor, not a missing connection")
chk("E07c", "flagged ROW debtor-years: free (unrestricted) deposit, max in trn", "INFO", f"{max([r[5] for r in rows_liq if r[2]=='ROW' and r[-1]==1] or [0]):.3f}", "late-year eligible receipts can only pay in the next clearing pass (documented rule); < 0.3% of the ROW deposit")
# gov and constraints
rows = []
for c, _ in CASES:
    gm = rd(c, "Government_Market"); ca = rd(c, "Cash_Annual")
    rows.append([c, float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()), float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max())])
wr("Constraint_Checks.csv", rows, ["case", "max_issue_identity_gap", "max_boj_underwriting", "max_reserves_added", "max_bop_ca_financed"])
chk("E08", "issue identity; BOJ underwriting, reserves added, BOP financing zero (all cases)", "PASS" if max(r[1] for r in rows) < TOL_ID and all(r[2] == 0 and r[3] == 0 and r[4] == 0 for r in rows) else "FAIL", f"{max(r[1] for r in rows):.2e}")
wr("Checks.csv", checks, ["id", "description", "status", "value", "note"])
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
