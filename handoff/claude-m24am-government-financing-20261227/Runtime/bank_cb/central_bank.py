"""Central-bank income formation, profit appropriation, treasury remittance and reserve interest (pure functions; trillion JPY).
Accrual and cash, valuation and realised result, appropriation and payment settlement are separate.  No automatic government support, no automatic
underwriting, no new reserve supply unless an artificial test passes allow_new_reserves=True explicitly."""
import fin_sector as F

def income_statement(coupon, other_income, reserve_interest, other_cost, special_realized, carried_loss_open, tax_rate):
    ordinary = coupon + other_income - reserve_interest - other_cost
    pretax = ordinary + special_realized
    available = pretax - carried_loss_open
    if available <= 0: return dict(ordinary=ordinary, pretax=pretax, tax=0.0, surplus=0.0, carried_loss_new=-available, available=available)
    tax = tax_rate * available
    return dict(ordinary=ordinary, pretax=pretax, tax=tax, surplus=available - tax, carried_loss_new=0.0, available=available)

def appropriation(surplus, legal_rate=0.05, dividend=0.0):
    if surplus <= 0: return dict(legal=0.0, dividend=0.0, remit=0.0)
    legal = legal_rate * surplus; dv = min(max(0.0, dividend), surplus - legal)
    return dict(legal=legal, dividend=dv, remit=surplus - legal - dv)

def remittance_step(due_open, new_declared, cash_available, lag_ready=True):
    """Declared remittance is a payable; it is paid only from confirmed cash and only when the settlement lag has elapsed; the rest is retained (no fabricated payment)."""
    due = due_open + new_declared
    paid = min(due, max(0.0, cash_available)) if lag_ready else 0.0
    return dict(paid=paid, due_close=due - paid)

def reserve_interest_accrual(confirmed_balance, rate, unidentified_balance=0.0):
    """Interest accrues only on the confirmed interest-bearing balance; unidentified balances never bear interest."""
    return max(0.0, confirmed_balance) * rate

def valuation_effect(holding, valuation):
    """Unrealised valuation is non-cash and outside surplus; it goes to a valuation reserve."""
    return dict(surplus_change=0.0, cash_change=0.0, val_reserve=valuation, holding_after=holding + valuation)

class FlowRegister:
    """An item (e.g. BOJ coupon, remittance, reserve interest) can be recorded once; a second channel (government revenue, bank income, interest paid) is rejected."""
    def __init__(self): self.items = {}
    def register(self, key, channel, amount):
        if key in self.items: raise RuntimeError(f"DOUBLE_COUNT_REJECTED {key} already in {self.items[key][0]}")
        self.items[key] = (channel, amount); return True

# ---- double-entry builders ----
def coupon_income_entries(x):          # Work's custody route: government deposit -> BOJ custody claim on the bank; BOJ equity +, government equity -
    return [("GOV", "DEP", "A", -x), ("BANK", "DEP", "L", -x), ("BOJ", "CUSTODY", "A", x), ("BANK", "CUSTODY", "L", x), ("BOJ", "EQ", "L", x), ("GOV", "EQ", "L", -x)]
def coupon_accrual_entries(acc):         # income recognised on accrual: receivable from the government (unpaid part stays a receivable)
    return [("BOJ", "COUPON_RECV", "A", acc), ("BOJ", "EQ", "L", acc), ("GOV", "COUPON_PAYABLE", "L", acc), ("GOV", "EQ", "L", -acc)]
def coupon_cash_entries(paid):           # cash settlement through the Work custody route
    return [("GOV", "DEP", "A", -paid), ("BANK", "DEP", "L", -paid), ("BOJ", "CUSTODY", "A", paid), ("BANK", "CUSTODY", "L", paid), ("BOJ", "COUPON_RECV", "A", -paid), ("GOV", "COUPON_PAYABLE", "L", -paid)]
def interest_accrual_entries(x):        # expense accrued; bank income accrued as a receivable (not cash, not reserves)
    return [("BOJ", "EQ", "L", -x), ("BOJ", "INT_PAYABLE", "L", x), ("BANK", "INT_RECV", "A", x), ("BANK", "EQ", "L", x)]
def settle_interest_reserve_credit(book, x, allow_new_reserves=False):
    if not allow_new_reserves: raise PermissionError("NEW_RESERVE_SUPPLY_FORBIDDEN")
    return F.post(book, [("BOJ", "INT_PAYABLE", "L", -x), ("BOJ", "RESERVES", "L", x), ("BANK", "INT_RECV", "A", -x), ("BANK", "RESERVES", "A", x)])
def settle_interest_setoff(book, x):    # BOJ gives up its custody claim on the bank: no reserves created; limited by the custody claim
    return F.post(book, [("BOJ", "CUSTODY", "A", -x), ("BOJ", "INT_PAYABLE", "L", -x), ("BANK", "CUSTODY", "L", -x), ("BANK", "INT_RECV", "A", -x)])
def declare_remittance_entries(x):      # appropriation: surplus -> payable; government revenue receivable (non-cash)
    return [("BOJ", "EQ", "L", -x), ("BOJ", "REMIT_PAYABLE", "L", x), ("GOV", "REMIT_RECV", "A", x), ("GOV", "EQ", "L", x)]
def pay_remittance_entries(x):          # settlement from BOJ custody claim into the government deposit
    return [("BOJ", "CUSTODY", "A", -x), ("BANK", "CUSTODY", "L", -x), ("BANK", "DEP", "L", x), ("GOV", "DEP", "A", x), ("BOJ", "REMIT_PAYABLE", "L", -x), ("GOV", "REMIT_RECV", "A", -x)]
def pay_tax_entries(x):
    return [("BOJ", "CUSTODY", "A", -x), ("BANK", "CUSTODY", "L", -x), ("BANK", "DEP", "L", x), ("GOV", "DEP", "A", x), ("BOJ", "EQ", "L", -x), ("GOV", "EQ", "L", x)]
def legal_reserve_entries(x): return [("BOJ", "EQ", "L", -x), ("BOJ", "LEGAL_RES", "L", x)]
def valuation_entries(v): return [("BOJ", "BOND", "A", v), ("BOJ", "VAL_RES", "L", v)]

Session = F.Session
