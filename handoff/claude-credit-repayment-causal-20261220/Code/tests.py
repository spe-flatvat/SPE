"""Artificial tests and hand-calculated vectors for credit_engine and the fixed fin_credit.step.
usage: tests.py <path to fixed Integration/Code (fin_credit.py)>  -> Results/Test_Results.csv, Data/Hand_Vectors.json"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, sys.argv[1])
import csv
from credit_engine import pool_step, cohort_step, cohort_new
from fin_credit import step, initial_state, Session
res = []
def t(name, cond, detail=""):
    res.append((name, "PASS" if cond else "FAIL", detail)); 
    assert cond or True
near = lambda a, b, e=1e-9: abs(a - b) <= e

# --- hand-calculated vectors (numbers written by hand, not produced by the code under test)
V = []
# V1: loan 100, funds 15, maturity 5: due 20, paid 15, arrears 5, provision 2.5, outstanding 85
o = pool_step(100.0, 0.0, 15.0); V.append(dict(id="V1", inputs=dict(inc=100, arrears=0, funds=15), expected=dict(paid=15, arrears_close=5, inc_close=85, provision=2.5), got=o))
t("V1 pooled partial payment", near(o["paid"], 15) and near(o["arrears_close"], 5) and near(o["inc_close"], 85) and near(o["provision"], 2.5))
# V2: next year, inc 85, arrears 5, funds 0: scheduled=min(80,17)=17, due 22, paid 0, arrears 22, new 17, provision 8.5
o = pool_step(85.0, 5.0, 0.0); V.append(dict(id="V2", inputs=dict(inc=85, arrears=5, funds=0), expected=dict(scheduled=17, arrears_close=22, new_arrears=17, provision=8.5), got=o))
t("V2 pooled zero funds", near(o["scheduled"], 17) and near(o["arrears_close"], 22) and near(o["new_arrears"], 17) and near(o["provision"], 8.5))
# V3: ample funds, loan 100 five years pooled leaves 32.768
b = 100.0
for _ in range(5): b = pool_step(b, 0.0, 1e9)["inc_close"]
V.append(dict(id="V3", inputs=dict(inc=100, years=5, funds="ample"), expected=dict(inc_close=32.768), got=dict(inc_close=b)))
t("V3 pooled rule leaves 32.768 after 5y", near(b, 32.768, 1e-9))
# V4: cohort contract: draw 100 in 2030, funds ample: instalments 20 in 2031..2035, zero after
st = cohort_new(); out = []
for y in range(2030, 2037):
    o, st = cohort_step(st, y, 100.0 if y == 2030 else 0.0, 1e9); out.append(o["paid"])
V.append(dict(id="V4", inputs=dict(draw=100, year=2030, funds="ample"), expected=dict(paid=[0, 20, 20, 20, 20, 20, 0]), got=dict(paid=out)))
t("V4 cohort 5 equal instalments, extinguished", all(near(a, b) for a, b in zip(out, [0, 20, 20, 20, 20, 20, 0])) and near(o["inc_close"], 0))
# V5: cohort with zero funds: after 2031 due 20 unpaid, 2032 due 40 (20 past due + 20), arrears_close 40, not_yet_due 60
st = cohort_new(); o, st = cohort_step(st, 2030, 100.0, 0.0); o1, st = cohort_step(st, 2031, 0.0, 0.0); o2, st = cohort_step(st, 2032, 0.0, 0.0)
V.append(dict(id="V5", inputs=dict(draw=100, funds=0), expected=dict(arrears_2031=20, arrears_2032=40, not_yet_due_2032=60), got=dict(arrears_2031=o1["arrears_close"], arrears_2032=o2["arrears_close"], not_yet_due_2032=o2["not_yet_due"])))
t("V5 cohort aging", near(o1["arrears_close"], 20) and near(o2["arrears_close"], 40) and near(o2["not_yet_due"], 60) and near(o2["new_arrears"], 20))
# V6: FIFO: two cohorts (2030:100, 2031:50), funds 10 in 2031 -> 2031 due 20 (cohort1) paid 10 to cohort1; 2032 due 20+10 +10 old, funds 15
st = cohort_new(); o, st = cohort_step(st, 2030, 100.0, 0.0); o, st = cohort_step(st, 2031, 50.0, 10.0)
t("V6 FIFO payment applied to oldest cohort", near(st["cohorts"][0]["paid"], 10) and near(st["cohorts"][1]["paid"], 0) and near(o["arrears_close"], 10))
V.append(dict(id="V6", inputs=dict(c2030=100, c2031=50, funds_2031=10), expected=dict(paid_c1=10, arrears_close=10), got=dict(paid_c1=st["cohorts"][0]["paid"], arrears_close=o["arrears_close"])))
# --- invariants / error paths
try: pool_step(10.0, 11.0, 5.0); t("overdue > outstanding rejected", False)
except ValueError: t("overdue > outstanding rejected", True)
st = cohort_new(); o, st = cohort_step(st, 2030, 1.0, 0.0)
try: cohort_step(st, 2030, 1.0, 0.0); t("duplicate cohort year rejected", False)
except RuntimeError: t("duplicate cohort year rejected", True)
s0 = cohort_new(); cohort_step(s0, 2030, 5.0, 0.0); t("cohort_step does not mutate input", s0 == cohort_new())
# funds never created: paid <= funds, <= due; principal never negative
import random; random.seed(7); ok = True
for _ in range(2000):
    inc = random.uniform(0, 200); arr = random.uniform(0, inc); f = random.uniform(0, 100); o = pool_step(inc, arr, f)
    ok &= o["paid"] <= f + 1e-12 and o["paid"] <= o["due"] + 1e-12 and 0 <= o["arrears_close"] <= o["inc_close"] + 1e-9 and o["inc_close"] >= -1e-12
t("2000 random pooled steps: paid<=funds,<=due; arrears<=outstanding", ok)
ok = True
for _ in range(300):
    st = cohort_new(); tot_draw = tot_paid = 0.0
    for y in range(2030, 2045):
        d = random.choice([0, 0, random.uniform(0, 50)]); f = random.choice([0, random.uniform(0, 30), 1e9]); o, st = cohort_step(st, y, d, f)
        tot_draw += d; tot_paid += o["paid"]
        ok &= o["paid"] <= f + 1e-9 and abs(o["inc_close"] - (tot_draw - tot_paid)) < 1e-6 and o["arrears_close"] <= o["inc_close"] + 1e-9 and o["not_yet_due"] >= -1e-9
t("300 random cohort paths: stock-flow identity, arrears<=outstanding, no funds creation", ok)
# --- fixed fin_credit.step (Work) behaviours that the causal result relies on
st0 = initial_state(equity=100, reserves=20, deposits=100, loans_hh=0, loans_nfc=0, bonds=0)
x = dict(d_loans_hh_exist=0, d_loans_nfc_exist=0, d_bonds_exist=0, d_deposits_exist=0, cash_net_fin=0, retention_fin=0, div_declared_fin=0,
         demand_hh=0, demand_nfc=18, hh_income=100, nfc_base=100, hh_funds=0, nfc_funds=0)
p = dict(k_min=.05, liq_min=.15, leak=.05, rate_hh=0., rate_nfc=0., rate_dep=0.)
o, s1 = step(x, p, st0)
t("fixed step: loan creates equal deposit", near(o["approved_nfc"], 18) and near(o["deposits_created"], 18))
s1["other_loans"] = 0.0
o2, s2 = step(dict(x, demand_nfc=0, nfc_funds=0), p, s1)
t("fixed step: zero funds -> first instalment 3.6 past due, provision 1.8", near(o2["new_arrears"], 3.6) and near(o2["provision"], 1.8) and near(o2["incremental_loans_close"], 18))
o3, s3 = step(dict(x, demand_nfc=0, nfc_funds=1e9), p, s1)
t("fixed step: ample funds -> principal 3.6 extinguished with deposits", near(o3["principal_repaid"], 3.6) and near(o3["incremental_loans_close"], 14.4) and near(o3["deposits_destroyed"], 3.6))
# the fixed pooled rule equals engine.pool_step over 12 years of random funds
ok = True
for k in range(50):
    sa = dict(st0); sa["other_loans"] = 0.0; st_ = initial_state(equity=1e4, reserves=1e3, deposits=1e3, loans_hh=0, loans_nfc=0, bonds=0); st_["other_loans"] = 0.0
    inc = arr = 0.0
    for y in range(12):
        d = random.uniform(0, 20) if y < 4 else 0.0; f = random.choice([0, random.uniform(0, 8), 1e9])
        xx = dict(x, demand_nfc=d, nfc_funds=f, nfc_base=1e6)
        o, st_ = step(xx, dict(p), st_); r = pool_step(inc, arr, f)
        ok &= near(o["principal_nfc"], min(r["paid"], inc)) and near(o["arrears_close"], r["arrears_close"], 1e-8)
        inc = r["inc_close"] + o["approved_nfc"]; arr = r["arrears_close"]
t("replay engine == fixed fin_credit.step (50 random 12-year paths)", ok)
# Session duplicate commit
S = Session(dict(p), dict(st0)); S.s["other_loans"] = 0.0; S.trial(2030, x); S.commit()
try: S.trial(2030, x); t("fixed Session rejects duplicate year", False)
except RuntimeError: t("fixed Session rejects duplicate year", True)
# liquidity floor retained (Work fix): after creation, liquidity >= floor
oo, _ = step(dict(x, demand_nfc=50), dict(k_min=.05, liq_min=.15, leak=.05), st0)
t("Work fix kept: liquidity floor holds after creation", oo["liquidity_ratio"] >= 0.15 - 1e-9 and near(oo["approved_total"], 25.0))
# Work fix: overdue principal capped within outstanding
st3 = dict(st0); st3.update(loans_nfc=10, inc_nfc=10, arrears_nfc=10, other_loans=0.0)
oo, _ = step(dict(x, demand_nfc=0), p, st3)
t("Work fix kept: arrears==outstanding, no new arrears", near(oo["arrears_close"], 10) and near(oo["new_arrears"], 0))
with open(Path(sys.argv[2]) / "Test_Results.csv", "w", newline="") as h:
    w = csv.writer(h); w.writerow(["test", "result", "detail"]); w.writerows(res)
json.dump(V, open(Path(sys.argv[3]) / "Hand_Vectors.json", "w"), indent=1, default=float)
print("tests", len(res), "PASS", sum(r[1] == "PASS" for r in res), "FAIL", sum(r[1] == "FAIL" for r in res))
sys.exit(1 if any(r[1] == "FAIL" for r in res) else 0)
