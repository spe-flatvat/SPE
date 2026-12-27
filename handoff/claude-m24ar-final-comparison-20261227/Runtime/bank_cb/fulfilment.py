"""Pure functions: supply reallocation / fulfilment conservation, tax accrual by source, counter-posting, trial/commit/discard.
All amounts are in one unit supplied by the caller (nominal trn or real trn consistently). No deposits are created, no credit is
automatic, no debt is cancelled, no residual is plugged. Existing allocation priority = list order given by the caller."""
from copy import deepcopy
from math import fsum

PURCHASES = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption", "consumption",
             "gov_supplies_via_producer_aggregate", "ss_inkind_market_purchases", "ss_inkind_nonmarket_provision_via_producer_aggregate")  # = CashDelivery.PURCHASES (0e2b/ee37)
def flow_class(item):
    """PURCHASE flows depend on delivery; wages, transfers, interest, taxes, old-debt collection do not."""
    return "PURCHASE" if item.removesuffix("_import_content") in PURCHASES else "NON_PURCHASE"
def is_taxable_flow(cls): return cls in ("PURCHASE", "WAGE", "PROFIT", "PROPERTY")   # old-debt collection / transfers are not new taxable transactions

def _chk(*v):
    for x in v:
        if x != x or x < 0: raise ValueError("negative or NaN input")

def allocate_supply(orders, supply):
    """orders: list of dict(id, amount, backed, status) in the EXISTING priority order. backed = cash + approved finite credit.
    delivered = min(amount, backed, remaining supply). IDENTIFIED: backed shortfall -> unbacked (unfulfilled), supply shortfall -> supply_short.
    UNIDENTIFIED terms: the unbacked part is reported as unidentified (neither delivered nor declared unfulfilled)."""
    _chk(supply)
    left = float(supply); out = []
    for o in orders:
        _chk(o["amount"], o["backed"])
        amt, bk = o["amount"], min(o["amount"], o["backed"])
        dlv = min(bk, left); left -= dlv
        short = bk - dlv
        rest = amt - bk
        unb, uni = (rest, 0.0) if o["status"] == "IDENTIFIED" else (0.0, rest)
        out.append(dict(id=o["id"], amount=amt, delivered=dlv, supply_short=short, unbacked=unb, unidentified=uni, status=o["status"]))
    return dict(orders=out, delivered_total=fsum(x["delivered"] for x in out), supply_unused=left)

def gdp_from_deliveries(final, capital, exports, import_content, capacity):
    """Expenditure GDP from DELIVERED amounts only. Never forced to equal capacity; exceeding capacity is rejected."""
    _chk(final, capital, exports, import_content, capacity)
    g = final + capital + exports - import_content
    if g > capacity + 1e-9: raise ValueError("deliveries exceed supply capacity")
    return g

def wedge_views(invoices):
    """Legacy wedge (all undelivered, including unidentified deferral) vs identified-only wedge."""
    leg = fsum(i["undelivered"] for i in invoices); uni = fsum(i["unidentified_deferral"] for i in invoices)
    return dict(legacy=leg, identified_only=leg - uni, unidentified=uni)

def tax_by_source(sources, delivered_share, cash_paid):
    """sources: (name, base, rate, fulfilment_dependent). accrued = rate*base*(delivered_share if dependent else 1); accrued = cash + unpaid."""
    _chk(delivered_share)
    if delivered_share > 1: raise ValueError("share > 1")
    out = []
    for n, b, r, dep in sources:
        _chk(b, r)
        acc = r * b * (delivered_share if dep else 1.0)
        paid = min(cash_paid.get(n, 0.0), acc)
        out.append(dict(name=n, accrued=acc, cash=paid, unpaid=acc - paid, dependent=dep))
    return out

def capital_close(open_real, delivered_capital_nominal, deflator, dep_real):
    _chk(open_real, delivered_capital_nominal, deflator, dep_real)
    return open_real + delivered_capital_nominal / deflator - dep_real

def journal(order, cash, credit, undelivered, buyer, seller):
    """Double entry for ONE order. Undelivered amounts are not posted (no sales, no expense, no payable)."""
    _chk(order, cash, credit, undelivered)
    if abs(order - cash - credit - undelivered) > 1e-9: raise ValueError("order != cash + credit + undelivered")
    dlv = cash + credit
    return [(f"{buyer}.purchase", "DR", dlv), (f"{seller}.sales", "CR", dlv), (f"{seller}.deposit", "DR", cash), (f"{buyer}.deposit", "CR", cash),
            (f"{seller}.receivable", "DR", credit), (f"{buyer}.payable", "CR", credit)]

class Session:
    """trial / commit / discard with duplicate-commit rejection."""
    def __init__(self, state): self.state = state; self._saved = None; self._n = 0; self._used = set()
    def trial(self): self._saved = deepcopy(self.state); self._n += 1
    def discard(self):
        self.state = self._saved; self._saved = None
    def commit(self):
        tok = self._n; self._used.add(tok); self._saved = None; return tok
    def commit_token(self, tok):
        if tok in self._used: raise ValueError("duplicate commit")
