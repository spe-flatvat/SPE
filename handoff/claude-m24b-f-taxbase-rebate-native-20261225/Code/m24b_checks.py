"""M24b (F broadening / allocation / rebate) checks.  Usage: m24b_checks.py RUNS_DIR OUT_DIR  (run from the delivery root).  Tolerances unchanged (1e-8, ceiling 1800).  Expectations: Logs/Expectations.md."""
import csv, os, sys, math
import pandas as pd
runs, out = sys.argv[1:3]; TOL = 1e-8; checks = []
def chk(i, d, s, v, n=""): checks.append([i, d, s, v, n])
P = lambda c: os.path.join(runs, "X_" + c)
def allcsv(d): return {os.path.relpath(os.path.join(a, f), d) for a, _, fs in os.walk(d) for f in fs if f.endswith(".csv") and "/job" not in a and "/stage" not in a}
def bytecmp(a, b):
    fa, fb = allcsv(P(a)), allcsv(P(b)); same = [f for f in fa & fb if open(f"{P(a)}/{f}", "rb").read() == open(f"{P(b)}/{f}", "rb").read()]
    return len(fa), len(fb), len(same)
cases = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
def common_cmp(a, b):
    fa, fb = allcsv(P(a)), allcsv(P(b)); com = sorted(fa & fb)
    same = [f for f in com if open(f"{P(a)}/{f}", "rb").read() == open(f"{P(b)}/{f}", "rb").read()]
    return len(com), len(same), sorted(fa - fb), sorted(fb - fa)
r = bytecmp("B24RF1", "F0"); chk("R1", "default-OFF regression: F -0.5% with the M24b code (rebate flag unset) vs the M23-time F0 [pre-registered Z1]", "PASS" if r[2] == r[0] == r[1] else "FAIL", f"{r[2]}/{r[0]} identical")
for a, b, i, d in (("B24BR0", "G0F", "Z2a", "BROAD_DIRECT, gate ON, 0%: payment 0 => common files identical to the no-rebate F run"), ("B24BRM", "IF0", "Z2b", "same, -0.5%"),
                   ("B24SC0", "G0F", "Z4a", "SQ_CONS, gate ON, 0%: pool 0 => identical to no-rebate F"), ("B24TX0", "G0F", "Z4b", "TAX4_REF(SQ reference), gate ON, 0%: identical to no-rebate F")):
    if os.path.isdir(P(a)):
        n, s, xa, xb = common_cmp(a, b); chk(i, d + " [pre-registered]", "PASS" if n == s else "FAIL", f"{s}/{n} common files identical; extra in rebate run: {xa}")
if os.path.isdir(P("B24BR0G2")):
    n, s, xa, xb = common_cmp("B24BR0G2", "B24BR0G"); chk("Z8", "reproduction of the representative ON case (gate OFF, 0%) [pre-registered Z8]", "PASS" if n == s and not xa and not xb else "FAIL", f"{s}/{n} identical")
# Z5 ledger rules
led = pd.read_csv("Data/Allocation_Rebate_Ledger_M24b.csv"); ok5 = True; msg = []
for c, x in led.groupby("case"):
    x = x.dropna(subset=["rebate_paid"])
    if len(x) == 0: continue
    if x.year.duplicated().any() or x.year.min() < 2036: ok5 = False; msg.append(c + ":year")
    if (x.rebate_paid > 0.5 * x.pool + 1e-8).any() or (0.5 * x.pool > x.f_cash_source + 1e-8).any(): ok5 = False; msg.append(c + ":cap")
    if ((x.rebate_entitled - x.rebate_paid - x.deferred_for_cash).abs() > 1e-8).any(): ok5 = False; msg.append(c + ":unpaid")
chk("Z5", "one distribution per source year, start 2036, paid <= 50% of pool <= confirmed cash, entitled = paid + unpaid (tolerance 1e-8: ledger CSV has 10 significant digits) [pre-registered Z5]", "PASS" if ok5 else "FAIL", ";".join(msg) or "all ledger rows")
# paid vs household effect (diagnostic, INFO)
an = pd.read_csv("Data/Annual_Comparison_M24b.csv")
for on, off, i in (("B24BR0G", "G0F", "Z3a"), ("B24BRMG", "IF0", "Z3b")):
    if os.path.isdir(P(on)):
        x = an[an.case == on].set_index("year"); y = an[an.case == off].set_index("year"); rb = pd.read_csv(os.path.join(P(on), "F_Rebate_Annual.csv")).set_index("year")
        chk(i, f"gate OFF diagnostic 2036: paid {rb.loc[2036,'rebate_paid']:.4f}; change in household disposable income / government unfunded (central+local) vs the no-rebate F run (INFO)", "INFO",
            f"disposable {x.loc[2036,'hh_disposable_accrual']-y.loc[2036,'hh_disposable_accrual']:.4f}; unfunded {x.loc[2036,'gov_unfunded_central_local']-y.loc[2036,'gov_unfunded_central_local']:.4f}")
def idents(c):
    cl = pd.read_csv(os.path.join(P(c), "Claim_Roll.csv")); gap = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max())
    ca = pd.read_csv(os.path.join(P(c), "Cash_Annual.csv")); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]
    cash = max(abs(float(ca.loc[i, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[i, [x for x in ca.columns if x.startswith("cash_out_")]].sum())) for i in ca.index)
    gm = pd.read_csv(os.path.join(P(c), "Government_Market.csv")); iss = float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())
    zero = max(float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    rr = float(pd.read_csv(os.path.join(P(c), "ROW_Capacity.csv")).cash_reconciliation_residual.abs().max())
    return gap, cash, iss, zero, rr
new = [c["case"] for c in cases if c["case"].startswith("B24")]
cs = [c for c in new if os.path.isdir(P(c))]; Z = {c: idents(c) for c in cs}
chk("B09a", "claim roll identity, no forced extinguishment (max)", "PASS" if max(z[0] for z in Z.values()) < TOL else "FAIL", f"{max(z[0] for z in Z.values()):.2e}", f"{len(cs)} runs")
chk("B09b", "cash conservation (max)", "PASS" if max(z[1] for z in Z.values()) < 1e-6 else "FAIL", f"{max(z[1] for z in Z.values()):.2e}")
chk("B09c", "issue identity (max)", "PASS" if max(z[2] for z in Z.values()) < TOL else "FAIL", f"{max(z[2] for z in Z.values()):.2e}")
chk("B09d", "BOJ underwriting, reserves added, BOP financing = 0 (max abs)", "PASS" if max(z[3] for z in Z.values()) == 0 else "FAIL", f"{max(z[3] for z in Z.values()):.2e}")
chk("B09e", "ROW deposit roll residual (max)", "PASS" if max(z[4] for z in Z.values()) < TOL else "FAIL", f"{max(z[4] for z in Z.values()):.2e}")
for c in cs:
    it = pd.read_csv(os.path.join(P(c), "Iterations.csv")); it = it[pd.to_numeric(it.year, errors="coerce").notna()]
    res = [x for x in it.columns if x.endswith("_residual")]; last = it.groupby("year").tail(1)
    mx = float(last[res].abs().max().max()); nit = int((it.groupby("year").iteration.max() + 1).max())
    years = sorted(pd.read_csv(os.path.join(P(c), "Kernel_ON_Annual.csv")).year.astype(int).unique())
    ok = mx <= TOL and nit < 1800 and years == list(range(2026, 2056))
    chk(f"B10_{c}", "max residual last iteration (1e-8) / max iterations (<1800) / 30 years", "PASS" if ok else "FAIL", f"{mx:.2e} / {nit} / {years[0]}-{years[-1]}")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "value", "note"]); w.writerows(checks)
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
