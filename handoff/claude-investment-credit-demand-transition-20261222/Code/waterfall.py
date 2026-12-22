"""Pure diagnostic functions for the firm internal-funds / credit / investment waterfall.  Default = existing rule, no state, no I/O.
Counterfactual modes are diagnostic only (never adopted).  No fund creation: investment <= internal + approved credit; paid + deferred = due."""

def credit_screen(demand, cap_liquidity, cap_capital, cap_borrower):
    """Mirror of fin_credit.step single-borrower screening: approved=min(demand, borrower, bank_cap) with bank_cap=min(capital, liquidity)."""
    if demand < 0 or cap_liquidity < 0 or cap_capital < 0 or cap_borrower < 0: raise ValueError("negative amount")
    a = min(demand, cap_borrower); bank_cap = min(cap_capital, cap_liquidity)
    approved = a if a <= bank_cap else bank_cap
    if approved == demand and a == demand and a <= bank_cap: return approved, "none"
    if a < demand and a <= bank_cap: return approved, "borrower"
    return approved, ("capital" if cap_capital <= cap_liquidity else "liquidity")

def waterfall(op_cash, due, funds, wanted, credit_cap, mode="EXISTING"):
    """EXISTING: principal first (paid=min(due,funds)); internal=max(0,op-paid); request=wanted-internal; approved=min(request,credit_cap).
    MAINTENANCE_FIRST (diagnostic): maintenance/replacement is funded from op cash first; principal is paid only from the remainder; unpaid principal is deferred (claim kept)."""
    if mode == "EXISTING": paid = min(due, funds)
    elif mode == "MAINTENANCE_FIRST": paid = min(due, funds, max(0., op_cash - min(wanted, op_cash)))
    else: raise ValueError(mode)
    deferred = due - paid; internal = max(0., op_cash - paid)
    request = max(0., wanted - internal); approved = min(request, max(0., credit_cap))
    investment = min(wanted, internal + approved)
    return dict(paid=paid, deferred=deferred, internal=internal, request=request, approved=approved, investment=investment, shortfall=wanted - investment)

def scan_collapse(values, ratio):
    """Indices where value[i]/value[i-1] < ratio (None or non-positive previous values skipped)."""
    return [i for i in range(1, len(values)) if values[i] is not None and values[i - 1] not in (None, 0) and values[i - 1] > 0 and values[i] / values[i - 1] < ratio]

def avail_change_split(op_prev, prin_prev, op_now, prin_now):
    """Unclipped change in (op cash - principal): op part and principal part."""
    return dict(op_part=op_now - op_prev, principal_part=-(prin_now - prin_prev), unclipped_change=(op_now - prin_now) - (op_prev - prin_prev))
