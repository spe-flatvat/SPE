"""Corporate cash plan, contract repayment and export-settlement pure functions. Default OFF; no input mutated; None = unidentified (never zero-filled)."""
TOL = 1e-9

def reconcile_funds(deposit_at_eval, add_back_principal, excluded_gross_draw):
    """R2 repayment funds = deposit at evaluation + principal add-back - gross loan draw (Work definition). None if any input None."""
    if None in (deposit_at_eval, add_back_principal, excluded_gross_draw): return None
    return deposit_at_eval + add_back_principal - excluded_gross_draw

def floor_identity(deposit_at_eval, excluded_gross_draw, tol=1e-6):
    """True when deposit_at_eval - draw ~ 0: the year-end deposit is exactly the loan draw, so funds == principal paid by construction (no extra information)."""
    return abs(deposit_at_eval - excluded_gross_draw) <= tol

def deposit_bridge(opening, cash_net, repayment_net, financing_net):
    """closing = opening + cash_net + repayment_net + financing_net (identity in Work ledger columns)."""
    return opening + cash_net + repayment_net + financing_net

def expected_operating_cash(rule, prev_cash=None, prev_receipts=None, prev_disb=None, expected_output=None, prev_output=None):
    """Ex-ante candidates using only prior-year realised values and the expected output.
    PERSIST: previous operating cash. SCALE_BOTH (assumption A1): previous receipts and disbursements each scaled by expected/previous output."""
    if rule == "PERSIST": return prev_cash
    if rule == "SCALE_BOTH":
        if None in (prev_receipts, prev_disb, expected_output, prev_output): return None
        if prev_output <= 0: raise ValueError("previous output must be positive")
        k = expected_output / prev_output
        return prev_receipts * k - prev_disb * k
    raise ValueError("unknown rule " + str(rule))

def apply_payment(instalments, funds, order):
    """instalments: list of (due_year, amount_due) unpaid claims (overdue included). Pays strictly from funds, never above amount due, no deferral/refinancing.
    order: OLDEST_FIRST | NEWEST_FIRST | PRO_RATA. Returns (paid_list, unpaid_list, leftover)."""
    if funds is None or funds < 0: raise ValueError("invalid funds")
    for y, a in instalments:
        if a < 0: raise ValueError("negative amount")
    idx = list(range(len(instalments)))
    if order == "OLDEST_FIRST": idx.sort(key=lambda i: (instalments[i][0], i))
    elif order == "NEWEST_FIRST": idx.sort(key=lambda i: (-instalments[i][0], i))
    elif order != "PRO_RATA": raise ValueError("unknown order " + str(order))
    paid = [0.0] * len(instalments); left = funds
    if order == "PRO_RATA":
        tot = sum(a for _, a in instalments)
        if tot > 0:
            f = min(1.0, funds / tot)
            for i, (_, a) in enumerate(instalments): paid[i] = a * f
        left = funds - sum(paid)
    else:
        for i in idx:
            p = min(instalments[i][1], left); paid[i] = p; left -= p
    unpaid = [(y, a - p) for (y, a), p in zip(instalments, paid)]
    return paid, unpaid, left

def investment_plan(opening_deposit, expected_op_cash, due_total, wanted, credit_cap_open):
    """Ex-ante plan from opening information only: contracts are honoured first (no deferral); internal funds fund investment only after planned repayment; credit limited by opening cap.
    Realised same-year sales are NOT an input. None if expected operating cash is None (plan unidentified)."""
    if None in (opening_deposit, expected_op_cash, due_total, wanted, credit_cap_open): return None
    avail = max(0.0, opening_deposit + expected_op_cash)
    repay = min(due_total, avail); internal = min(wanted, max(0.0, avail - repay))
    credit = min(max(0.0, wanted - internal), max(0.0, credit_cap_open))
    return dict(planned_repay=repay, planned_shortfall=due_total - repay, planned_internal_investment=internal, planned_credit=credit, planned_investment=internal + credit, unfunded_wanted=wanted - internal - credit)

def reapprove(prior_plan, realised_funds_used, new_credit_cap_remaining, wanted):
    """Intraperiod re-review: credit already approved/used cannot be reused; only remaining cap above prior approval is available."""
    if prior_plan is None: return None
    used = realised_funds_used
    avail_cap = max(0.0, new_credit_cap_remaining - prior_plan["planned_credit"])
    extra_need = max(0.0, wanted - prior_plan["planned_investment"])
    return dict(extra_credit=min(extra_need, avail_cap), reused_funds_rejected=used)

def export_settlement(accrued, row_cash_available, offset_cap=None):
    """ROW export payment. ROW pays only from its own cash available after its other priorities (no automatic ROW funding).
    offset_cap: amount of same-counterparty, same-currency, agreed payables that may be netted; None = not identified -> no offset.
    Returns dict with accrued = paid + offset + unpaid."""
    if accrued < 0 or row_cash_available is None or row_cash_available < 0: raise ValueError("invalid input")
    paid = min(accrued, row_cash_available)
    off = 0.0 if offset_cap is None else min(accrued - paid, max(0.0, offset_cap))
    return dict(accrued=accrued, paid=paid, offset=off, unpaid=accrued - paid - off, offset_identified=offset_cap is not None)

def required_export_cash_fraction(shortfall, export_accrued):
    """Fraction of export accrual that would have to be received in cash to cover a contract shortfall (arithmetic, not a target). None if accrual <= 0."""
    if export_accrued is None or export_accrued <= 0 or shortfall is None: return None
    return max(0.0, shortfall) / export_accrued
