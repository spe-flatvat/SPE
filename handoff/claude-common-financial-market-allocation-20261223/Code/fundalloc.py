"""Single-use cash ledger and two diagnostic allocation rules (default: EXISTING reproduction). None = unidentified."""
class Ledger:
    def __init__(self): self.src = {}; self.used = {}; self.claims = set()
    def add_source(self, name, amount):
        if name in self.src: raise ValueError("duplicate source " + name)
        if amount is not None and amount < 0: raise ValueError("negative source")
        self.src[name] = amount; self.used[name] = 0.0
    def spend(self, source, use, amount):
        if (source, use) in self.claims: raise ValueError("duplicate claim " + source + "/" + use)
        if amount < 0: raise ValueError("negative amount")
        if self.src[source] is None: raise ValueError("source unidentified: " + source)
        if self.used[source] + amount > self.src[source] + 1e-12: raise ValueError("overdraw " + source)
        self.claims.add((source, use)); self.used[source] += amount
    def remaining(self, source): return None if self.src[source] is None else self.src[source] - self.used[source]

def existing_rule(op_cash, due, funds, wanted, credit_cap):
    """EXISTING (Work R2 + investment budget): paid=min(due,funds); internal=max(0,op-paid); request=max(0,wanted-internal); approved=min(request,max(0,cap)); I=internal+approved."""
    for v in (op_cash, due, funds, wanted): 
        if v < 0: raise ValueError("negative input")
    paid = min(due, funds); internal = max(0.0, op_cash - paid); req = max(0.0, wanted - internal); ap = min(req, max(0.0, credit_cap))
    return dict(paid=paid, deferred=due - paid, internal=internal, request=req, approved=ap, investment=min(wanted, internal + ap), shortfall=wanted - min(wanted, internal + ap))

def single_pool_rule(pool, due, wanted, credit_cap):
    """DIAGNOSTIC (not adopted): one pool of own funds serves principal first then investment, each unit used once.
    pool = repayment-fund concept (post-settlement, excluding current borrowing). internal = pool - paid."""
    for v in (pool, due, wanted):
        if v < 0: raise ValueError("negative input")
    paid = min(due, pool); internal = pool - paid; req = max(0.0, wanted - internal); ap = min(req, max(0.0, credit_cap))
    return dict(paid=paid, deferred=due - paid, internal=internal, request=req, approved=ap, investment=min(wanted, internal + ap), shortfall=wanted - min(wanted, internal + ap))

def closing_deposit_identity(funds_ex_borrowing, paid, approved_credit):
    """Observed identity candidate (2041 current solution): closing NFC deposit = funds - paid + approved credit."""
    return funds_ex_borrowing - paid + approved_credit

def funds_with_borrowing(funds_ex_borrowing, credit_draw):
    """Gross repayment capacity if current borrowing were countable (NOT a model rule; refinancing is unidentified)."""
    return funds_ex_borrowing + credit_draw
