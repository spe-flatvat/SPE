"""ROW income / payment-capacity module. Pure, default OFF, never called by native. Units: trillion JPY.
Principle: ROW can pay only from opening deposit + CONFIRMED same-year cash receipts. Expected, accrued, estimated and unidentified items never become cash."""
from math import isfinite
ORDERS = ("CONTRACT_FIRST", "CLAIMS_FIRST", "PRO_RATA")
STATUS = ("CONFIRMED_CASH", "ACCRUED", "ESTIMATED", "UNID")

def _chk(*xs):
    for x in xs:
        if x is None or not isfinite(x) or x < 0: raise ValueError("bad amount")

def _claims(claims):
    out = []
    for y, a in claims:
        _chk(a); out.append((y, a))
    return sorted(out)

def _oldest_first(claims, pool):
    paid, unpaid = [], []
    for y, a in claims:
        p = min(a, pool); pool -= p; paid.append((y, p))
        if a - p > 0: unpaid.append((y, a - p))
    return [x for x in paid if x[1] > 0 or True], unpaid, pool

def plan_payments(opening_deposit, expected_receipts, coupon_due, redemption_due, claims):
    """Opening-time plan. Only the opening deposit is spendable; expected receipts are a memo."""
    _chk(opening_deposit, expected_receipts, coupon_due, redemption_due); cl = _claims(claims)
    pool = opening_deposit; c = min(coupon_due, pool); pool -= c; r = min(redemption_due, pool); pool -= r
    paid, _, left = _oldest_first(cl, pool)
    return dict(coupon=c, redemption=r, claims_by_year=paid, claims_paid=sum(a for _, a in paid), spendable=opening_deposit, expected_memo=expected_receipts)

def settle(opening_deposit, confirmed_receipts, coupon_due, redemption_due, claims, order):
    """In-year settlement from opening deposit + confirmed receipts only. Unpaid amounts are kept (never deleted)."""
    if order not in ORDERS: raise ValueError("unknown order")
    _chk(opening_deposit, confirmed_receipts, coupon_due, redemption_due); cl = _claims(claims); pool = opening_deposit + confirmed_receipts
    total_cl = sum(a for _, a in cl)
    if order == "CONTRACT_FIRST":
        c = min(coupon_due, pool); pool -= c; r = min(redemption_due, pool); pool -= r; paid, unpaid, pool = _oldest_first(cl, pool)
    elif order == "CLAIMS_FIRST":
        paid, unpaid, pool = _oldest_first(cl, pool); c = min(coupon_due, pool); pool -= c; r = min(redemption_due, pool); pool -= r
    else:
        tot = coupon_due + redemption_due + total_cl; f = min(1.0, pool / tot) if tot > 0 else 0.0
        c, r = coupon_due * f, redemption_due * f; paid = [(y, a * f) for y, a in cl]; unpaid = [(y, a - a * f) for y, a in cl if a - a * f > 0]; pool = pool - (c + r + sum(a for _, a in paid))
    return dict(coupon_paid=c, redemption_paid=r, claims_paid_by_year=paid, claims_total_paid=sum(a for _, a in paid), claims_unpaid_by_year=unpaid,
                coupon_unpaid=coupon_due - c, redemption_unpaid=redemption_due - r, closing_deposit=max(0.0, pool) if pool > -1e-12 else pool)

def carry(coupon_unpaid, redemption_unpaid, coupon_next, redemption_next):
    _chk(coupon_unpaid, redemption_unpaid, coupon_next, redemption_next)
    return dict(coupon_due=coupon_unpaid + coupon_next, redemption_due=redemption_unpaid + redemption_next)

def income_account(items):
    """items: name -> (value|None, status). Only CONFIRMED_CASH is spendable. UNID must carry no value."""
    spend = acc = est = 0.0; unid = []
    for k in sorted(items):
        v, s = items[k]
        if s not in STATUS: raise ValueError("bad status")
        if s == "UNID":
            if v is not None: raise ValueError("unidentified item must have no value")
            unid.append(k); continue
        _chk(v)
        if s == "CONFIRMED_CASH": spend += v
        elif s == "ACCRUED": acc += v
        else: est += v
    return dict(spendable_cash=spend, accrued_memo=acc, estimated_memo=est, unidentified=unid)

class DemandRegistry:
    """Rejects a second demand with an id already used (e.g. existing import demand of the domestic sectors)."""
    def __init__(self, existing): self.ids = set(existing); self.amounts = {}
    def add(self, ident, amount):
        _chk(amount)
        if ident in self.ids: raise ValueError("duplicate demand id")
        self.ids.add(ident); self.amounts[ident] = amount; return amount
    def total(self): return sum(self.amounts.values())

def sell_eligible(holdings, requested, buyer_cash):
    _chk(holdings, requested, buyer_cash); return min(holdings, requested, buyer_cash)

def exchange_cash(face): _chk(face); return 0.0   # in-kind claim exchange creates no cash

def issue(limit, need, buyer_funds):
    """Independent request (min(need, limit)) executed only against buyer funds."""
    _chk(limit, need, buyer_funds); return min(limit, need, buyer_funds)

def bop_residual(ca, ka, fa):
    return dict(residual=ca + ka + fa, auto_funding=0.0)   # CA+KA+FA residual is reported, never funded

def close_deposit(opening, receipts, paid, issue_cash):
    _chk(opening, receipts, paid, issue_cash); c = opening + receipts + issue_cash - paid
    if c < -1e-12: raise ValueError("negative closing deposit")
    return c

def haircut(pool, h):
    _chk(pool)
    if not (0.0 <= h <= 1.0): raise ValueError("haircut range")
    return dict(pool=pool * (1.0 - h), label="ARTIFICIAL_SENSITIVITY_NOT_OBSERVED")
