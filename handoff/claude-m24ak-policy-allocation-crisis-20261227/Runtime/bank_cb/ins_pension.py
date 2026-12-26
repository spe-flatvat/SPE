"""Insurance / private-pension income, benefit, reserve and finite investment functions (pure; trillion JPY).
Scope: insurance (FoF 141) and private pension funds (142).  Public social-security funds (SS_PEN/MED/LTC/OTH) are a different sector and are never touched here.
Cash flows (premium, benefit, admin, coupon) are separated from non-cash items (attributed investment income, pension-entitlement adjustment, valuation, reserve changes)."""
import fin_sector as F

CASH = {"PREMIUM_HH", "PREMIUM_EMPLOYER", "BENEFIT", "ADMIN", "COUPON_CASH", "PRINCIPAL_TXN"}
NONCASH = {"ATTRIBUTED_INCOME", "PENSION_ENTITLEMENT_ADJ", "VALUATION", "RESERVE_CHANGE"}

def is_cash(kind):
    if kind in CASH: return True
    if kind in NONCASH: return False
    raise ValueError("unknown flow kind " + kind)

class FlowRegister:
    """One economic item can be registered once: the same item (key) cannot enter household income, consumption, employer burden or government spending a second time."""
    def __init__(self): self.items = {}
    def register(self, key, channel, amount):
        if key in self.items: raise RuntimeError(f"DOUBLE_COUNT_REJECTED {key} already in {self.items[key][0]}")
        self.items[key] = (channel, amount); return True

def pension_entitlement_adjustment(net_contributions, benefits):
    """SNA convention: entitlement adjustment = net contributions - benefits (non-cash; never household cash income)."""
    return net_contributions - benefits

def reserve_change(premium, attributed_income, benefit_due, valuation_attributed=0.0):
    return premium + attributed_income - benefit_due + valuation_attributed

def year_liquidity(liquid_open, premium, benefit_due, admin, coupon, floor):
    """Contractual payments first (benefits, then administration) from confirmed liquidity (opening liquid + premium + coupon); the
    unpaid part is retained as a payable (no bank credit, no asset sale); investable = surplus above the liquidity floor."""
    avail = max(0.0, liquid_open) + max(0.0, premium) + max(0.0, coupon)
    bp = min(benefit_due, avail); avail -= bp
    ap = min(admin, avail); avail -= ap
    return dict(benefit_paid=bp, admin_paid=ap, unpaid_benefit=benefit_due - bp, unpaid_admin=admin - ap, liquid_after_payments=avail, investable=max(0.0, avail - floor))

def allocate(investable, requests):
    out, left = F.shared_budget(investable, requests); return [a for _, a in out], left

def sell_holding(holding, buyer_budget, settlement_path):
    """A holding is sold only to a finite buyer with confirmed funds and a settlement path."""
    if not settlement_path: return 0.0
    return max(0.0, min(holding, buyer_budget))

def forbid_bank_credit(*_a, **_k): raise PermissionError("AUTOMATIC_BANK_CREDIT_FOR_INSURER_FORBIDDEN")

# ---- double-entry builders (instruments: DEP, CUSTODY (claim on bank), BOND, FUND (policy claim/reserve), EQ) ----
def premium_entries(x, payer="HH", ins="INS"):
    return [(payer, "DEP", "A", -x), (ins, "DEP", "A", x), (payer, "FUND", "A", x), (ins, "FUND", "L", x)]
def benefit_entries(x, payee="HH", ins="INS"):
    return [(ins, "DEP", "A", -x), (payee, "DEP", "A", x), (payee, "FUND", "A", -x), (ins, "FUND", "L", -x)]
def attributed_income_entries(x, holder="HH", ins="INS"):      # non-cash: investment income credited to policy reserves
    return [(holder, "FUND", "A", x), (ins, "FUND", "L", x)]
def purchase_from_custody_entries(x, ins="INS", bank="BANK", gov="GOV"):
    return [(ins, "CUSTODY", "A", -x), (ins, "BOND", "A", x), (bank, "CUSTODY", "L", -x), (bank, "DEP", "L", x), (gov, "DEP", "A", x), (gov, "BOND", "L", x)]
def valuation_entries(v, ins="INS"):                             # non-cash: bond value and own funds only
    return [(ins, "BOND", "A", v), (ins, "EQ", "L", v)]

Session = F.Session

def benefit_due_entries(x, payee="HH", ins="INS"):               # recognise a due benefit: reserve falls, payable/receivable arise (cash separately)
    return [(payee, "FUND", "A", -x), (ins, "FUND", "L", -x), (payee, "RECV", "A", x), (ins, "PAYABLE", "L", x)]
def benefit_pay_entries(dep, cust, payee="HH", ins="INS", bank="BANK"):
    e = []
    x = dep + cust
    if dep: e += [(ins, "DEP", "A", -dep), (payee, "DEP", "A", dep)]
    if cust: e += [(ins, "CUSTODY", "A", -cust), (payee, "DEP", "A", cust), (bank, "CUSTODY", "L", -cust), (bank, "DEP", "L", cust)]
    return e + [(payee, "RECV", "A", -x), (ins, "PAYABLE", "L", -x)]
def purchase_entries(dep, cust, ins="INS", bank="BANK", gov="GOV"):
    e = []
    x = dep + cust
    if dep: e += [(ins, "DEP", "A", -dep), (gov, "DEP", "A", dep)]
    if cust: e += [(ins, "CUSTODY", "A", -cust), (bank, "CUSTODY", "L", -cust), (bank, "DEP", "L", cust), (gov, "DEP", "A", cust)]
    return e + [(ins, "BOND", "A", x), (gov, "BOND", "L", x)]
def coupon_entries(c, ins="INS", bank="BANK", gov="GOV"):       # Work's existing custody route: government deposit -> insurer custody claim on the bank
    return [(gov, "DEP", "A", -c), (bank, "DEP", "L", -c), (ins, "CUSTODY", "A", c), (bank, "CUSTODY", "L", c)]
