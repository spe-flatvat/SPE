"""Convergence / multiplicity / kink diagnostics for the annual fixed-point system. Pure, default OFF, never called by native.
These functions evaluate and classify; they never alter the economic map, tolerance, credit or any coefficient."""
from math import isfinite, log, ceil, inf
import numpy as np

def residual_stats(v):
    if any(not isfinite(x) for x in v): raise ValueError("nonfinite")
    if not v: return dict(max_abs=0.0, argmax=None, l2=0.0)
    a = [abs(x) for x in v]; k = max(range(len(a)), key=lambda i: a[i])
    return dict(max_abs=a[k], argmax=k, l2=sum(x * x for x in v) ** 0.5)

def components_above(v, tol): return [i for i, x in enumerate(v) if abs(x) > tol]

def projected_iterations(norms, tol):
    """Additional iterations still needed if the last observed contraction ratio persisted; None when the norm does not shrink."""
    last = norms[-1]
    if last <= tol: return 0
    if len(norms) < 2 or norms[-2] <= 0: return None
    ratio = last / norms[-2]
    if not (0 < ratio < 1): return None
    return ceil(log(tol / last) / log(ratio))

def classify_history(vectors, tol, rel_stationary=1e-6, max_period=10, cycle_rel=1e-9):
    """Label an iteration history of residual vectors: CONVERGED, STALLED_AT_NONZERO (largest component stationary), CYCLE (period p), SLOW_MONOTONE, DIVERGING, IRREGULAR."""
    if not vectors: raise ValueError("empty history")
    last = vectors[-1]; norms = [max(abs(x) for x in v) for v in vectors]
    out = dict(label=None, period=None, projected=None, stationary_max_component=None, last_max=norms[-1], above_tol=components_above(last, tol))
    if norms[-1] <= tol: out["label"] = "CONVERGED"; return out
    k = max(range(len(last)), key=lambda i: abs(last[i])); first = vectors[0]
    stat = abs(last[k] - first[k]) <= rel_stationary * abs(last[k]); out["stationary_max_component"] = stat
    if len(vectors) >= 2 * 2:
        for p in range(1, max_period + 1):
            if len(vectors) < 2 * p + 1: break
            if all(abs(vectors[-1 - j][c] - vectors[-1 - j - p][c]) <= cycle_rel * max(abs(vectors[-1 - j][c]), 1e-300) for j in range(p) for c in range(len(last))) and p > 1 and not stat:
                out["label"] = "CYCLE"; out["period"] = p; return out
    if stat: out["label"] = "STALLED_AT_NONZERO"; return out
    out["projected"] = projected_iterations(norms, tol)
    if len(norms) >= 2 and norms[-1] > norms[-2] and norms[-1] > norms[0]: out["label"] = "DIVERGING"
    elif all(norms[i + 1] <= norms[i] for i in range(len(norms) - 1)): out["label"] = "SLOW_MONOTONE"
    else: out["label"] = "IRREGULAR"
    return out

def projected_scalar_history(target, lo, hi, omega, n):
    """Residual history of x <- clip(x + omega*(target - x), lo, hi) started at lo: a projected iteration whose residual is measured against the unprojected target."""
    x = lo; out = []
    for _ in range(n):
        out.append(target - x); x = min(hi, max(lo, x + omega * (target - x)))
    out.append(target - x); return out

def conserved_sum(states, idx):
    """Spread of the sum of selected variables across converged branches versus the largest spread of any single selected variable."""
    if any(i < 0 or i >= len(states[0]) for i in idx): raise ValueError("bad index")
    sums = [sum(row[i] for i in idx) for row in states]
    comp = [max(row[i] for row in states) - min(row[i] for row in states) for i in idx]
    ss = max(sums) - min(sums); mc = max(comp)
    return dict(sum_spread=ss, max_component_spread=mc, ratio=(ss / mc if mc > 0 else None))

def split_solutions(F, D, I):
    """All (p, i) with p=min(D,max(0,F-i)), i=min(I,max(0,F-p)): returns (p_lo, p_hi, unique)."""
    if min(F, D, I) < 0: raise ValueError("negative")
    if D + I <= F: return (D, D, True)
    lo = max(0.0, F - I); hi = min(D, F); return (lo, hi, lo == hi)

def split_contract_first(F, D, I): p = min(D, F); return (p, min(I, F - p))
def split_investment_first(F, D, I): i = min(I, F); return (min(D, F - i), i)

def split_iterate(F, D, I, p0, i0, omega, n):
    if not (0 < omega <= 1): raise ValueError("omega outside (0,1]")
    p, i = p0, i0; out = []
    for _ in range(n):
        gp = min(D, max(0.0, F - i)); gi = min(I, max(0.0, F - p)); p, i = p + omega * (gp - p), i + omega * (gi - i); out.append((p, i))
    return out

def jacobian_fd(f, x, h):
    cols = []
    for j in range(len(x)):
        a = list(x); b = list(x); a[j] += h; b[j] -= h; fa, fb = f(a), f(b); cols.append([(u - v) / (2 * h) for u, v in zip(fa, fb)])
    return [[cols[j][i] for j in range(len(x))] for i in range(len(cols[0]))]

def singular_values(J): return [float(v) for v in np.linalg.svd(np.array(J, dtype=float), compute_uv=False)]
def condition_number(J):
    s = singular_values(J)
    return inf if s[-1] <= 1e-12 * s[0] else s[0] / s[-1]
def null_direction(J):
    _, _, vt = np.linalg.svd(np.array(J, dtype=float)); return [float(v) for v in vt[-1]]
def kink_gap(f, x, h):
    """Largest difference between forward and backward one-sided Jacobian entries (non-smooth point indicator)."""
    gap = 0.0; f0 = f(list(x))
    for j in range(len(x)):
        a = list(x); b = list(x); a[j] += h; b[j] -= h; fa, fb = f(a), f(b)
        for u, v, w in zip(fa, fb, f0): gap = max(gap, abs((u - w) / h - (w - v) / h))
    return gap

def cash_identity_gap(opening, operating_cash, credit, principal, investment, closing):
    """opening + operating cash + credit - principal - investment - closing (0 when the cash account closes)."""
    return opening + operating_cash + credit - principal - investment - closing

def accept_candidate(residuals, tol, same_branch):
    """A numerical candidate is acceptable only under the ORIGINAL tolerance and on the original branch."""
    return bool(same_branch) and all(abs(r) <= tol for r in residuals)

def drift_velocity(series, rel=1e-3):
    """Mean per-iteration change and whether it is constant (|second difference| <= rel*|velocity|): a creeping neutral mode, not a contraction."""
    if len(series) < 3: return ((series[-1] - series[0]) / max(len(series) - 1, 1) if len(series) > 1 else 0.0, False)
    d = [series[i + 1] - series[i] for i in range(len(series) - 1)]; v = sum(d) / len(d)
    if v == 0: return (0.0, False)
    return (v, max(abs(d[i + 1] - d[i]) for i in range(len(d) - 1)) <= rel * abs(v))

def chatter_stats(series):
    """(mean |step|, relative spread of |step|, number of sign changes of the step, net change). Constant |step| with switching sign = chattering at a discontinuity, not contraction."""
    if len(series) < 3: return None
    d = [series[i + 1] - series[i] for i in range(len(series) - 1)]; a = [abs(x) for x in d]; m = sum(a) / len(a)
    sg = [1 if x > 0 else -1 for x in d if x != 0]
    return (m, (max(a) - min(a)) / m if m > 0 else 0.0, sum(1 for i in range(len(sg) - 1) if sg[i] != sg[i + 1]), series[-1] - series[0])
