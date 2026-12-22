"""Local numerical polishing of the same fixed-point residual, with no GDP objective."""
import numpy as np
from scipy.optimize import root


def polish(evaluate, guess, tolerance, cash_delivery):
    """Return the existing guess unless local polishing passes the original residual gate."""
    start = np.asarray(guess, dtype=float)
    branch = []

    def residual(vector):
        values = vector.tolist()
        trial = evaluate(values[:-1], values[-1]) if cash_delivery else evaluate(values, 0.)
        errors = list(trial["errors"])
        if cash_delivery:
            errors.append(trial["losses"]["domestic_orders"] - values[-1])
        branch[:] = [trial["latent"]/trial["d"] >= trial["capacity"]]
        return np.asarray(errors, dtype=float)

    before = residual(start)
    initial_branch = branch[0]
    if max(abs(before)) <= tolerance:
        return guess
    try:
        candidate = root(residual, start, method="hybr",
                         options={"factor": 0.1, "maxfev": 160})
        after = residual(candidate.x)
    except (ValueError, AssertionError, FloatingPointError, RuntimeError):
        return guess
    if (np.isfinite(after).all() and max(abs(after)) <= tolerance
            and branch[0] == initial_branch):
        return candidate.x.tolist()
    return guess
