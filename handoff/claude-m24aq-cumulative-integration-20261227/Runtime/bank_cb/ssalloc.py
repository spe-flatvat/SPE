"""Common social-security sector: institution-level (scheme) accrual, settlement, unpaid, fund attribution. Pure, default OFF, never called by native. Units: trillion JPY."""
from math import isfinite
ENABLED = False
SCHEMES = ("PEN", "MED", "LTC", "OTH")
KINDS = ("cash_benefit", "inkind", "admin")

def _chk(*xs):
    for x in xs:
        if x is None or not isfinite(x) or x < 0: raise ValueError("bad amount")

def split_outlay(outlay, identified_g):
    """Non-market outlay of the SS sector vs the identified government production. The excess is NOT created as cash or debt."""
    _chk(outlay, identified_g); ident = min(outlay, identified_g)
    return dict(identified=ident, excess=outlay - ident)

def allocate_excess(excess, rule, shares=None):
    """Excess only by an explicit rule. UNALLOCATED keeps it as a memo (no payee, no cash). OBSERVED_SHARE needs observed shares summing to 1.
    Population-ratio style automatic allocation is refused."""
    _chk(excess)
    if rule == "UNALLOCATED": return dict(allocated={}, unallocated=excess, cash_created=0.0)
    if rule not in ("OBSERVED_SHARE", "ARTIFICIAL_SHARE"): raise ValueError("rule not allowed")
    if not shares or abs(sum(shares.values()) - 1.0) > 1e-9 or any(k not in SCHEMES for k in shares): raise ValueError("shares")
    out = dict(allocated={k: excess * v for k, v in shares.items()}, unallocated=0.0, cash_created=0.0)
    if rule == "ARTIFICIAL_SHARE": out["label"] = "ARTIFICIAL_SENSITIVITY_NOT_OBSERVED"
    return out

def scheme_settle(open_deposit, financing, receipts, dues, old_unpaid):
    """Own opening deposit (never negative) + existing financing + actual receipts are the only funds. Current dues are cleared pro rata; remaining funds pay old unpaid oldest first."""
    _chk(financing, receipts)
    if set(dues) != set(KINDS): raise ValueError("kinds")
    for v in dues.values(): _chk(v)
    old = sorted(old_unpaid)
    for _, a in old: _chk(a)
    pool = max(0.0, open_deposit) + financing + receipts; cur = sum(dues.values()); f = min(1.0, pool / cur) if cur > 0 else 0.0
    paid_by_kind = {k: dues[k] * f for k in KINDS}; cur_paid = cur * f if cur > 0 else 0.0; left = pool - cur_paid; old_paid = 0.0; old_unpaid_by_year = []
    for y, a in old:
        p = min(a, left); left -= p; old_paid += p
        if a - p > 0: old_unpaid_by_year.append((y, a - p))
    return dict(pool=pool, paid_by_kind=paid_by_kind, current_paid=cur_paid, current_unpaid=cur - cur_paid, old_paid=old_paid, old_unpaid_by_year=old_unpaid_by_year, closing_deposit=left)

def inkind_split(amount, import_share):
    _chk(amount)
    if not (0.0 <= import_share <= 1.0): raise ValueError("share")
    return dict(producers=amount * (1 - import_share), import_content=amount * import_share)

class ImportRegistry:
    def __init__(self): self.ids = {}
    def add(self, ident, amount):
        _chk(amount)
        if ident in self.ids: raise ValueError("duplicate import line")
        self.ids[ident] = amount; return amount
    def total(self): return sum(self.ids.values())

def household_cash(items):
    return sum(a for k, a in items if k == "cash_benefit")

def scheme_transfer(src, dst, amount, basis):
    _chk(amount)
    if src != dst and not basis: raise PermissionError("CROSS_SCHEME_DIVERSION_FORBIDDEN")
    return amount

def reserve_use(shortfall, usable, buyer_budget):
    _chk(shortfall, usable, buyer_budget); return min(shortfall, usable, buyer_budget)

def fund_from(source, amount):
    _chk(amount)
    if source in ("CLR_RESIDUAL", "GOV_ARBITRARY", "BOJ_AUTOMATIC"): raise PermissionError("FORBIDDEN_FUNDING_SOURCE")
    if source != "OWN_RECEIPTS": raise ValueError("unknown source")
    return amount

def close_deposit(opening, inflow, outflow):
    _chk(opening, inflow, outflow); c = opening + inflow - outflow
    if c < -1e-12: raise ValueError("negative deposit")
    return c

class TrialLedger:
    """Trial entries are staged and can be discarded; an accepted trial is committed exactly once."""
    def __init__(self): self.ids = set(); self.pending = None; self.done = []
    def stage(self, ident, entries):
        if ident in self.ids: raise PermissionError("trial id already committed")
        self.pending = (ident, list(entries))
    def discard(self): self.pending = None
    def commit(self):
        if self.pending is None: raise ValueError("nothing staged")
        ident, e = self.pending; self.ids.add(ident); self.done.extend(e); self.pending = None
    def committed(self): return list(self.done)

def consolidate_transfers(lines, paid_by_gov):
    rec = sum(a for _, _, a in lines)
    if abs(rec - paid_by_gov) > 1e-9: raise ValueError("transfer mismatch")
    return dict(received=rec, eliminated=rec, gap=rec - paid_by_gov)
