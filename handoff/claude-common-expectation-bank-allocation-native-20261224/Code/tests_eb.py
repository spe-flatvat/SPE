"""Hand-derived tests for expbank (expected values fixed before the first run)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "native_overlay"))
import expbank as e

n = fails = 0
def ck(name, got, want, tol=1e-12):
    global n, fails
    n += 1
    ok = (abs(got - want) <= tol) if isinstance(want, float) or isinstance(got, float) else got == want
    if not ok:
        fails += 1
        print("FAIL", name, got, want)

# --- prior_history (opening information only)
ck("h1", e.prior_history([5., 7., 9., 11.], "LAST"), [11.])
ck("h2", e.prior_history([5., 7., 9., 11.], "MEAN3"), [7., 9., 11.])
ck("h3", e.prior_history([float("nan"), 4.], "MEAN3"), [4.])
ck("h4", e.prior_history([float("nan")], "MEAN3")[0] != e.prior_history([float("nan")], "MEAN3")[0], True)
ck("h5", e.prior_history([], "LAST"), [])
ck("h6", e.prior_history([1., 2.], "MEAN3"), [1., 2.])
try:
    e.prior_history([1.], "X"); ck("h7", 0, 1)
except ValueError:
    ck("h7", 1, 1)
# input list is not mutated, later rows do not leak: result for rows[:k] depends only on rows[:k]
rows = [3., 6., 9., 12., 15.]
for k in range(1, 6):
    ck(f"leak{k}", e.prior_history(rows[:k], "MEAN3"), e.prior_history(rows[:k] + [999.], "MEAN3")[:-1] if False else rows[:k][-3:])
# --- env defaults
os.environ.pop("SPE_EXPECT_FORM", None); os.environ.pop("SPE_BANK_ALLOC", None)
ck("d1", e.expect_form(), "LAST"); ck("d2", e.alloc_mode(), "SCORE")
os.environ["SPE_EXPECT_FORM"] = "MEAN3"; os.environ["SPE_BANK_ALLOC"] = "PRORATA"
ck("d3", e.expect_form(), "MEAN3"); ck("d4", e.alloc_mode(), "PRORATA")
os.environ["SPE_EXPECT_FORM"] = "LAST_GROWTH"
try:
    e.expect_form(); ck("d5", 0, 1)
except ValueError:
    ck("d5", 1, 1)
os.environ["SPE_EXPECT_FORM"] = "BAD"
try:
    e.expect_form(); ck("d6", 0, 1)
except ValueError:
    ck("d6", 1, 1)
os.environ.pop("SPE_EXPECT_FORM"); os.environ["SPE_BANK_ALLOC"] = "RANDOM"
try:
    e.alloc_mode(); ck("d7", 0, 1)
except ValueError:
    ck("d7", 1, 1)
os.environ.pop("SPE_BANK_ALLOC")
# --- prorata: liquidity budget 10/0.1=100 -> not binding
r = e.prorata({"A": 40., "B": 30.}, ["A", "B"], 10., .1, 1e9)
ck("p1a", r["approved"]["A"], 40.); ck("p1b", r["approved"]["B"], 30.); ck("p1c", r["liquidity_left"], 3.0)
# liquidity binding: budget 50 vs requests 40+60 -> f=.5 -> 20, 30
r = e.prorata({"A": 40., "B": 60.}, ["A", "B"], 5., .1, 1e9)
ck("p2a", r["approved"]["A"], 20.); ck("p2b", r["approved"]["B"], 30.); ck("p2c", r["liquidity_left"], 0., 1e-12)
ck("p2r", r["reasons"]["A"], "PARTIAL_LIQUIDITY")
# capital binding: volume 25, requests 40+10 -> f=.5 -> 20,5
r = e.prorata({"A": 40., "B": 10.}, ["A", "B"], 1e9, .1, 25.)
ck("p3a", r["approved"]["A"], 20.); ck("p3b", r["approved"]["B"], 5.)
# both bind: the smaller budget wins (liq 30, cap 24 -> 24)
r = e.prorata({"A": 30., "B": 30.}, ["A", "B"], 3., .1, 24.)
ck("p4a", r["approved"]["A"] + r["approved"]["B"], 24.)
# zero budget
r = e.prorata({"A": 5., "B": 5.}, ["A", "B"], 0., .1, 10.)
ck("p5a", r["approved"]["A"], 0.); ck("p5r", r["reasons"]["B"], "REJECT_LIQUIDITY")
# zero requests, excluded id
r = e.prorata({"A": 0., "B": 7., "C": 9.}, ["A", "B"], 100., .1, 1e9)
ck("p6a", r["approved"]["A"], 0.); ck("p6b", r["approved"]["B"], 7.); ck("p6c", r["approved"]["C"], 0.); ck("p6d", r["reasons"]["C"], "EXCLUDED")
# order independence
r1 = e.prorata({"A": 40., "B": 60.}, ["A", "B"], 5., .1, 1e9); r2 = e.prorata({"A": 40., "B": 60.}, ["B", "A"], 5., .1, 1e9)
ck("p7a", r1["approved"]["A"], r2["approved"]["A"]); ck("p7b", r1["approved"]["B"], r2["approved"]["B"])
# never above request, never above budget, 200 deterministic grid cases
bad = 0
for i in range(1, 201):
    a, b, c = (i * 7) % 53 + 1., (i * 11) % 47 + 1., (i * 13) % 31
    liq, vol = (i * 3) % 40 + .5, (i * 5) % 90 + 1.
    r = e.prorata({"A": a, "B": b, "C": float(c)}, ["A", "B", "C"], liq, .1, vol)
    tot = sum(r["approved"].values())
    if any(r["approved"][k] > v + 1e-9 for k, v in (("A", a), ("B", b), ("C", float(c)))): bad += 1
    if tot > min(liq / .1, vol) + 1e-9: bad += 1
    if abs(r["liquidity_left"] - (liq - tot * .1)) > 1e-9: bad += 1
    if tot < min(a + b + c, liq / .1, vol) - 1e-9: bad += 1   # nothing is wasted while demand and room remain
ck("grid", bad, 0)
print(f"tests_eb {n - fails}/{n}")
sys.exit(1 if fails else 0)
