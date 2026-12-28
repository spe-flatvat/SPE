"""Bank credit supply / asset choice / firm funding pipeline: pure functions (trillion JPY).  Deposits are not free funds of the bank; a loan creates a deposit
but its settlement uses the common liquidity pool; budgets are finite; unmet requests are kept as unapproved (not deleted, not funded by assumption)."""
import fin_sector as F

def allocate(requests, order, liquidity, liq_coef, cap_vol=float("inf")):
    """requests: {id: requested}; order: list of ids.  Each approval is min(requested, remaining liquidity / liq_coef, remaining capital volume cap).
    Returns approved dict, liquidity_left, unmet dict (requested - approved, kept), reasons."""
    left = max(0.0, liquidity); vol = cap_vol; out = {}; reasons = {}
    for k in order:
        r = requests.get(k, 0.0); a = min(r, left / liq_coef if liq_coef > 0 else r, vol); a = max(0.0, a)
        out[k] = a; left -= a * liq_coef; vol -= a
        reasons[k] = "APPROVED" if a >= r - 1e-12 else ("REJECT_LIQUIDITY" if a <= 1e-12 else "PARTIAL_LIQUIDITY")
    for k in requests:
        if k not in out: out[k] = 0.0; reasons[k] = "EXCLUDED"
    return dict(approved=out, liquidity_left=left, unmet={k: requests[k] - out[k] for k in requests}, reasons=reasons)

def order_by_score(scores, hurdle=None, ids=None):
    """Descending net score; ids below the hurdle (score <= hurdle) are excluded."""
    ids = list(scores) if ids is None else ids
    ok = [k for k in ids if hurdle is None or scores[k] > hurdle]
    return sorted(ok, key=lambda k: (-scores[k], k))

def credit_screen(request, repay_capacity, payback_years, existing_debt=0.0, debt_limit=float("inf"), collateral_ok=True):
    """Screening by repayment capacity (annual cash available for debt service x payback years), over-limit existing debt and collateral.  Diagnostic
    coefficients (payback years) are assumptions, not calibrated.  Returns (approved_cap, reason)."""
    if existing_debt > debt_limit + 1e-12: return 0.0, "REJECT_OVER_LIMIT"
    if not collateral_ok: return 0.0, "REJECT_COLLATERAL_UNCONFIRMED"
    if repay_capacity <= 0: return 0.0, "REJECT_REPAYMENT_CAPACITY"
    cap = repay_capacity * payback_years
    return (min(request, cap), "APPROVED" if request <= cap else "PARTIAL_REPAYMENT_CAPACITY")

def risk_adjusted(profit_annual, base_exp_loss, loss_multiplier):
    """profit_annual is taken as already net of the base expected loss; a multiplier changes the loss charge (diagnostic)."""
    return profit_annual - (loss_multiplier - 1.0) * base_exp_loss

class Pipeline:
    """wish >= applied >= approved >= executed per id; each stage is registered once and may not exceed the previous stage."""
    def __init__(self): self.st = {}
    def register(self, key, stage, amount):
        order = ["wish", "applied", "approved", "executed"]
        s = self.st.setdefault(key, {})
        if stage in s: raise RuntimeError(f"DUPLICATE_STAGE {key} {stage}")
        i = order.index(stage)
        if i > 0 and (order[i - 1] not in s or amount > s[order[i - 1]] + 1e-12): raise ValueError("STAGE_EXCEEDS_PREVIOUS")
        s[stage] = amount; return True

def loan_entries(x, bank, borrower):
    """Loan and deposit creation (the deposit is the bank's liability); settlement liquidity is a separate use of the pool."""
    return [(bank, "LOAN", "A", x), (borrower, "LOAN", "L", x), (borrower, "DEP", "A", x), (bank, "DEP", "L", x)]
def repay_entries(x, bank, borrower):
    return [(borrower, "DEP", "A", -x), (borrower, "LOAN", "L", -x), (bank, "LOAN", "A", -x), (bank, "DEP", "L", -x)]
def claim_purchase_entries(face, price, bank, seller):
    """Bank buys an external claim of face value `face` at `price` (deposit creation for the seller); the seller books the discount as an equity loss."""
    return [(bank, "CLAIM", "A", price), (bank, "DEP", "L", price), (seller, "DEP", "A", price), (seller, "CLAIM", "A", -face), (seller, "EQ", "L", -(face - price))]
def recovery_entries(r, holder, debtor):
    """Recovery is paid by the debtor's deposit to the CURRENT holder; only a confirmed recovered amount is booked."""
    return [(debtor, "DEP", "A", -r), (holder, "DEP", "A", r), (holder, "CLAIM", "A", -r), (debtor, "CLAIM", "L", -r)]
def loss_entries(x, bank): return [(bank, "CLAIM", "A", -x), (bank, "EQ", "L", -x)]

class HolderRegister:
    """An external claim has one current holder; a second registration of the same claim (e.g. the previous seller) is rejected."""
    def __init__(self): self.h = {}
    def register(self, claim_id, holder):
        if claim_id in self.h: raise RuntimeError(f"DOUBLE_REGISTRATION {claim_id} held by {self.h[claim_id]}")
        self.h[claim_id] = holder; return True
    def recovery_payee(self, claim_id): return self.h[claim_id]
Session = F.Session
