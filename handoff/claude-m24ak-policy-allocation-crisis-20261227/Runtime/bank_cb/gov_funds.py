"""Pure functions: government funds by scope (CENTRAL / LOCAL / SOCIAL_SECURITY).  Unit: caller's single unit.
None = unidentified: never replaced by zero or a residual.  Nothing here creates deposits without a counter-liability, spends, repays,
transfers between scopes or uses a social-security reserve.  Default state is OFF (the existing memo-only behaviour)."""
from math import fsum
SCOPES = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")

def funding_position(balance, net_financing):
    """Work convention: unallocated = balance + net_financing; positive -> surplus memo, negative -> uncovered need."""
    if balance is None or net_financing is None: return None
    u = balance + net_financing
    return dict(unallocated=u, surplus=max(u, 0.0), uncovered=max(-u, 0.0))

def scope_year(open_cash, receipts, payments, acquisition=0.0, drawdown=0.0, financing_net=0.0, old_cash_net=0.0):
    """Cash year of one scope account.  A shortage becomes unpaid; it is never plugged.  Any unidentified (None) input -> None (memo only)."""
    v = (open_cash, receipts, payments, acquisition, drawdown, financing_net, old_cash_net)
    if any(x is None for x in v): return None
    if any(x < 0 for x in (open_cash, receipts, payments, acquisition, drawdown)): raise ValueError("negative flow or stock")
    avail = open_cash + receipts + financing_net + old_cash_net + drawdown
    need = payments + acquisition
    paid = min(need, max(avail, 0.0))
    return dict(close=avail - paid, paid=paid, unpaid=need - paid, avail=avail)

def deposit_posting(scope, delta_deposit, counter="FIN", already_in_clearing=False):
    """A scope deposit increase needs a counter-liability at the financial sector; a posting already present in the existing clearing ledger is rejected."""
    if scope not in SCOPES: raise KeyError(scope)
    if already_in_clearing: raise ValueError("already booked in the clearing ledger: double entry")
    a = abs(delta_deposit)
    lines = [(f"{scope}.deposit", "DR" if delta_deposit >= 0 else "CR", a), (f"{counter}.deposit_liability", "CR" if delta_deposit >= 0 else "DR", a)]
    if abs(sum(x if d == "DR" else -x for _, d, x in lines)) > 1e-12: raise RuntimeError("unbalanced")
    return lines

def eliminate_internal(transfers):
    """transfers: list of (payer, payee, paid_amount, received_amount).  Both sides must be recorded and equal; the consolidated net is exactly zero."""
    net = {s: 0.0 for s in SCOPES}
    for payer, payee, paid, recv in transfers:
        if payer not in SCOPES or payee not in SCOPES or payer == payee: raise ValueError("scope")
        if paid is None or recv is None or abs(paid - recv) > 1e-12 or paid < 0: raise ValueError("one-sided or unequal internal transfer")
        net[payer] -= paid; net[payee] += recv
    return dict(by_scope=net, consolidated=fsum(net.values()))

def reclassify_total(total, shares):
    """Split an existing total into scopes by OBSERVED shares; total is conserved.  Unidentified shares -> None (no split)."""
    if shares is None or any(shares.get(s) is None for s in SCOPES): return None
    if any(shares[s] < 0 for s in SCOPES) or abs(fsum(shares.values()) - 1.0) > 1e-9: raise ValueError("shares must be non-negative and sum to 1")
    parts = {s: total * shares[s] for s in SCOPES}
    if abs(fsum(parts.values()) - total) > 1e-9 * max(1.0, abs(total)): raise RuntimeError("total not conserved")
    return parts

def reject_new_asset(basis):
    """A new asset or deposit may only be recognised with a stated basis (observed stock, counter-party, or posted flow)."""
    if not basis: raise ValueError("no basis: asset generation forbidden")
    return True

def unmatched(memo, account_change):
    """memo - account change: reported, never called an asset."""
    return None if memo is None or account_change is None else memo - account_change

class GovFunds:
    """Per-scope funds with trial/commit/discard.  enabled=False (default) = OFF: commits record nothing and the stock stays at its opening values."""
    def __init__(self, opening=None, enabled=False):
        self.enabled = enabled; self.stock = {s: (opening or {}).get(s, 0.0) for s in SCOPES}; self.years = set(); self.memo = {s: 0.0 for s in SCOPES}
    def trial(self): return _T(self)
class _T:
    def __init__(self, g): self.g = g; self.flows = {}; self.keys = set(); self.open = True
    def post(self, year, scope, key, cash_change, memo_surplus=0.0):
        if not self.open: raise RuntimeError("closed")
        if scope not in SCOPES: raise KeyError(scope)
        if (year, scope, key) in self.keys: raise ValueError("duplicate source")
        if memo_surplus < 0: raise ValueError("memo")
        self.keys.add((year, scope, key)); c = self.flows.setdefault(scope, [0.0, 0.0]); c[0] += cash_change; c[1] += memo_surplus
    def discard(self): self.flows = {}; self.open = False
    def commit(self, year):
        if not self.open: raise RuntimeError("closed")
        if year in self.g.years: raise ValueError("year already committed")
        self.open = False; self.g.years.add(year)
        if self.g.enabled:
            for s, (c, m) in self.flows.items():
                if self.g.stock[s] + c < -1e-12: raise ValueError("stock would become negative")
                self.g.stock[s] += c; self.g.memo[s] += m
        return dict(stock=dict(self.g.stock), memo=dict(self.g.memo))
