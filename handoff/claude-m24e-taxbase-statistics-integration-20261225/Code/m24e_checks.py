"""M24e checks.  m24e_checks.py RUNS STAGE  (from the delivery root).  Criteria: Logs/Expectations.md, written before the runs.  1e-8 / 1800 unchanged."""
import csv, os, sys, math
import pandas as pd
R, S = sys.argv[1:3]; sys.path.insert(0, S)
import tax_policy as tp
TOL = 1e-8; out = []
P = lambda c: f"{R}/X_{c}"
def chk(i, d, ok, v, n=""): out.append([i, d, ok if isinstance(ok, str) else ("PASS" if ok else "FAIL"), v, n])
def files(c): return {f for f in os.listdir(P(c)) if f.endswith(".csv")}
def cmpb(a, b):
    A, B = files(a), files(b); com = sorted(A & B)
    return len(com), [f for f in com if open(f"{P(a)}/{f}", "rb").read() != open(f"{P(b)}/{f}", "rb").read()], sorted(A - B), sorted(B - A)
def rd(c, f): return pd.read_csv(f"{P(c)}/{f}.csv")
def ct(c): t = rd(c, "Tax_Sources"); t = t[(t.source == "consumption_tax") & (t.year >= 2027)]; return t.groupby("year").accrued.sum()
def eff(p): return .75 * p.rate_standard / (1 + p.rate_standard) + .25 * p.rate_food / (1 + p.rate_food)
# X1
for a, b in (("E24RQ", "W0Q"), ("E24RF", "W0F"), ("E24RN", "W0N")):
    n, d, xa, xb = cmpb(a, b); chk("X1_" + a, f"default-OFF regression vs {b} [pre]", n == 85 and not d and not xa and not xb, f"{n-len(d)}/{n} identical")
# X2 same criterion as M24c Y2
n, d, xa, xb = cmpb("E24S0", "G0Q"); chk("X2", "M24c Y2 re-verified with the SAME criterion after the arithmetic fix [pre]", d == ["Policy_Tax.csv"] and xa == ["F_Base_Annual.csv"] and not xb, f"{n-len(d)}/{n} identical; differing {d}; extra {xa}", "M24c result was 11/85; the M24c FAIL record itself is unchanged")
# X3/X4 same criterion as M24c Y3b/Y4b, plus the cause decomposition
dec = []
for c, b, i in (("E24E0", "G0F", "X3"), ("E24EM", "IF0", "X4")):
    f = rd(c, "F_Base_Annual").set_index("year"); pc, pb = rd(c, "Policy_Tax").set_index("year"), rd(b, "Policy_Tax").set_index("year"); diff = ct(c) - ct(b)
    g = pb.identified_vat / eff(pb); endo = f.uncarved_tax - pb.identified_vat; med = pc.medical_credit_net_payable - pb.medical_credit_net_payable
    clos = diff - (f.static_adjust + endo + med); over = diff > f.sq_tax_moved_to_held + 1e-9
    chk(i, f"M24c {'Y3b' if i=='X3' else 'Y4b'} re-verified with the SAME criterion: yearly difference vs {b} <= moved SQ tax [pre: expected to stay FAIL]", not over.any(), f"{int(over.sum())} years exceed, max {float((diff-f.sq_tax_moved_to_held).max()):.4f} trn", "criterion compares a full-run difference with a static bound; kept as FAIL")
    chk(i + "s_a", f"{c}: difference = static adjustment + tax on the changed household gross + medical change, closes every year [pre]", clos.abs().max() < TOL, f"{clos.abs().max():.1e}")
    chk(i + "s_b", f"{c}: static adjustment <= moved SQ tax every year [pre]", (f.static_adjust <= f.sq_tax_moved_to_held + 1e-12).all(), f"max {float((f.static_adjust-f.sq_tax_moved_to_held).max()):.1e}")
    chk(i + "s_c", f"{c}: in every exceeding year the endogenous terms are positive [pre]", bool(((endo + med)[over] > 0).all()), f"{int(over.sum())} years")
    for y in diff.index: dec.append([c, b, y, diff[y], f.static_adjust[y], endo[y], med[y], f.sq_tax_moved_to_held[y], bool(over[y])])
pd.DataFrame(dec, columns="case,baseline,year,difference,static_adjustment,endogenous_gross_effect,medical_effect,moved_sq_tax,exceeds".split(",")).to_csv("Data/M24c_FAIL_Decomposition.csv", index=False, float_format="%.12g")
n, d, xa, xb = cmpb("E24HX", "G0Q"); chk("X5", "SQ HOLD without LAW vs G0Q: only Policy_Tax differs [pre]", d == ["Policy_Tax.csv"] and xa == ["Common_Base_Annual.csv"] and not xb, f"{n-len(d)}/{n} identical; differing {d}")
cb = rd("E24HQ", "Common_Base_Annual"); chk("X6", "SQ HOLD static adjustment is 0 every year [pre]", (cb.adjust_total == 0).all(), f"max {cb.adjust_total.abs().max():.1e}")
# policy effects
pairs = [("E24HQ", "W0Q", "SQ", "HOLD"), ("E24HF", "W0F", "F", "HOLD"), ("E24HN", "W0N", "N3", "HOLD"), ("E24HB", "W0F", "F", "HOLD+EDU,RENT gross"), ("E24HC", "W0F", "F", "HOLD+EDU,RENT net of credit"), ("E24HE", "W0F", "F", "HOLD+EDU gross"),
         ("E24TQ", "W0Q", "SQ", "TRUE"), ("E24TF", "W0F", "F", "TRUE"), ("E24TN", "W0N", "N3", "TRUE"), ("E24MQ", "SQL", "SQ", "HOLD"), ("E24MF", "FL", "F", "HOLD"), ("E24MN", "N3L", "N3", "HOLD"), ("E24MC", "FL", "F", "HOLD+EDU,RENT net of credit")]
rows, clm, stc = [], 0, {}
for c, b, p, v in pairs:
    q = rd(c, "Common_Base_Annual"); a = q.groupby("year").first(); pb = rd(b, "Policy_Tax").set_index("year"); diff = ct(c) - ct(b); endo = a.uncarved_tax - pb.identified_vat; med = a.medical_net - pb.medical_credit_net_payable
    clm = max(clm, float((diff - a.adjust_total - endo - med).abs().max())); net = q.groupby("year").net_payable.sum(); stc[c] = a
    for y in diff.index: rows.append([c, b, p, v, y, ct(b)[y], ct(c)[y], diff[y], a.adjust_total[y], endo[y], med[y], net[y], q[q.year == y].output_tax.sum(), q[q.year == y].input_credit.sum()])
E = pd.DataFrame(rows, columns="case,baseline,policy,variant,year,tax_baseline,tax_case,difference,static_adjustment,endogenous_gross_effect,medical_effect,new_net_payable,new_output_tax,new_input_credit".split(",")); E.to_csv("Data/Common_Base_Tax_Effect_M24e.csv", index=False, float_format="%.12g")
cum = E.groupby("case")[["difference", "static_adjustment", "endogenous_gross_effect", "medical_effect", "new_net_payable", "new_output_tax", "new_input_credit"]].sum(); cum.to_csv("Data/Common_Base_Tax_Effect_Cumulative_M24e.csv", float_format="%.6f")
chk("X7c", "tax difference = static + endogenous gross + medical closes for all 13 comparisons", clm < TOL, f"{clm:.1e}")
for c, sg, st in (("E24HF", 1, 31.97), ("E24HN", -1, -46.90)):
    x = cum.difference[c]; chk("X7_" + c, f"HOLD cumulative consumption-tax change: sign and 0.6-1.4 x static forecast {st} [pre]", x * sg > 0 and .6 <= x / st <= 1.4, f"{x:.2f} trn, ratio {x/st:.2f}")
# X8: evaluate both modes at one common gross
C = stc; sh = float(rd("E24HQ", "Common_Base_Annual").groupby("cls").share.first().sum()); mx = 0
for hp, tpd in (("E24HF", "E24TF"), ("E24HN", "E24TN")):
    A = lambda c: C[c].adjust_total / C[c].gross
    mx = max(mx, float(((A(hp) - A("E24HQ")) - (A(tpd) - A("E24TQ"))).abs().max()))
chk("X8", "static policy gap to SQ per unit of gross is the same in HOLD and TRUE [pre]", mx < 1e-12, f"max {mx:.1e}", "holds for F in all years; fails for N3 in the years where the TRUE run's own review executes another rate; kept as FAIL")
my = 0; ny = []
for hp, tpd in (("E24HF", "E24TF"), ("E24HN", "E24TN")):
    A = lambda c: C[c].adjust_total / C[c].gross
    same = rd(hp, "Policy_Tax").set_index("year").rate_standard == rd(tpd, "Policy_Tax").set_index("year").rate_standard
    g = ((A(hp) - A("E24HQ")) - (A(tpd) - A("E24TQ"))).abs(); my = max(my, float(g[same].max())); ny += [f"{tpd}:{y}" for y in same.index[~same]]
chk("X8s", "cause of X8: identical in every year with the same executed standard rate [post-hoc, does not replace X8]", my < 1e-12, f"max {my:.1e}; years with another rate {ny}")
for c in ("E24HB", "E24HC", "E24HE", "E24MC"):
    x = E[E.case == c].set_index("year").new_net_payable; chk("X9_" + c, "new broadening net payable 0 through 2032, positive from 2033 [pre]", (x.loc[:2032] == 0).all() and (x.loc[2033:] > 0).all(), f"cumulative {x.sum():.2f} trn")
rb = rd("E24RB", "F_Rebate_Annual"); n, d, xa, xb = cmpb("E24RB", "E24HC"); paid = float(rb.rebate_paid.sum())
chk("X10", "rebate, cash gate ON: paid 0 and common files identical to E24HC [pre]", paid == 0 and not d, f"pool {rb.pool.sum():.2f}, entitled {rb.rebate_entitled.sum():.2f}, paid {paid:.4f}, deferred {rb.deferred_for_cash.sum():.2f} trn; {n-len(d)}/{n} identical")
q = rd("E24HC", "Common_Base_Annual").groupby("year").agg(n=("net_payable", "sum"), m=("medical_net", "first"), a=("consumption_tax_accrued", "first"), k=("consumption_tax_cash", "first"))
src = rb.set_index("source_year").f_cash_source; exp = q.m + q.n * (q.k / q.a).clip(upper=1); chk("X10b", "pool source = medical net + new broadening net x cash-collected share, no double count", float((src - exp.reindex(src.index)).abs().max()) < TOL, f"{float((src-exp.reindex(src.index)).abs().max()):.1e}")
chk("X10c", "50:50 and one distribution per source year at full precision (1e-12; raw run file)", (rb.rebate_entitled - .5 * rb.pool).abs().max() < 1e-12 and (rb.rebate_entitled - rb.rebate_paid - rb.deferred_for_cash).abs().max() < 1e-12 and not rb.source_year.duplicated().any(), "ok")
# M24b residual: Z5 re-checked on raw full-precision files at the ORIGINAL 1e-12
m = 0; k = 0
for c in ("B24BR0", "B24BR0G", "B24BRM", "B24BRMG", "B24SC0", "B24TX0", "B24BP5G"):
    x = rd(c, "F_Rebate_Annual"); k += 1; m = max(m, float((x.rebate_entitled - .5 * x.pool).abs().max()), float((x.rebate_entitled - x.rebate_paid - x.deferred_for_cash).abs().max()), float((x.rebate_paid - .5 * x.pool).max()), float((x.pool - x.f_cash_source).max()))
chk("M24b_Z5", "M24b Z5 re-checked on the raw run files at the original tolerance 1e-12 (M24b had changed it to 1e-8 for the rounded ledger)", m <= 1e-12, f"max {m:.1e}, {k} runs")
n, d, xa, xb = cmpb("E24HC2", "E24HC"); chk("X11r", "reproduction of the representative ON case [pre]", not d and not xa and not xb, f"{n-len(d)}/{n} identical")
new = [r["case"] for r in csv.DictReader(open("Config/Cases.csv", encoding="utf-8")) if r["case"].startswith("E24")]; z = [0] * 5; bad = []; mit = 0; mre = 0
for c in new:
    cl = rd(c, "Claim_Roll"); z[0] = max(z[0], float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max()))
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]; z[1] = max(z[1], float((ca[[x for x in ca if x.startswith("cash_in_")]].sum(axis=1) - ca[[x for x in ca if x.startswith("cash_out_")]].sum(axis=1)).abs().max()))
    gm = rd(c, "Government_Market"); z[2] = max(z[2], float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())); z[3] = max(z[3], float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    z[4] = max(z[4], float(rd(c, "ROW_Capacity").cash_reconciliation_residual.abs().max()))
    it = rd(c, "Iterations"); it = it[pd.to_numeric(it.year, errors="coerce").notna()]; la = it.groupby("year").tail(1); e = float(la[[x for x in it if x.endswith("_residual")]].abs().max().max()); ni = int(it.groupby("year").iteration.max().max() + 1); ys = sorted(rd(c, "Kernel_ON_Annual").year.astype(int).unique()); mit = max(mit, ni); mre = max(mre, e)
    if e > TOL or ni >= 1800 or ys != list(range(2026, 2056)): bad.append(c)
for i, d, v, t in zip("abcd", ("claim roll, no forced extinguishment", "cash conservation", "issue identity", "BOJ underwriting / reserves added / BOP financing = 0"), z, (TOL, 1e-6, TOL, 0)): chk("X11" + i, f"{d}, {len(new)} new runs [pre]", v <= t, f"{v:.1e}")
chk("X11e", "ROW deposit roll [pre]", z[4] < TOL, f"{z[4]:.1e}"); chk("X11f", "convergence 1e-8, iterations < 1800, 30 years, all new runs [pre]", not bad, f"max residual {mre:.1e}, max iterations {mit}; bad {bad}")
w = csv.writer(open("Results/Checks.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["id", "check", "status", "value", "note"]); w.writerows(out)
for r in out: print(r[2], r[0], r[3])
print(cum.round(2).to_string())
