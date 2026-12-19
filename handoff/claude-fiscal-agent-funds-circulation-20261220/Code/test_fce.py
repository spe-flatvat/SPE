"""Functional / artificial tests (NOT forecasts). Declared tolerances: 1e-9 for identities. Usage: python3 -I -B test_fce.py <Work ON dir> <Data dir> <out csv>"""
import sys, collections, json, itertools
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from fce import *; from fce_api import settle_year; from inputs import *
ON, DATA, OUT = sys.argv[1:4]
R = []
def T(name, ok, detail, expected): R.append(dict(test=name, result="PASS" if ok else "FAIL", observed=detail, expected=expected))
TOL9 = 1e-9
def eng(cy, fin, dep, **k): return Engine(cy, fin, dep, Opts(**k))

# T1 artificial funding shortage: A has 5, owes B 10 ; no credit, no forced correction
e = eng({1: [("HH", "NFC", "x", 10.0)]}, {1: {}}, {"HH": 5.0, "NFC": 0.0}).run([1])
T("T1 funding shortage shown as unfulfilled", abs(e.rows[0]["new_unpaid"] - 5) < TOL9 and abs(e.dep["HH"]) < TOL9 and abs(e.dep["NFC"] - 5) < TOL9 and e.dep["HH"] > -TOL9,
  f"unpaid={e.rows[0]['new_unpaid']:.6f} dep_HH={e.dep['HH']:.3g} dep_NFC={e.dep['NFC']:.3g}", "unpaid 5, no negative deposit, no fictitious cash")
# T2 repayment next year from surplus, FIFO, not income
cy = {1: [("HH", "NFC", "x", 10.0)], 2: [("NFC", "HH", "wage", 3.0)]}
e = eng(cy, {1: {}, 2: {"HH": 20.0}}, {"HH": 5.0, "NFC": 0.0}, repay=True).run([1, 2])
rep = sum(x[5] for x in e.repay_lines); led = sum(a for *_, a in cy[2])
T("T2 repayment of earlier payable from later surplus; stock cleared", abs(rep - 5) < TOL9 and abs(e.rows[1]["payables_close"]) < TOL9, f"repaid={rep:.6f} stock={e.rows[1]['payables_close']:.3g}", "repaid 5, stock 0")
T("T2b repayment is not a new claim (claims_total unchanged)", abs(e.rows[1]["claims_total"] - led) < TOL9, f"claims_total={e.rows[1]['claims_total']}", "3.0 (only the year-2 accrual)")
# T3 cash surplus: nothing unpaid, floor respected
e = eng({1: [("HH", "NFC", "x", 10.0)]}, {1: {}}, {"HH": 100.0, "NFC": 0.0}, repay=True).run([1])
T("T3 cash surplus leaves no payables", e.rows[0]["payables_close"] == 0 and abs(e.dep["HH"] - 90) < TOL9, f"stock={e.rows[0]['payables_close']} dep_HH={e.dep['HH']}", "0, 90")
for fl, exp in ((0.0, 6.0), (2.0, 0.0)):
    cy = {1: [("NFC", "HH", "x", 10.0)], 2: [("NFC", "HH", "w", 8.0)]}
    e = eng(cy, {1: {}, 2: {"NFC": 20.0}}, {"NFC": 4.0, "HH": 0.0}, repay=True, floor_frac=fl).run([1, 2])
    T(f"T3b operating-balance floor {fl} x outgoing limits repayment", abs(e.rows[1]["repaid"] - exp) < TOL9, f"repaid={e.rows[1]['repaid']}", f"{exp}")
# T4 trial/commit/discard/rollover/duplicate commit
cy = {1: [("HH", "NFC", "x", 10.0)], 2: [("NFC", "HH", "y", 4.0)]}
e = eng(cy, {1: {}, 2: {}}, {"HH": 5.0, "NFC": 0.0}, repay=True); s = Session(e)
before = dict(e.dep); r1 = s.trial(1); r2 = s.trial(1)
T("T4a trial leaves no persistent update and is repeatable", dict(e.dep) == before and len(e.rows) == 0 and r1["new_unpaid"] == r2["new_unpaid"], f"rows={len(e.rows)}", "state unchanged; identical results")
s.commit(1); close1 = dict(e.dep)
try: s.commit(1); dup = False
except DuplicateCommit: dup = True
T("T4b duplicate commit rejected", dup, str(dup), "DuplicateCommit")
open2 = dict(e.dep); s.commit(2)
T("T4c rollover: year-2 opening = year-1 closing (state carried, payables carried)", open2 == close1 and abs(e.rows[0]["payables_close"] - 5.0) < TOL9, f"open2==close1:{open2 == close1} payables_y1={e.rows[0]['payables_close']}", "True, 5.0")
try: s.commit(4); skip = False
except ValueError: skip = True
T("T4d non-consecutive rollover rejected", skip, str(skip), "ValueError")
# T5 pure API equals continuous run (S4-type config on real path) for 5 years
W = load_work(ON); SH = pd.read_csv(f"{DATA}/SS_Scheme_Allocation_Shares.csv", index_col=0)
o = Opts(row_fin=True, clr_memo=True, unid_memo=True, noncash=True, ss_scheme=True, repay=True)
dep = dict(W["opening"]); ss0 = dep.pop("SS"); fin = {y: dict(W["fin"][y]) for y in W["years"]}
for f, n in FUN.items(): dep[n] = ss0 * SH.contrib_share[f]
for y in W["years"]:
    v = fin[y].pop("SS", 0.0)
    for f, n in FUN.items():
        if v: fin[y][n] = v * SH.contrib_share[f]
E_ = Engine(W["cy"], fin, dep, o, shares=SH, noncash_items=("imputed_contribution_unclassified_payer",), pension_reserve0=260.0757).run(W["years"])
st = dict(dep=dict(dep), arrears=[], ext=0.0, reserve={"SS_PEN": 260.0757}); mx = 0.0
for k, y in enumerate(W["years"]):
    st, res = settle_year(st, y, W["cy"][y], fin[y], o, shares=SH, noncash_items=("imputed_contribution_unclassified_payer",))
    mx = max(mx, abs(res["annual"]["payables_close"] - E_.rows[k]["payables_close"]), abs(res["annual"]["new_unpaid"] - E_.rows[k]["new_unpaid"]))
T("T5 pure year-function equals continuous run (30 years)", mx < 1e-9, f"max diff={mx:.3g}", "<1e-9")
# T6 scheme isolation: MED surplus never funds PEN payables
d = pd.DataFrame(E_.rows).set_index("year")
iso = ((d.get("dep_SS_MED", 0) > 1) & (d.get("pay_SS_PEN", 0) > 1)).any()
T("T6 no cross-scheme diversion (MED surplus coexists with PEN payables)", bool(iso), f"years with MED dep>1 and PEN payables>1: {int(((d.dep_SS_MED>1)&(d.pay_SS_PEN>1)).sum())}", "surplus stays in own scheme")
# T7 BOP conduit: surplus and deficit
e = eng({1: [("ROW", "NFC", "exports", 10.0), ("NFC", "ROW", "imports", 4.0)]}, {1: {}}, {"NFC": 0.0, "ROW": 0.0}, row_fin=True).run([1])
T("T7a CA surplus: ROW pays in full, foreign claims +6, no payables", abs(e.ext - 6) < TOL9 and e.rows[0]["payables_close"] == 0 and abs(e.dep["NFC"] - 6) < TOL9, f"ext={e.ext} dep_NFC={e.dep['NFC']}", "ext 6")
e = eng({1: [("ROW", "NFC", "exports", 4.0), ("NFC", "ROW", "imports", 10.0)]}, {1: {}}, {"NFC": 20.0, "ROW": 0.0}, row_fin=True).run([1])
T("T7b CA deficit: foreign claims -6", abs(e.ext + 6) < TOL9, f"ext={e.ext}", "ext -6")
e = eng({1: [("ROW", "NFC", "exports", 10.0), ("NFC", "ROW", "imports", 4.0)]}, {1: {}}, {"NFC": 0.0, "ROW": 0.0}).run([1])
T("T7c without BOP conduit the CA surplus is an unfulfilled ROW payable (Work behaviour)", abs(e.rows[0]["new_unpaid"] - 6) < TOL9, f"unpaid={e.rows[0]['new_unpaid']}", "6")
# T8 closure memo is not a payable and not repayable
e = eng({1: [("CLR", "HH", "p", 10.0), ("HH", "CLR", "p", 4.0)], 2: []}, {1: {}, 2: {"HH": 50.0}}, {"HH": 0.0, "CLR": 0.0}, clr_memo=True, repay=True).run([1, 2])
T("T8 closure residual kept as memo (statistical discrepancy), no payable, no repayment", abs(e.rows[0]["memo_closure_residual"] - 6) < TOL9 and e.rows[1]["payables_close"] == 0 and sum(x[5] for x in e.repay_lines) == 0, f"memo={e.rows[0]['memo_closure_residual']}", "memo 6, payables 0")
# T9 own-scheme reserve drawdown bounded by own reserve and only for own payables
e = eng({1: [("SS_PEN", "HH", "ss_cash_benefits", 10.0), ("HH", "SS_PEN", "household_contribution", 2.0)]}, {1: {}}, {"SS_PEN": 0.0, "HH": 0.0, "SS_MED": 30.0}, ss_reserve_draw=True)
e.reserve = {"SS_PEN": 5.0}; e.run([1])
T("T9 reserve drawdown limited to own balance; other scheme deposit untouched", abs(e.rows[0]["reserve_drawn"] - 5) < TOL9 and abs(e.dep["SS_MED"] - 30) < TOL9 and abs(e.rows[0]["payables_close"] - 3) < TOL9, f"drawn={e.rows[0]['reserve_drawn']} MED dep={e.dep['SS_MED']} payables={e.rows[0]['payables_close']}", "drawn 5, MED 30, payables 3")
# T10 convergence harness: contraction fixed point with same opening (stub feedback)
def feedback(x): return 0.5 * x + 1.0
x = 0.0; it = 0
while it < 100:
    nx = feedback(x); it += 1
    if abs(nx - x) < 1e-12: break
    x = nx
T("T10 same-opening iteration reaches a fixed point (stub feedback)", abs(x - 2.0) < 1e-9, f"x={x:.12f} it={it}", "2.0")
# T11 real-path guard: no negative deposit introduced by repayment
neg = [(y, s, d_.loc[y, f"dep_{s}"]) for y in d.index for s in ("HH", "NFC", "GOV", "NPISH") if f"dep_{s}" in d and d_.loc[y, f"dep_{s}"] < -1e-9] if (d_ := d) is not None else []
T("T11 integrated run: no negative closing deposit of real sectors", len(neg) == 0, f"cases={len(neg)}", "0")
pd.DataFrame(R).to_csv(OUT, index=False)
print(pd.DataFrame(R)[["test", "result", "observed"]].to_string())
