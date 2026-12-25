"""M24l: export trade-credit limit, current/old settlement order and ROW-bond start year.
Every switch is default OFF.  Diagnostic assumptions, not estimates.

SPE_EXPORT_CREDIT_YEARS  "" (current engine: export invoices to ROW are booked without any credit limit)
                         k>0: a new delivery is made only within a credit line of k years of the current export order,
                         measured on the claims the exporter still holds at the start of the year:
                         delivery = min(order, max(0, k*order - claims held by NFC at the start of the year)).
                         Claims are never written down; k is not observed.
SPE_ROW_ALLOC            "" (current engine: ROW pays coupon, redemption, then OLD claims oldest first, then current items)
                         "CURRENT_FIRST": coupon, redemption, current items, then old claims oldest first.
                         Total eligible cash is the same; no money is added and no claim is cancelled.
"""
import math
import os


def credit_years():
    v = os.getenv("SPE_EXPORT_CREDIT_YEARS", "")
    if not v:
        return None
    k = float(v)
    if not math.isfinite(k) or k <= 0.0:
        raise ValueError("SPE_EXPORT_CREDIT_YEARS must be a positive number")
    return k


def alloc():
    v = os.getenv("SPE_ROW_ALLOC", "")
    if v not in ("", "CURRENT_FIRST"):
        raise ValueError("SPE_ROW_ALLOC must be CURRENT_FIRST or unset")
    return v


def exposure(state):
    """Uncollected ROW export claims still held by the exporter (NFC) in an accepted cash state."""
    total = math.fsum(x["out"] for x in state["arrears"] if (x["payer"], x["payee"], x["item"]) == ("ROW", "NFC", "exports"))
    sold = math.fsum(x["balance"] for x in state.get("external_assignments", ()) if x["item"] == "exports" and x["owner"] != "NFC")
    return max(0.0, total - sold)


def credit_limited(order, open_claims, k=None):
    k = credit_years() if k is None else k
    return min(order, max(0.0, k * order - open_claims))


def current_first(pool, coupon, principal, current_totals, current_keys, old_dues, settle_by_priority):
    """ROW pool: contract coupon and redemption, then current items in the existing order, then old claims oldest first."""
    c = min(coupon, pool); pool -= c
    r = min(principal, pool); pool -= r
    current = settle_by_priority(pool, current_totals, current_keys)
    pool = max(0.0, pool - math.fsum(current.values()))
    old = []
    for key, due in old_dues:
        paid = min(due, pool); pool -= paid
        old.append((key, paid))
    return c, r, current, old
