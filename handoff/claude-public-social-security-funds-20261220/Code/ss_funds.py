"""Public social-security fund (scheme-level) functions (pure; trillion JPY).  Schemes: PEN (public pension), MED, LTC, OTH are separate sectors.
They are never mixed with private insurance / pension funds, never with each other, and their reserves are neither household free assets nor free government funds.
In-kind benefits are never household cash income.  Reserve drawdown needs (i) a legally usable reserve amount (default 0 = unconfirmed), (ii) a finite buyer with confirmed funds."""
import fin_sector as F

SCHEMES = ("PEN", "MED", "LTC", "OTH")
CASH_KINDS = {"contribution_hh", "contribution_employer", "gov_transfer", "investment_income_cash", "benefit_cash", "inkind_market_purchase", "inkind_nonmarket_purchase", "admin", "principal_txn", "reserve_sale_cash"}
NONCASH_KINDS = {"valuation", "entitlement_change", "reserve_change"}

def is_cash(kind):
    if kind in CASH_KINDS: return True
    if kind in NONCASH_KINDS: return False
    raise ValueError("unknown flow kind " + kind)

def household_cash_income(items):
    """Only cash benefits are household cash income; in-kind items passed here are rejected (never added to household cash)."""
    tot = 0.0
    for kind, amount in items:
        if kind.startswith("inkind"): raise PermissionError("INKIND_BENEFIT_IS_NOT_HOUSEHOLD_CASH_INCOME")
        if kind == "cash_benefit": tot += amount
    return tot

def forbid_cross_scheme(src, dst):
    if src != dst: raise PermissionError(f"CROSS_SCHEME_DIVERSION_FORBIDDEN {src}->{dst}")
    return True

class AssetRegister:
    """An asset is registered once under its owner scheme; a manager (e.g. GPIF) is a tag, not a second owner: no double count of entrusted assets."""
    def __init__(self): self.items = {}
    def register(self, asset_id, owner, manager=None, amount=0.0):
        if asset_id in self.items: raise RuntimeError(f"DOUBLE_COUNT_REJECTED {asset_id} already owned by {self.items[asset_id][0]}")
        self.items[asset_id] = (owner, manager, amount); return True

class FlowRegister:
    def __init__(self): self.items = {}
    def register(self, key, channel, amount):
        if key in self.items: raise RuntimeError(f"DOUBLE_COUNT_REJECTED {key} already in {self.items[key][0]}")
        self.items[key] = (channel, amount); return True

def scheme_year(open_dep, open_unpaid, inflows, benefit_cash, inkind, admin, floor=0.0, reserve_usable=0.0, buyer_budget=0.0):
    """Receipts and own deposit pay the scheme's obligations (cash benefits, in-kind purchases, admin; opening unpaid first).  Any shortfall may be met only
    from the scheme's own legally usable reserve and only up to a finite buyer budget; the rest is retained as unpaid.  Nothing is borrowed or created."""
    avail = max(0.0, open_dep) + max(0.0, inflows)
    due = open_unpaid + benefit_cash + inkind + admin
    paid_cash = min(due, avail); short = due - paid_cash
    draw = min(short, max(0.0, reserve_usable), max(0.0, buyer_budget)); paid = paid_cash + draw
    dep_close = avail - paid_cash
    return dict(due=due, paid=paid, paid_from_cash=paid_cash, draw=draw, unpaid_close=due - paid, dep_close=dep_close, investable=max(0.0, dep_close - floor), reserve_close=max(0.0, reserve_usable) - draw)

def valuation_effect(reserve, valuation): return dict(cash_change=0.0, reserve_after=reserve + valuation)

# ---- double entry ----
def contribution_entries(x, payer, scheme): return [(payer, "DEP", "A", -x), (scheme, "DEP", "A", x)]
def transfer_entries(x, scheme, gov="GOV"): return [(gov, "DEP", "A", -x), (scheme, "DEP", "A", x)]
def benefit_entries(x, scheme, payee="HH"): return [(scheme, "DEP", "A", -x), (payee, "DEP", "A", x)]
def inkind_purchase_entries(x, scheme, producer="NFC"): return [(scheme, "DEP", "A", -x), (producer, "DEP", "A", x)]
def reserve_sale_entries(x, scheme, buyer="FIN"):
    return [(scheme, "RESERVE", "A", -x), (scheme, "DEP", "A", x), (buyer, "RESERVE", "A", x), (buyer, "DEP", "A", -x)]
def unpaid_due_entries(x, scheme, payee="HH"): return [(payee, "RECV", "A", x), (scheme, "PAYABLE", "L", x), (scheme, "EQ", "L", -x), (payee, "EQ", "L", x)]
Session = F.Session
