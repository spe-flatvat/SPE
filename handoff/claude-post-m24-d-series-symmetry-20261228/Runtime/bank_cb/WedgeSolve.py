"""Separate the settlement wedge from the existing annual trial equations."""
import math
import os

import numpy as np
from scipy.optimize import least_squares


def solve(evaluate, seed, upper, tol, record, *, trial_seed=None, initial_wedge=None):
    """Use only converged inner evaluations as bracket endpoints."""
    unit = np.maximum(1., np.abs(seed))
    best = np.asarray(seed, dtype=float)

    def inner(wedge):
        nonlocal best
        def residual(values):
            trial = evaluate(values.tolist(), wedge)
            record(trial, wedge, "INNER")
            return trial["errors"]

        result = least_squares(residual, best, x_scale=unit, max_nfev=40,
                               ftol=1e-12, xtol=1e-12, gtol=1e-12)
        trial = evaluate(result.x.tolist(), wedge)
        record(trial, wedge, "ENDPOINT")
        if max(map(abs, trial["errors"])) > tol:
            return None
        best = result.x
        return trial["losses"]["domestic_orders"] - wedge

    def probe(wedge):
        try:
            return inner(wedge)
        except KeyError as error:
            if "SS item without scheme rule" not in str(error):
                raise
            print(f"REJECTED W={wedge:.12g}: {error}",flush=True)
            return None

    lo, hi = 0., upper
    left = probe(lo)
    # M24ar (default OFF): SPE_WEDGE_SOLVER=ENDPOINT accepts the lower endpoint when it already meets the same
    # tolerance.  Without it the search halves the bracket toward that root some 36 times.  Equation, bracket,
    # inner solve, tolerance and the 50-step limit are unchanged.
    method = os.getenv("SPE_WEDGE_SOLVER", "")
    if method not in ("", "ENDPOINT"):
        raise ValueError("SPE_WEDGE_SOLVER must be ENDPOINT or unset")
    if method and left is not None and abs(left) <= tol:
        return best.tolist(), lo
    right = probe(hi)
    if right is None and left is not None:
        endpoints = ((min(upper,8.),min(upper,16.),min(upper,32.)) if initial_wedge is None else
                     sorted({upper*f for f in (.01,.05,.15,.5)} | {min(upper,initial_wedge)}))
        for candidate in endpoints:
            right=probe(candidate)
            if right is not None and left*right<=0.:
                hi=candidate
                break
        else:
            right=None
    if left is not None and right is not None and left * right <= 0.:
        for _ in range(50):
            wedge = (lo + hi)/2
            value = probe(wedge)
            if value is None:
                break
            if abs(value) <= tol:
                return best.tolist(), wedge
            if value * left > 0.:
                lo, left = wedge, value
            else:
                hi = wedge

    # Fall back to the full system from two predeclared seeds. The caller
    # still applies the original residual, price and cash acceptance checks.
    def residual(values):
        wedge = values[-1]
        trial = evaluate(values[:-1].tolist(), wedge)
        record(trial, wedge, "JOINT")
        return [*trial["errors"], trial["losses"]["domestic_orders"] - wedge,
                trial["expenditure"] - trial["real"] * trial["d"]]

    closest = None
    starts = ((np.r_[best, min(upper, 8.)], np.r_[seed, min(upper, 2.)]) if initial_wedge is None else
              (np.r_[seed,min(upper,initial_wedge)],np.r_[trial_seed,0.],np.r_[best,upper*.01]))
    for start in starts:
        try:
            result = least_squares(residual, start, x_scale=np.maximum(1., np.abs(start)),
                               max_nfev=75, ftol=1e-12, xtol=1e-12, gtol=1e-12,
                               bounds=(np.r_[np.full(len(seed),-np.inf),0.],
                                       np.r_[np.full(len(seed),np.inf),upper]))
        except KeyError as exception:
            if "SS item without scheme rule" not in str(exception):
                raise
            print(f"REJECTED joint start W={start[-1]:.12g}: {exception}",flush=True)
            continue
        error = max(map(abs,result.fun))
        if closest is None or error < closest[0]:
            closest = error, result.x
        if error <= tol:
            break
    if closest is None:
        return best.tolist(),min(upper,8.)
    return closest[1][:-1].tolist(), float(closest[1][-1])
