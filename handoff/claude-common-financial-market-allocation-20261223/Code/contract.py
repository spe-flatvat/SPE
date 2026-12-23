"""Common contract / funds pure functions (default OFF, never called by native). None = unidentified.
Priority orders are DIAGNOSTIC CONDITIONS, never adopted rules."""
TOL = 1e-12

def household_bid(opening_deposit, fixed_net_outlays, liquidity_floor, wish):
    """Purchase wish limited by opening deposit net of fixed outlays and a liquidity floor. A wish is not a purchase obligation."""
    if None in (opening_deposit, fixed_net_outlays, liquidity_floor, wish): return None
    if wish < 0: raise ValueError("negative wish")
    return max(0.0, min(wish, opening_deposit - fixed_net_outlays - liquidity_floor))

def reserve(available, amount):
    if available < 0 or amount < 0: raise ValueError("negative")
    r = min(available, amount); return r, available - r

def release(reserved, used):
    if used < 0 or used > reserved + TOL: raise ValueError("invalid release")
    return max(0.0, reserved - used)

def settle_priority(pool, dues, order):
    """Pay dues from a finite pool in the given order (diagnostic). Unpaid parts stay as arrears. Conservation: paid + unused = pool."""
    if pool < 0 or set(order) != set(dues) or len(order) != len(dues): raise ValueError("invalid input")
    left = pool; paid = {}; arrears = {}
    for k in order:
        p = min(left, dues[k]); paid[k] = p; arrears[k] = dues[k] - p; left -= p
    return {"paid": paid, "arrears": arrears, "unused": left}

def settle_pro_rata(pool, dues):
    if pool < 0: raise ValueError("negative pool")
    tot = sum(dues.values()); f = 1.0 if tot <= pool else (pool / tot if tot > 0 else 0.0)
    paid = {k: v * f for k, v in dues.items()}
    return {"paid": paid, "arrears": {k: dues[k] - paid[k] for k in dues}, "unused": pool - sum(paid.values())}

def carry(arrears, new_dues):
    if any(v < 0 for v in arrears.values()) or any(v < 0 for v in new_dues.values()): raise ValueError("negative")
    out = dict(arrears)
    for k, v in new_dues.items(): out[k] = out.get(k, 0.0) + v
    return out

def cohort_roll(opening, issue, principal_paid, valuation):
    if principal_paid > opening + issue + TOL: raise ValueError("redeem more than held")
    return opening + issue - principal_paid + valuation

def nfc_cash_effect(mode, amount):
    """Cash effect on the corporate sector at issuance: only cash purchase gives cash; in-kind and failed agreement give none."""
    if mode == "CASH": return amount
    if mode in ("IN_KIND", "NO_AGREEMENT"): return 0.0
    raise ValueError("unknown mode")

def idle_cash_with_credit_demand(deposit, credit_demand, tol):
    """Diagnostic flag for economic validity: corporate cash held idle at year end while credit is demanded."""
    if deposit is None or credit_demand is None: return None
    return deposit > tol and credit_demand > tol

def usable_opening_deposit(deposit, reserved, floor):
    """Candidate (not adopted): opening deposit net of reservations and a floor, non-negative."""
    if None in (deposit, reserved, floor): return None
    return max(0.0, deposit - reserved - floor)

def shortfall_ratio(case_values, reference_values):
    """Mean shortfall of case vs reference over the mean reference level (1.0 = fully switched off)."""
    if not reference_values or len(case_values) != len(reference_values): return None
    mr = sum(reference_values) / len(reference_values)
    if mr <= 0: return None
    return (mr - sum(case_values) / len(case_values)) / mr
