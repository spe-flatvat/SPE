"""Trade formation / external trade-credit / ROW payment capacity diagnosis (existing runs only). Usage: tradeform.py RUNS_DIR OUT_DIR
Expectations fixed in Logs/Checker_initial_notes.log before the analysis. Tolerances: TOL_ID 1e-8; ratio constancy 1e-9."""
import csv, os, sys
import pandas as pd
runs, out = sys.argv[1], sys.argv[2]
TOL_ID = 1e-8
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
CASES = [("SQL", "SQ", "OFF"), ("FL", "F", "OFF"), ("N3L", "N3", "OFF"), ("SQN", "SQ", "CLR"), ("FLN", "F", "CLR"), ("N3N", "N3", "CLR"), ("SQW", "SQ", "WAIVER"), ("FLW", "F", "WAIVER"), ("N3W", "N3", "WAIVER")]
rows, ageing = [], []
G = {k: {} for k in ("ratio", "imp", "terms", "cash", "ident", "stock", "dep", "roll", "ctl")}
ratios = {}
for c, pol, mode in CASES:
    l = rd(c, "ledger"); ef = rd(c, "External_Finance_Annual").set_index("year"); ca = rd(c, "Cash_Annual").set_index("year"); k = rd(c, "Kernel_ON_Annual").set_index("year")
    ti = rd(c, "Trade_Invoices"); cl = rd(c, "Claim_Roll"); rc = rd(c, "ROW_Capacity").set_index("year")
    ex = l[(l.payer == "ROW") & (l.payee == "NFC") & (l.item == "exports")].set_index("year")
    ie = l[(l.payer == "NFC") & (l.payee == "ROW") & (l.item == "import_content_of_exports")].set_index("year")
    toR = l[(l.payee == "ROW") & (l.payer != "ROW")].groupby("year")[["accrued", "paid"]].sum()
    fromR = l[(l.payer == "ROW")].groupby("year")[["accrued", "paid"]].sum()
    r = (ex.accrued / k.gdp_nominal.reindex(ex.index)); ratios[c] = (float(r.min()), float(r.max()))
    G["ratio"][c] = float(r.max() - r.min()); G["imp"][c] = float(((ie.accrued / ex.accrued) - 0.19280).abs().max()) if False else float((ie.accrued / ex.accrued).max() - (ie.accrued / ex.accrued).min())
    tt = ti[(ti.payer == "ROW") & (ti["item"] == "exports")]
    G["terms"][c] = int(((tt.terms != "UNIDENTIFIED") | (tt.credit.abs() > 1e-12)).sum())
    G["cash"][c] = float(ex.paid.loc[2029:].max())
    G["ident"][c] = float((ef.export_new_unpaid - (ex.accrued - ex.paid).reindex(ef.index)).abs().max())
    # stock identity: ROW export claim close = open + new unpaid - old recovery (holder transfers excluded)
    G["stock"][c] = float((ef.opening_export_claim + ef.export_new_unpaid - ef.export_old_recovery - ef.closing_export_claim).abs().max())   # assigned face changes the holder only, the claim stays on ROW
    G["dep"][c] = float(rc.cash_reconciliation_residual.abs().max())
    gap = (cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max() + cl.extinguished.abs().sum()
    G["roll"][c] = float(gap)
    gm = rd(c, "Government_Market")
    G["ctl"][c] = max(float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max()), float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    for y in range(2027, 2056):
        rows.append([c, pol, mode, y, ex.accrued[y], ex.paid[y], ex.accrued[y] - ex.paid[y], ef.export_old_recovery[y], ef.closing_export_claim[y], ex.accrued[y] / k.gdp_nominal[y], ie.accrued[y],
                     toR.accrued[y], toR.paid[y], fromR.accrued[y], fromR.paid[y], toR.paid[y] - rc.clearing_payment[y], ca.dep_ROW[y], rc.restriction_close[y], rc.clearing_payment[y],
                     int((tt[tt.year == y].terms == "UNIDENTIFIED").sum())])
    if mode == "OFF" or c == "FLN":
        ro = cl[(cl.debtor == "ROW") & (cl.holder == "NFC") & (cl["item"] == "exports") & (cl.type == "invoice")]
        for o in range(2027, 2041):
            v = ro[ro.origin.astype(int) == o].sort_values("year"); face = float(v.accrued.sum())
            if face <= 0: continue
            cum = 0.0
            for a in range(1, 6):
                cum += float(v[v.year == o + a].repaid.sum())
                ageing.append([c, o, a, face, cum, cum / face])
wr("Trade_Ledger_Annual.csv", rows, ["case", "policy", "mode", "year", "export_order", "export_cash_current_year", "export_new_unpaid", "export_old_recovery", "export_claim_close", "export_order_over_GDP",
                                      "import_content_of_exports", "domestic_to_ROW_accrued", "domestic_to_ROW_paid", "ROW_to_domestic_accrued", "ROW_to_domestic_paid", "net_cash_to_ROW_paid_minus_ROW_total_payment", "ROW_deposit", "ROW_restricted_deposit",
                                      "ROW_payment_of_old_claims", "export_invoices_terms_UNIDENTIFIED"])
wr("Export_Claim_Ageing.csv", ageing, ["case", "origin_year", "age_years", "face", "cumulative_recovered", "cumulative_share"])
# analytic credit-limit options (existing NativeTrade terms for private buyers: limit = previous orders x days/365); NOT applied to ROW
opt = []
for c in ("FL",):
    l = rd(c, "ledger"); ex = l[(l.payer == "ROW") & (l.payee == "NFC") & (l.item == "exports")].set_index("year").accrued
    for y in (2030, 2038, 2042):
        for d in (0, 1, 2, 5, 30):
            lim = ex[y - 1] * d / 365; opt.append([c, y, d, ex[y - 1], lim, ex[y], max(0.0, ex[y] - lim), max(0.0, ex[y] - lim) / ex[y]])
wr("Credit_Limit_Options_Analytic.csv", opt, ["case", "year", "days", "prior_year_order", "credit_limit", "order", "undelivered_if_applied_to_ROW", "undelivered_share"])
mx = lambda d: max(d.values())
chk("C01", "export order / nominal GDP is constant within each case (max-min, all years)", "PASS" if mx(G["ratio"]) < 1e-9 else "INFO", f"{mx(G['ratio']):.2e}", f"ratio {ratios['FL'][0]:.6f}")
lo = min(v[0] for v in ratios.values()); hi = max(v[1] for v in ratios.values())
chk("C02", "same export/GDP ratio in all 9 cases (OFF, CLR, waiver): exports do not respond to ROW unpaid stock, ROW payment capacity or credit status", "PASS" if hi - lo < 1e-9 else "INFO", f"{lo:.6f}..{hi:.6f}", "export order is an external ratio to GDP; not an endogenous order")
chk("C03", "import content of exports / exports constant (max-min)", "PASS" if mx(G["imp"]) < 1e-9 else "INFO", f"{mx(G['imp']):.2e}")
chk("C04", "ROW export invoices: all TERMS_UNIDENTIFIED and credit 0 (violations, all cases)", "PASS" if sum(G["terms"].values()) == 0 else "FAIL", str(sum(G["terms"].values())), "no identified credit terms for a ROW buyer: gross legacy claim, not an approved trade credit")
chk("C05", "current-year cash on export invoices from 2029 (max trn, all cases)", "INFO", f"{mx(G['cash']):.3f}", "ROW identified cash goes to old claims first (existing priority)")
chk("C06", "export new unpaid (External_Finance_Annual) = order - cash (ledger) (max gap)", "PASS" if mx(G["ident"]) < TOL_ID else "FAIL", f"{mx(G['ident']):.2e}")
chk("C07", "export claim stock: close = open + new unpaid - old recovery (max gap; assigned face moves the holder only)", "PASS" if mx(G["stock"]) < TOL_ID else "FAIL", f"{mx(G['stock']):.2e}")
chk("C08", "ROW deposit roll (ROW_Capacity: close - open - financing - incoming + outgoing) (max gap)", "PASS" if mx(G["dep"]) < 1e-6 else "FAIL", f"{mx(G['dep']):.2e}")
chk("C09", "claim roll identity and no forced extinguishment (max)", "PASS" if mx(G["roll"]) < TOL_ID else "FAIL", f"{mx(G['roll']):.2e}")
chk("C10", "issue identity; BOJ underwriting, reserves added, BOP financing = 0 (max)", "PASS" if mx(G["ctl"]) < TOL_ID else "FAIL", f"{mx(G['ctl']):.2e}")
F = pd.DataFrame(rows, columns=["case", "pol", "mode", "year", "ord", "cash", "unp", "rec", "close", "ratio", "ioe", "d2r_acc", "d2r_paid", "r2d_acc", "r2d_paid", "net", "dep", "restr", "pay", "terms"])
f = F[(F.case == "FL") & (F.year.between(2030, 2042))]
chk("D1", "F 2030-2042 average: export order / new unpaid / old recovery / domestic->ROW cash / ROW total payment (trn per year)", "INFO", f"{f.ord.mean():.1f} / {f.unp.mean():.1f} / {f.rec.mean():.1f} / {f.d2r_paid.mean():.1f} / {f.pay.mean():.1f}")
a = pd.DataFrame(ageing, columns=["case", "o", "age", "face", "cum", "share"])
for c in ("FL", "FLN"):
    z = a[(a.case == c) & (a.o.between(2028, 2036))].groupby("age").share.mean()
    chk(f"D2_{c}", "mean cumulative recovered share of export vintages 2028-2036 by age 1..5 years", "INFO", " / ".join(f"{v:.2f}" for v in z.values))
wr("Checks.csv", checks, ["id", "description", "status", "value", "note"])
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
