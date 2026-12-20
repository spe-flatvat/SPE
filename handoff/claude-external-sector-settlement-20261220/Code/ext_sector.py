"""External-sector (rest of the world) functions, pure, trillion JPY.  The rest of the world is a finite counterparty with its own deposits and
currencies: no automatic BOP financing, no residual-fund source, no unconditional offset, no fictitious foreign currency, no BOJ underwriting."""
import fin_sector as F

TRADE_EXPORT = {"exports"}
def classify(item, payer, payee):
    """Return (group, direction) for an item that has the rest of the world (ROW) on one side."""
    row_pays = payer == "ROW"
    if item in TRADE_EXPORT: g = "trade_export"
    elif item.endswith("_import_content") or "import_content" in item: g = "trade_import_content"
    elif item.startswith("property_income"): g = "primary_income"
    elif item.startswith("other_current_transfers") or "current_transfer_abroad" in item: g = "secondary_income"
    elif item.endswith("_import_content_of_exports"): g = "trade_import_content"
    else: raise ValueError("unclassified external item " + item)
    return g, ("ROW_pays" if row_pays else "ROW_receives")

def arap(open_unpaid, accrued, capacity):
    """Opening unpaid is settled first, then the current accrual, only up to the payer's finite capacity; the rest is carried (never deleted)."""
    due = open_unpaid + accrued; paid = min(due, max(0.0, capacity)); return dict(paid=paid, unpaid_close=due - paid, due=due)

def payment_capacity(open_deposit, receipts, floor=0.0):
    return max(0.0, open_deposit + receipts - floor)

def authorized_setoff(claim_a, claim_b, same_counterparty, same_currency, contract):
    """Set-off only inside one counterparty, one currency and one contract; unconditional netting is forbidden (returns 0)."""
    return min(claim_a, claim_b) if (same_counterparty and same_currency and contract) else 0.0

def settle_by_priority(cap, due, order):
    """due: {group: amount}; order: list of groups (priority) or 'proportional'.  Total paid = min(cap, total due)."""
    tot = sum(due.values()); cap = min(max(0.0, cap), tot)
    if order == "proportional": return {k: (v / tot * cap if tot else 0.0) for k, v in due.items()}
    out = {}; left = cap
    for k in order:
        out[k] = min(due.get(k, 0.0), left); left -= out[k]
    return out

class CurrencyBook:
    """Balances by (holder, currency).  A yen value is never taken as a foreign-currency balance; an exchange needs a confirmed counterparty,
    its own balance, a contract and a settlement path, otherwise it is refused (the unpaid amount stays unpaid)."""
    def __init__(self): self.b = {}
    def set(self, h, c, x): self.b[(h, c)] = x
    def get(self, h, c): return self.b.get((h, c), 0.0)
    def exchange(self, holder, give_ccy, give_amt, cp, get_ccy, get_amt, contract=False, path=False, tol=1e-12):
        if give_ccy == get_ccy: raise ValueError("same currency")
        if "UNIDENTIFIED" in (give_ccy, get_ccy): raise PermissionError("CURRENCY_UNIDENTIFIED")
        if not (cp and contract and path): raise PermissionError("NO_CONFIRMED_COUNTERPARTY_CONTRACT_PATH")
        if self.get(holder, give_ccy) + tol < give_amt or self.get(cp, get_ccy) + tol < get_amt: raise ValueError("INSUFFICIENT_FUNDS")
        self.b[(holder, give_ccy)] = self.get(holder, give_ccy) - give_amt; self.b[(holder, get_ccy)] = self.get(holder, get_ccy) + get_amt
        self.b[(cp, get_ccy)] = self.get(cp, get_ccy) - get_amt; self.b[(cp, give_ccy)] = self.get(cp, give_ccy) + give_amt
        return True

def reinvested_earnings_entries(x, domestic, instrument="DIRECT"):
    """Non-cash income: the domestic direct investor's asset and the foreign enterprise's liability rise together, once.  No deposit moves; never household cash."""
    if domestic == "HH": raise PermissionError("REINVESTED_EARNINGS_NOT_HOUSEHOLD_CASH")
    return [(domestic, instrument, "A", x), ("ROW", instrument, "L", x)]

def iip_roll(open_, transactions, valuation, other):
    return open_ + transactions + valuation + other

def iip_reconcile(open_, transactions, valuation, other, reported_close):
    c = iip_roll(open_, transactions, valuation, other); return dict(close=c, discrepancy=reported_close - c)

def bop_identity(ca, ka, fa):
    """Convention: fa = net acquisition of foreign financial assets minus net incurrence of liabilities (net lending).  CA + KA - FA + EO = 0.
    Net errors and omissions is what remains; it is reported, never forced to zero and never filled with a fund."""
    return dict(eo=-(ca + ka - fa))

def fx_valuation_effect(ccy_assets, ccy_liabs, yen_change):
    """yen_change>0 = yen appreciation; foreign-currency assets lose and liabilities gain yen value.  Non-cash."""
    return dict(niip_change=-(ccy_assets - ccy_liabs) * yen_change, cash_change=0.0)

def counter_entries(payer, payee, x): return [(payer, "DEP", "A", -x), (payee, "DEP", "A", x)]
def trade_credit_entries(x, creditor, debtor): return [(creditor, "TRADE", "A", x), (debtor, "TRADE", "L", x)]
def trade_credit_repay_entries(x, creditor, debtor): return counter_entries(debtor, creditor, x) + [(creditor, "TRADE", "A", -x), (debtor, "TRADE", "L", -x)]

class FlowRegister:
    def __init__(self): self.items = {}
    def register(self, key, channel, amount):
        if key in self.items: raise RuntimeError(f"DOUBLE_COUNT_REJECTED {key} already in {self.items[key][0]}")
        self.items[key] = (channel, amount); return True

def authority_check(authority):
    if not authority: raise PermissionError("UNAUTHORISED_SETTLEMENT")
    return True
Session = F.Session
