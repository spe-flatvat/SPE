"""Pure diagnostics for annual damped fixed-point solves. No state mutation of trial inputs. None = unidentified."""
import copy, math

def picard(T, x0, damping=0.35, tol=1e-8, maxit=400, seed_scale=None):
    """x <- x + damping*(T(x)-x). T must not mutate its argument (checked). Returns dict(x, iters, residual, converged, history)."""
    x = list(x0)
    if seed_scale is not None: x[0] *= seed_scale
    hist = []
    for i in range(1, maxit + 1):
        before = copy.deepcopy(x); t = list(T(x))
        if x != before: raise RuntimeError("T mutated its input (trial state not isolated)")
        if len(t) != len(x): raise ValueError("dimension mismatch")
        e = [a - b for a, b in zip(t, x)]; r = max(abs(v) for v in e); hist.append(r)
        if r <= tol: return dict(x=x, iters=i, residual=r, converged=True, history=hist)
        x = [a + damping * b for a, b in zip(x, e)]
    return dict(x=x, iters=maxit, residual=hist[-1], converged=False, history=hist)

def tail_rate(res, k=10):
    """Median successive residual ratio over the last k steps; None if fewer than 2 positive residuals."""
    r = [v for v in res[-(k + 1):] if v > 0]
    q = sorted(b / a for a, b in zip(r, r[1:]))
    return None if not q else q[len(q) // 2]

def distance_bound(residual, rate):
    """Contraction bound |x-x*| <= residual*rate/(1-rate) (valid only for a linear-rate contraction, rate<1). None if not applicable."""
    if rate is None or not (0 <= rate < 1): return None
    return residual * rate / (1 - rate)

def classify_solutions(sols, tol_branch, labels):
    """sols: name->vector, labels: name->tuple of active-set flags. Pairwise relation:
    DISTINCT_BRANCH if labels differ; SAME_BRANCH_APPROX if labels equal and 0<max|diff|<=tol_branch; SAME_BRANCH_TOL_SEPARATED if labels equal and max|diff|>tol_branch (flat/ill-conditioned direction); IDENTICAL if diff==0."""
    out = {}; names = sorted(sols)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = max(abs(u - v) for u, v in zip(sols[a], sols[b]))
            if labels[a] != labels[b]: rel = "DISTINCT_BRANCH"
            elif d == 0: rel = "IDENTICAL"
            elif d <= tol_branch: rel = "SAME_BRANCH_APPROX"
            else: rel = "SAME_BRANCH_TOL_SEPARATED"
            out[(a, b)] = (rel, d)
    return out

def active_flags(principal_paid, due, liquidity_cap, investment, eps=1e-6, liq_eps=1e-2):
    """(principal_funds_binding, liquidity_clipped, investment_zero). None inputs -> None flag."""
    pb = None if principal_paid is None or due is None else principal_paid < due - eps
    lc = None if liquidity_cap is None else liquidity_cap < liq_eps
    iz = None if investment is None else investment < liq_eps
    return (pb, lc, iz)

def regime_switches(flags):
    """Indices where the flag tuple changes between consecutive iterations (None compared as value)."""
    return [i for i in range(1, len(flags)) if flags[i] != flags[i - 1]]

def infeasible_control(guess_value, lo, hi):
    """True if a control component lies outside its feasible interval [lo,hi] (guess space is unclipped)."""
    return guess_value < lo or guess_value > hi
