import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
# hand vectors fixed before the first run
T = []
def t(name, got, want, tol=1e-9): T.append((name, abs(got - want) <= tol, got, want))
t("cagr 100->121 in 2y", cagr(100, 121, 2), 0.10)
t("implied dep K0=1000, I=100, K1=1040", implied_dep(1000, 100, 1040), 60)
t("accrual saving rate 100,90", accrual_saving_rate(100, 90), 0.10)
t("rel_diff 200->210", rel_diff(200, 210), 0.05)
t("share 25/200", share(25, 200), 0.125)
t("cum last", cum([1, 2, float('nan'), 3])[-1], 6.0)
T.append(("first_year pred", first_year([2026, 2027, 2028], [5, -1, -2], lambda v: v < 0) == 2027, 2027, 2027))
T.append(("first_divergence tol", first_divergence([1, 2, 3], [0, 0, 0], [0, 1e-9, 0.5], 1e-6) == 3, 3, 3))
T.append(("first_year none", first_year([1, 2], [1, 2], lambda v: v < 0) is None, None, None))
ok = sum(x[1] for x in T)
for x in T: print("PASS" if x[1] else "FAIL", x[0], x[2], x[3])
print(f"{ok}/{len(T)}"); sys.exit(0 if ok == len(T) else 1)
