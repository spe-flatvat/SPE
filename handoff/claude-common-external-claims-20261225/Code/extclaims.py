"""Export-claim acquisition / international intermediation diagnosis.  Usage: extclaims.py RUNS_DIR OUT_DIR
Expectations/tolerances fixed in Logs/Checker_initial_notes.log before the sensitivity runs: TOL_ID 1e-8, TOL_REG 1e-9."""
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
OFF = [("SQL", "SQ"), ("FL", "F"), ("N3L", "N3")]; ON = [("SQW", "SQ"), ("FLW", "F"), ("N3W", "N3")]
ALL = OFF + ON
YRS = list(range(2027, 2056)); SENS = list(range(2030, 2043)) + [2045, 2050, 2055]
roll, sens, hurdle = [], [], []
G = {k: {} for k in ("x01", "x02", "x03", "x04", "x05", "x06", "x00", "x00n", "x09")}
for c, pol in ALL:
    ea = rd(c, "External_Annual").set_index("year"); ef = rd(c, "External_Finance_Annual").set_index("year"); ca = rd(c, "Cash_Annual").set_index("year")
    cc = rd(c, "Credit_Choice"); cr = rd(c, "Credit_Annual").set_index("year"); en = rd(c, "External_Entries"); acq = rd(c, "External_Acquisitions")
    k = rd(c, "Kernel_ON_Annual").set_index("year"); rc = rd(c, "ROW_Capacity").set_index("year"); cl = rd(c, "Claim_Roll"); sg = rd(c, "Native_Government_Scopes")
    row = cc[cc.id == "ROW"].set_index("year")
    for y in YRS:
        hurdle.append([c, y, row.loc[y, "requested"], row.loc[y, "screened"], row.loc[y, "approved"], row.loc[y, "reason"], row.loc[y, "score"], row.loc[y, "profit_annual"], row.loc[y, "recovery_status"],
                       cr.loc[y, "cap_liquidity"], cr.loc[y, "cap_capital"]])
        roll.append([c, y, ef.loc[y, "opening_export_claim"], ef.loc[y, "export_new_unpaid"], ef.loc[y, "export_old_recovery"], ef.loc[y, "closing_export_claim"], ea.loc[y, "common_cap"], ea.loc[y, "due_eligible"],
                     ea.loc[y, "bank_cap_iterate"], ea.loc[y, "bank_acquired"], ea.loc[y, "bank_open"], ea.loc[y, "bank_recovered"], ea.loc[y, "bank_close"], ea.loc[y, "investor_cap"], ea.loc[y, "investor_acquired"],
                     ea.loc[y, "nfc_eligible_retained"], ea.loc[y, "nfc_cash_after"]])
    # X00: hurdle diagnosis in OFF cases
    if c in dict(OFF):
        bad = [(y) for y in YRS if not (row.loc[y, "approved"] == 0 and row.loc[y, "reason"] == "BELOW_HURDLE" and abs(row.loc[y, "score"]) < 1e-12 and row.loc[y, "recovery_status"] == "UNKNOWN_RECOVERY")]
        G["x00"][c] = len(bad); G["x00n"][c] = int((row.requested > 1e-9).sum())
    # X01 symmetry: per year acquired = FIN claim gain = NFC claim loss = NFC deposit gain (entries); FIN deposit liability equal
    g1 = 0.0
    if len(en):
        for y, d in en.groupby("year"):
            a = d.groupby(["holder", "inst"]).delta.sum()
            q = float(acq[acq.year == y].acquired.sum()) if len(acq) else 0.0
            g1 = max(g1, abs(a.get(("FIN", "A:CLAIM_ROW_BANK"), 0.0) - q), abs(a.get(("NFC", "A:DEP_JPY"), 0.0) - q), abs(a.get(("NFC", "A:CLAIM_ROW"), 0.0) + q), abs(a.get(("FIN", "L:DEP"), 0.0) - q))
    G["x01"][c] = g1
    # X02 acquired <= min(common_cap, due_eligible, bank room)
    G["x02"][c] = float((ea.bank_acquired - ea[["common_cap", "due_eligible", "bank_cap_iterate"]].min(axis=1)).clip(lower=0).max()) if True else 0.0
    # X03 bank holder roll: close = open + acquired - recovered  (per year) and open_t = close_{t-1}
    r3 = (ea.bank_open + ea.bank_acquired - ea.bank_recovered - ea.bank_close).abs().max()
    r3b = (ea.bank_open.iloc[1:].values - ea.bank_close.iloc[:-1].values); G["x03"][c] = float(max(r3, abs(r3b).max()))
    # X04 cash conservation, X05 claim roll, X06 constraints
    G["x04"][c] = float(max(abs(ca.loc[y, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[y, [x for x in ca.columns if x.startswith("cash_out_")]].sum()) for y in ca.index))
    G["x05"][c] = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().sum())
    gm = rd(c, "Government_Market")
    G["x06"][c] = max(float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()), float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    # X09 no double transfer: cumulative acquired per origin year never exceeds that year's eligible due (current-year invoices)
    G["x09"][c] = float((ea.bank_acquired - ea.due_eligible).clip(lower=0).max())
    for y in SENS:
        unc = float(sg[(sg.year == y) & (sg.scope.isin(["CENTRAL", "LOCAL"]))].funding_uncovered.sum())
        rowd = float(cl[(cl.year == y) & (cl.debtor == "ROW")].close.sum())
        sens.append([c, "ON" if c in dict(ON) else "OFF", pol, y, ea.loc[y, "bank_acquired"], ea.loc[y, "bank_close"], ef.loc[y, "export_new_unpaid"], rc.loc[y, "clearing_payment"], rowd, ca.loc[y, "dep_NFC"], cr.loc[y, "demand_nfc"],
                     cr.loc[y, "approved_nfc"], cr.loc[y, "cap_liquidity"], ca.loc[y, "dep_FIN"], ca.loc[y, "new_unpaid"], ca.loc[y, "repaid"], k.loc[y, "HH_consumption"], k.loc[y, "gdp_nominal"], k.loc[y, "nominal_tax"], unc])
wr("Hurdle_Record.csv", hurdle, ["case", "year", "ROW_claim_requested", "screened", "approved", "reason", "score", "profit_annual", "recovery_status", "bank_cap_liquidity", "bank_cap_capital"])
wr("Export_Claim_Roll.csv", roll, ["case", "year", "claim_open", "export_new_unpaid", "export_old_recovery", "claim_close", "common_envelope", "due_eligible", "bank_room", "bank_acquired", "bank_open", "bank_recovered", "bank_close",
                                   "investor_room_unused_E2", "investor_acquired", "NFC_retained_unassigned", "NFC_cash_after"])
wr("Sensitivity_OFF_vs_Waiver.csv", sens, ["case", "mode", "policy", "year", "bank_acquired", "bank_close", "export_new_unpaid", "ROW_payment", "ROW_debtor_close", "NFC_deposit", "NFC_credit_demand", "NFC_credit_approved",
                                           "bank_liquidity_cap", "FIN_deposit", "all_new_unpaid", "all_repaid", "HH_consumption", "GDP_nominal", "nominal_tax", "central_local_funding_uncovered"])
mx = lambda d: max(d.values())
chk("X00", "OFF cases: ROW export claim requested>0 every year but approved=0, reason BELOW_HURDLE, score 0, recovery UNKNOWN (violations; years checked)", "PASS" if sum(G["x00"].values()) == 0 else "FAIL", f"violations {sum(G['x00'].values())} / years {sum(G['x00n'].values())}", "demand side: no coupon basis and no recovery scenario -> expected profit 0 under the existing rule")
chk("X01", "assignment symmetry: FIN claim gain = NFC claim loss = NFC deposit gain = FIN deposit liability = acquired (max gap, all cases)", "PASS" if mx(G["x01"]) < TOL_ID else "FAIL", f"{mx(G['x01']):.2e}")
chk("X02", "acquired <= min(common envelope, eligible due, bank room) (max excess)", "PASS" if mx(G["x02"]) < TOL_ID else "FAIL", f"{mx(G['x02']):.2e}")
chk("X03", "bank holder roll close = open + acquired - recovered, and open = prior close (max gap)", "PASS" if mx(G["x03"]) < TOL_ID else "FAIL", f"{mx(G['x03']):.2e}")
chk("X04", "cash conservation sum cash_in = sum cash_out (max gap)", "PASS" if mx(G["x04"]) < 1e-6 else "FAIL", f"{mx(G['x04']):.2e}")
chk("X05", "claim roll identity + no forced extinguishment (max)", "PASS" if mx(G["x05"]) < TOL_ID else "FAIL", f"{mx(G['x05']):.2e}")
chk("X06", "issue identity; BOJ underwriting, reserves added, BOP financing = 0 (max)", "PASS" if mx(G["x06"]) < TOL_ID else "FAIL", f"{mx(G['x06']):.2e}")
chk("X09", "no double assignment: acquired in a year <= that year's eligible due (max excess)", "PASS" if mx(G["x09"]) < TOL_ID else "FAIL", f"{mx(G['x09']):.2e}")
def cmp(a, b):
    worst = 0.0; n = 0
    for f in ("Cash_Annual", "Kernel_ON_Annual", "ROW_Capacity", "Credit_Annual", "Claim_Roll", "External_Annual"):
        da, db = rd(a, f), rd(b, f)
        if len(da) != len(db): return 9e9, 0
        num = [x for x in da.columns if x in db.columns and pd.api.types.is_numeric_dtype(da[x]) and pd.api.types.is_numeric_dtype(db[x])]
        d = (da[num].fillna(0).reset_index(drop=True) - db[num].fillna(0).reset_index(drop=True)).abs(); worst = max(worst, float(d.max().max())); n += d.size
    return worst, n
if os.path.isdir(p("FLR2")):
    w, n = cmp("FL", "FLR2"); chk("X07", "OFF regression after the NativeChoice change: FLR2 == FL", "PASS" if w < TOL_REG else "FAIL", f"max abs diff {w:.2e} over {n} cells")
if os.path.isdir(p("FLW2")):
    w, n = cmp("FLW", "FLW2"); chk("X08", "ON independent rerun FLW2 == FLW", "PASS" if w < TOL_REG else "FAIL", f"max abs diff {w:.2e} over {n} cells")
S = pd.DataFrame(sens, columns=["case", "mode", "policy", "year", "acq", "bclose", "expunp", "pay", "rowd", "nfcdep", "dem", "app", "cap", "findep", "newunp", "rep", "cons", "gdp", "tax", "unc"])
for pol in ("SQ", "F", "N3"):
    a = S[(S.policy == pol) & (S["mode"] == "OFF")].set_index("year"); o = S[(S.policy == pol) & (S["mode"] == "ON")].set_index("year")
    first = lambda d: next((y for y in d.index if y >= 2030 and d.loc[y, "nfcdep"] < 1), None)
    chk(f"H1_{pol}", "waiver upper bound: bank acquisition 2030-2042 sum / 2055 bank holding (trn)", "INFO", f"{o.loc[2030:2042,'acq'].sum():.1f} / {o.loc[2055,'bclose']:.1f} (OFF 0)")
    chk(f"H2_{pol}", "first year NFC deposit < 1 (>=2030) [OFF -> waiver]", "INFO", f"{first(a)} -> {first(o)}")
    chk(f"H3_{pol}", "new unpaid 2038 / ROW debtor close 2055 [OFF -> waiver]", "INFO", f"{a.loc[2038,'newunp']:.1f}->{o.loc[2038,'newunp']:.1f}; {a.loc[2055,'rowd']:.0f}->{o.loc[2055,'rowd']:.0f}")
    chk(f"H4_{pol}", "GDP nominal 2042/2055 [OFF -> waiver] (reported only, not a criterion)", "INFO", f"{a.loc[2042,'gdp']:.0f}/{a.loc[2055,'gdp']:.0f} -> {o.loc[2042,'gdp']:.0f}/{o.loc[2055,'gdp']:.0f}")
wr("Checks.csv", checks, ["id", "description", "status", "value", "note"])
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
