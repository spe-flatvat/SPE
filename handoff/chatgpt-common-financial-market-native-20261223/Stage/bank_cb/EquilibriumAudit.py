"""Diagnostic solver configuration and ex-ante comparison criteria."""
import math

TOL_BRANCH = 1e-7  # model currency units (trillion JPY)
TOL_SEPARATION = 1e-6  # max absolute component in native units
TOL_MAP = 1e-8


def project(raw, due):
    if not math.isfinite(raw) or not math.isfinite(due) or due < 0:
        raise ValueError((raw,due))
    return min(max(0.,raw),due)


def regime(due, paid, funds, demand, approved, free_cap, wanted, real, capacity):
    p = "DUE" if abs(due-paid)<=TOL_BRANCH else ("FUNDS" if abs(funds-paid)<=TOL_BRANCH else "OTHER")
    bank = "NO_DEMAND" if demand<=TOL_BRANCH else (
        "LIQUIDITY" if approved<demand-TOL_BRANCH and abs(approved-free_cap)<=TOL_BRANCH
        else "OTHER_LIMIT" if approved<demand-TOL_BRANCH else "FULL")
    output = "CAPACITY" if abs(real-capacity)<=TOL_BRANCH else "DEMAND"
    return f"{p}|{bank}|{output}"
