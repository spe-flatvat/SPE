"""Pure diagnostic functions (trillion JPY).  They compute static decompositions of fixed outputs; they do not claim causality."""
import math
def isnum(x): return not (x is None or (isinstance(x, float) and math.isnan(x)))
def diff_series(a, b): return {y: a[y] - b[y] for y in a if y in b and isnum(a[y]) and isnum(b[y])}
def cumulative(s, years=None):
    t = 0.0; out = {}
    for y in sorted(s):
        if years is None or y in years: t += s[y]; out[y] = t
    return out
def first_year(diff, tol):
    for y in sorted(diff):
        if abs(diff[y]) > tol: return y
    return None
def factorial_2x2(c1e0, c1e1, c2e0, c2e1):
    """C (row factor) x E (column factor).  Returns effects on one outcome:
    main_E_at_C1 = c1e1-c1e0, main_E_at_C2 = c2e1-c2e0, main_C_at_E0 = c1e0-c2e0, main_C_at_E1 = c1e1-c2e1,
    interaction = (c1e1-c1e0)-(c2e1-c2e0) (= main_C_at_E1 - main_C_at_E0)."""
    return dict(E_at_C1=c1e1 - c1e0, E_at_C2=c2e1 - c2e0, C_at_E0=c1e0 - c2e0, C_at_E1=c1e1 - c2e1, interaction=(c1e1 - c1e0) - (c2e1 - c2e0))
def switch_years(s, thr):
    """Years where the year-on-year change of a series exceeds thr in absolute value."""
    ys = sorted(s); return [y for a, y in zip(ys, ys[1:]) if abs(s[y] - s[a]) > thr]
def mass_balance(open_, acquired, recovered, valuation=0.0, writeoff=0.0):
    return open_ + acquired - recovered + valuation - writeoff
def share(part, whole): return part / whole if whole else float("nan")
def window_sum(s, y0, y1): return sum(v for y, v in s.items() if y0 <= y <= y1)
