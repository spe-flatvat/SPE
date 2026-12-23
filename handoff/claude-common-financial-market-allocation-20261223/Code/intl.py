"""International financial intermediation, FX settlement, claim transfer and trade-finance pure functions.
Default OFF; inputs never mutated; None = unidentified. Artificial inputs in tests are NOT economic coefficients."""
TOL = 1e-9

class FXBook:
    """Holder x currency positions (non-negative balances). Conservation per currency across transfers."""
    def __init__(self): self.pos = {}
    def credit(self, holder, ccy, amt):
        if amt < 0: raise ValueError("negative amount")
        self.pos[(holder, ccy)] = self.pos.get((holder, ccy), 0.0) + amt
    def bal(self, holder, ccy): return self.pos.get((holder, ccy), 0.0)
    def total(self, ccy): return sum(v for (h, c), v in self.pos.items() if c == ccy)
    def transfer(self, src, dst, ccy, amt):
        if amt < 0: raise ValueError("negative amount")
        if self.bal(src, ccy) + TOL < amt: raise ValueError("insufficient balance")
        self.pos[(src, ccy)] = self.bal(src, ccy) - amt; self.credit(dst, ccy, amt)

def fx_exchange(book, a, b, ccy_a, ccy_b, amt_a, rate, confirmed):
    """a gives amt_a of ccy_a to b; b gives amt_a*rate of ccy_b to a. Both balances required, counterparty must be confirmed."""
    if not confirmed: raise ValueError("counterparty/route not confirmed")
    if ccy_a == ccy_b or rate <= 0: raise ValueError("invalid exchange")
    amt_b = amt_a * rate
    if book.bal(a, ccy_a) + TOL < amt_a or book.bal(b, ccy_b) + TOL < amt_b: raise ValueError("insufficient balance")
    book.transfer(a, b, ccy_a, amt_a); book.transfer(b, a, ccy_b, amt_b); return amt_b

def revaluation(amount_fx, rate_old, rate_new):
    """Non-cash valuation difference in the home currency; never a cash flow."""
    return amount_fx * (rate_new - rate_old)

def waterfall(funds, old_claims, current_claims, mode):
    """Allocation of one pool of ROW cash allocated to export claims.
    WORK_E1: old claims first (pro rata among old), remainder pro rata among current. CURRENT_FIRST and PRORATA_ALL are comparison orderings only.
    Returns (old_paid, current_paid, leftover)."""
    if funds is None or funds < 0 or any(c < 0 for c in old_claims + current_claims): raise ValueError("invalid input")
    def pro(f, cl):
        t = sum(cl)
        if t <= 0: return [0.0] * len(cl)
        k = min(1.0, f / t); return [c * k for c in cl]
    if mode == "WORK_E1":
        op = pro(funds, old_claims); left = funds - sum(op); cp = pro(left, current_claims)
    elif mode == "CURRENT_FIRST":
        cp = pro(funds, current_claims); left = funds - sum(cp); op = pro(left, old_claims)
    elif mode == "PRORATA_ALL":
        allc = old_claims + current_claims; p = pro(funds, allc); op, cp = p[:len(old_claims)], p[len(old_claims):]
    else: raise ValueError("unknown mode " + str(mode))
    return op, cp, funds - sum(op) - sum(cp)

class ClaimBook:
    """Export claims with original creditor, current holder, outstanding amount. One transfer and one recovery per event; no double counting."""
    def __init__(self): self.c = {}; self.recov = set()
    def add(self, cid, holder, face):
        if cid in self.c: raise ValueError("duplicate claim")
        if face < 0: raise ValueError("negative face")
        self.c[cid] = dict(orig=holder, holder=holder, out=face, sold=False)
    def purchase(self, cid, buyer, price, buyer_cash, seller_cash_in):
        """Ownership changes once; cash price paid once (buyer_cash decreases, returned as new buyer cash and seller cash). price must not exceed outstanding."""
        x = self.c[cid]
        if x["sold"]: raise ValueError("claim already transferred")
        if price < 0 or price > x["out"] + TOL: raise ValueError("price outside [0, outstanding]")
        if buyer_cash + TOL < price: raise ValueError("buyer lacks cash")
        x["holder"] = buyer; x["sold"] = True
        return buyer_cash - price, seller_cash_in + price
    def recover(self, cid, year, amount):
        """Cash recovery goes to the CURRENT holder; one recovery event per (claim, year); never above outstanding."""
        if (cid, year) in self.recov: raise ValueError("duplicate recovery event")
        x = self.c[cid]
        if amount < 0 or amount > x["out"] + TOL: raise ValueError("recovery above outstanding")
        self.recov.add((cid, year)); x["out"] -= amount; return x["holder"], amount

def setoff(claim, payable, same_cp, same_ccy, consent, contract):
    """Executable only when same counterparty, same currency, consent and contract are all identified (True). Otherwise executed 0 with upper bound only."""
    ub = min(claim, payable)
    ok = all(v is True for v in (same_cp, same_ccy, consent, contract))
    ex = ub if ok else 0.0
    return dict(executed=ex, upper_bound=ub, claim_after=claim - ex, payable_after=payable - ex, counterpart_receipts_reduction=ex)

def bank_advance(free_liquidity, liq_cost, claim_face, advance_rate):
    """Trade-finance advance against an export claim. Deposit and loan are created together; limited by the bank free-liquidity capacity
    (capacity = max(0, free)/liq_cost, liq_cost supplied by the caller as a model parameter). Returns None-safe dict."""
    if None in (free_liquidity, liq_cost, claim_face, advance_rate) or liq_cost <= 0 or not (0 <= advance_rate <= 1): raise ValueError("invalid input")
    cap = max(0.0, free_liquidity) / liq_cost
    adv = min(claim_face * advance_rate, cap)
    return dict(advance=adv, loan_asset=adv, deposit_liability=adv, liquidity_used=liq_cost * adv, capacity=cap, rejected=claim_face * advance_rate - adv)

def bop_guard(auto_funding):
    """Automatic BOP funding must be zero; any positive value is rejected."""
    if auto_funding is None or abs(auto_funding) > TOL: raise ValueError("automatic funding not allowed")
    return True

def stock_roll(open_unpaid, new_claims, recovered, setoff_amount=0.0):
    """close = open + new - recovered - setoff; recovered may not exceed open + new."""
    if recovered > open_unpaid + new_claims + TOL or recovered < 0 or setoff_amount < 0: raise ValueError("invalid roll")
    return open_unpaid + new_claims - recovered - setoff_amount

def holder_split_recovery(recovered, held_a, held_b):
    """Recovery of a pooled claim stock is split pro rata to current holders (a, b); never more than the stock."""
    if recovered < 0 or held_a < 0 or held_b < 0: raise ValueError("invalid input")
    tot = held_a + held_b
    if recovered > tot + TOL: raise ValueError("recovery above stock")
    if tot <= 0: return 0.0, 0.0
    return recovered * held_a / tot, recovered * held_b / tot

def purchase_step(held_a, held_b, cap, buyer_cash_available):
    """Holder b buys claims from holder a at par, limited by a's holding, the cap and b's cash. Returns (bought, new_a, new_b)."""
    if min(held_a, held_b, cap, buyer_cash_available) < 0: raise ValueError("invalid input")
    bought = min(held_a, cap, buyer_cash_available)
    return bought, held_a - bought, held_b + bought
