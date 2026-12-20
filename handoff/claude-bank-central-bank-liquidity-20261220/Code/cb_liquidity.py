"""Bank / central-bank liquidity pure functions (trillion JPY).  Reserves, deposits, capital, collateral headroom and funding cost are separate quantities;
a loan creates a deposit but reserves move only through settlement outside the consolidated FIN; central-bank lending needs eligible, unpledged collateral;
no unsecured replenishment, no automatic government-debt underwriting, no residual plug."""
import fin_sector as F
from bank_credit import Pipeline, Session

def liquidity(reserves, encumbered, liq_min, deposits, leak):
    """raw = R - encumbered - liq_min*D (signed); free = max(0, raw); capacity of new credit q: R - leak*q >= liq_min*(D+q) -> q <= free/(leak+liq_min)."""
    raw = reserves - encumbered - liq_min * deposits; free = max(0.0, raw); den = leak + liq_min
    return dict(raw=raw, free=free, capacity=free / den if den > 0 else float("inf"))

def loan_entries(x, bank, borrower): return [(bank, "LOAN", "A", x), (borrower, "LOAN", "L", x), (borrower, "DEP", "A", x), (bank, "DEP", "L", x)]
def payment_entries(x, payer_bank, payee_bank, payer, payee):
    """Customer payment x.  Same bank: deposits move only.  Different bank: payer bank reserve -x, payee bank reserve +x as well."""
    e = [(payer, "DEP", "A", -x), (payee, "DEP", "A", x), (payer_bank, "DEP", "L", -x), (payee_bank, "DEP", "L", x)]
    if payer_bank != payee_bank: e += [(payer_bank, "RES", "A", -x), (payee_bank, "RES", "A", x)]
    return e
def consolidate(book, banks, instruments=("RES", "DEP", "LOAN", "BOND")):
    """Consolidated FIN: sum over its banks (interbank items cancel)."""
    out = {}
    for ins in instruments:
        for side in ("A", "L"): out[(ins, side)] = sum(F.get(book, b, ins, side) for b in banks)
    return out

class CollateralRegister:
    """A collateral item can be pledged once: pledged <= eligible holdings; release frees headroom."""
    def __init__(self, holdings): self.holdings = holdings; self.pledged = 0.0
    def pledge(self, x):
        if x < 0 or self.pledged + x > self.holdings + 1e-12: raise RuntimeError("COLLATERAL_EXCEEDED")
        self.pledged += x; return True
    def release(self, x):
        if x < 0 or x > self.pledged + 1e-12: raise RuntimeError("RELEASE_EXCEEDS_PLEDGED")
        self.pledged -= x; return True

def collateral_capacity(face, eligible_share, haircut, pledged):
    return max(0.0, face * eligible_share * (1.0 - haircut) - pledged)
def boj_lend(request, face, eligible_share, haircut, pledged):
    """Secured lending only: approved = min(request, collateral capacity).  With no eligible collateral the answer is 0 (no unsecured replenishment)."""
    cap = collateral_capacity(face, eligible_share, haircut, pledged)
    ap = min(request, cap); why = "NO_COLLATERAL" if cap <= 1e-12 else ("APPROVED" if ap >= request - 1e-12 else "COLLATERAL_LIMIT")
    return dict(approved=ap, capacity=cap, reason=why)
def boj_loan_entries(x, bank, boj): return [(bank, "RES", "A", x), (bank, "BOJLOAN", "L", x), (boj, "BOJLOAN", "A", x), (boj, "RES", "L", x)]
def boj_repay_entries(x, bank, boj): return [(bank, "RES", "A", -x), (bank, "BOJLOAN", "L", -x), (boj, "BOJLOAN", "A", -x), (boj, "RES", "L", -x)]
def interest(balance, rate): return balance * rate
def interest_entries(x, payer, payee): return [(payer, "RES", "A", -x), (payee, "RES", "A", x)]

def market_sale_entries(price, seller_bank, buyer, buyer_is_customer=True, buyer_bank=None):
    """Bank sells bonds at price.  Customer buyer: its deposit (the bank's liability) falls; reserves unchanged.  A buyer bank pays in reserves."""
    e = [(seller_bank, "BOND", "A", -price)]
    if buyer_is_customer: e += [(buyer, "DEP", "A", -price), (seller_bank, "DEP", "L", -price), (buyer, "BOND", "A", price)]
    else: e += [(buyer_bank, "RES", "A", -price), (seller_bank, "RES", "A", price), (buyer_bank, "BOND", "A", price)]
    return e
def pool_gain_from_customer_sale(price, liq_min): return liq_min * price

def policy_income_change(delta, beta_deposit, deposits, reserves, boj_borrow):
    """Static income change of a policy-rate step: + reserve remuneration, - deposit cost (pass-through beta), - BOJ borrowing cost.  Components are unique."""
    comp = {"reserve_income": reserves * delta, "deposit_cost": -beta_deposit * delta * deposits, "borrow_cost": -boj_borrow * delta}
    return dict(components=comp, net=sum(comp.values()))
def assert_unique_components(names):
    seen = set()
    for n in names:
        if n in seen: raise RuntimeError(f"DUPLICATE_RATE_COMPONENT {n}")
        seen.add(n)
