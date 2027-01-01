"""Pure functions: cash settlement, finite contract-based trade credit, unfulfilled orders, old-debt collection.
No state is mutated; callers hold the Session (trial/commit/discard) and pass opening values in.
Accounting rules: order -> approval -> actual delivery -> cash/credit settlement -> receivable/payable.
Undelivered orders are NOT realised consumption/investment/GDP/tax base. Credit-financed deliveries are recognised once (accrual).
Old-debt recovery is a financial settlement, never new production or income. No deposit creation, automatic loan,
unconditional unpaid, debt cancellation or residual plug exists in this module."""
from dataclasses import dataclass
from math import fsum

CREDIT_STATUSES = ("CONTRACT", "DIAGNOSTIC")   # anything else (e.g. UNIDENTIFIED) never creates credit

@dataclass(frozen=True)
class Terms:
    status: str = "UNIDENTIFIED"      # CONTRACT (observed/contractual), DIAGNOSTIC (assumed value), UNIDENTIFIED
    seller_consents: bool = False
    risk_ok: bool = False
    credit_limit: float = 0.0         # approved limit for this buyer-seller-trade type (same unit as order)
    open_credit: float = 0.0          # outstanding credit already drawn under that limit
    sector_class: str = "PRIVATE"     # PRIVATE | PUBLIC (government, social security, ROW): private terms are not applied mechanically
    due_years: int = 1

def _chk(*v):
    for x in v:
        if x != x or x < 0: raise ValueError("negative or NaN input")

def settle_order(order, cash_paid, supply_room, terms):
    """Split one order into cash delivery, credit delivery and undelivered (unfulfilled) amount."""
    _chk(order, cash_paid, supply_room, terms.credit_limit, terms.open_credit)
    deliverable = min(order, supply_room)
    supply_short = order - deliverable
    cash = min(cash_paid, deliverable)
    cash_unused = cash_paid - cash
    remaining = deliverable - cash
    room = max(0.0, terms.credit_limit - terms.open_credit)
    credit = 0.0; reason = "FULFILLED"; unident = 0.0
    if remaining > 0:
        if terms.status not in CREDIT_STATUSES:
            reason = "TERMS_UNIDENTIFIED"; unident = remaining
        elif not terms.seller_consents: reason = "SELLER_REFUSES"
        elif not terms.risk_ok: reason = "RISK_REJECTED"
        elif terms.credit_limit == 0: reason = "NO_CREDIT_LIMIT"
        elif room == 0: reason = "LIMIT_EXHAUSTED"
        else:
            credit = min(remaining, room)
            reason = "LIMIT_REACHED" if credit < remaining else "FULFILLED"
    undelivered = order - cash - credit
    if undelivered > 0 and reason == "FULFILLED": reason = "SUPPLY_SHORT"
    if reason in ("NO_CREDIT_LIMIT", "LIMIT_EXHAUSTED", "LIMIT_REACHED", "SELLER_REFUSES", "RISK_REJECTED", "TERMS_UNIDENTIFIED") and supply_short > 0 and remaining == 0:
        reason = "SUPPLY_SHORT"
    if undelivered == 0 and supply_short == 0: reason = "FULFILLED"
    return dict(cash=cash, credit=credit, undelivered=undelivered, supply_short=supply_short, cash_unused=cash_unused,
                unidentified_deferral=unident, delivered=cash + credit, reason=reason)

def collect_old_debt(stock, cash_available, recovery_cap_rate):
    """Collection of an already-delivered old debt: limited by cash and by a (diagnostic) cap rate of the stock.
    Contributes nothing to GDP, income or the tax base."""
    _chk(stock, cash_available, recovery_cap_rate)
    rec = min(stock * min(1.0, recovery_cap_rate), cash_available)
    return dict(recovered=rec, remaining=stock - rec, gdp_contribution=0.0, income_contribution=0.0)

def roll_credit(open_credit, new_credit, repaid):
    _chk(open_credit, new_credit, repaid)
    if repaid > open_credit + new_credit + 1e-12: raise ValueError("repayment exceeds outstanding")
    return open_credit + new_credit - repaid

class RecognitionLedger:
    """Accrual recognition exactly once per invoice id."""
    def __init__(self): self.seen = {}
    def recognize(self, invoice_id, amount):
        _chk(amount)
        if invoice_id in self.seen: return dict(accepted=False, reason="DOUBLE_COUNT_REJECTED")
        self.seen[invoice_id] = amount; return dict(accepted=True, reason="RECOGNISED")
    @property
    def total(self): return fsum(self.seen.values())

def compare_modes(order, cash, supply, terms):
    """legacy (unpaid unconditional), cash-only, finite trade credit on one order."""
    leg = min(order, supply)
    co = settle_order(order, cash, supply, Terms(status="DIAGNOSTIC"))
    fc = settle_order(order, cash, supply, terms)
    return dict(legacy=dict(delivered=leg, unconditional_payable=max(0.0, leg - min(cash, leg))),
                cash_only=dict(delivered=co["delivered"], undelivered=co["undelivered"]),
                finite_credit=dict(delivered=fc["delivered"], credit=fc["credit"], undelivered=fc["undelivered"], reason=fc["reason"]))
