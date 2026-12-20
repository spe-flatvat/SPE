"""Small pure functions used by analyze.py (independent code)."""
import math
def cagr(a, b, n): return (b / a) ** (1.0 / n) - 1.0
def first_year(years, vals, pred):
    for y, v in zip(years, vals):
        if v == v and pred(v): return y
    return None
def implied_dep(k_prev, inv, k_close): return k_prev + inv - k_close
def accrual_saving_rate(disp, cons): return (disp - cons) / disp
def rel_diff(a, b): return (b - a) / a if a else float("nan")
def share(part, whole): return part / whole if whole else float("nan")
def cum(vals):
    s = 0.0; out = []
    for v in vals:
        s += v if v == v else 0.0; out.append(s)
    return out
def first_divergence(years, a, b, tol):
    for y, x, z in zip(years, a, b):
        if abs(x - z) > tol: return y
    return None
