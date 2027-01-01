"""Common financial market: demand -> supply -> approval/underwriting -> settlement from identified cash -> ledger commit.
Pure functions, default OFF, never called by native. Units: trillion JPY.
Forbidden and absent by construction: BOP residual funding, central-bank automatic underwriting, fictitious cash, arbitrary credit,
inter-scheme diversion. Observed composition is a reference and never forces an allocation."""
from math import isfinite
from hhasset import TrialLedger, balanced, foreign_demand  # reuse (Claude household delivery 3b4834bf, byte-identical copy)
ENABLED = False
TOL = 1e-12

def _amt(x):
    if x is None or not isfinite(x) or x < 0: raise ValueError("bad amount")
    return float(x)

def allocate(supply, orders):
    """One instrument. orders: dicts(buyer, approved, cash, priority). Effective demand = min(approved, cash).
    Lower priority number first (0 = already fixed acquisition); inside one priority class: pro rata to effective demand.
    Cash-capped buyers are not topped up by redistribution. Unmet is reported and never created."""
    s = _amt(supply); left = s; ex = {}; un = {}
    eff = {}
    for o in orders:
        a = _amt(o["approved"]); c = _amt(o["cash"]); eff[o["buyer"]] = (min(a, c), a, o["priority"])
    for p in sorted({v[2] for v in eff.values()}):
        grp = {b: v[0] for b, v in eff.items() if v[2] == p}; tot = sum(grp.values())
        f = 1.0 if tot <= left + TOL else left / tot
        for b, d in grp.items(): ex[b] = d * f
        left -= sum(ex[b] for b in grp)
        left = max(0.0, left)
    for b, v in eff.items(): un[b] = v[1] - ex[b]
    return dict(executed=ex, unmet=un, unmet_supply=left)

def bank_room(credit_cap, loans_used, securities_used):
    _amt(credit_cap); _amt(loans_used); _amt(securities_used)
    return max(0.0, credit_cap - loans_used - securities_used)

def bank_underwrite(request, room):
    r = _amt(request); m = _amt(room); u = min(r, m); return dict(underwritten=u, unmet=r - u)

def central_bank_auto_underwrite(amount): _amt(amount); return 0.0
def bop_residual_funding(amount): _amt(amount); return 0.0

def gov_issue_room(plan_issue, placed):
    p = _amt(plan_issue); q = _amt(placed)
    if q > p + TOL: raise ValueError("placed above plan")
    return p - q

def loan_entries(bank, borrower, amount):
    """Loan creates the borrower deposit (bank deposit liability); negative amount = repayment, destroys it."""
    if amount is None or not isfinite(amount): raise ValueError("bad amount")
    return [(bank, "LOAN", "A", amount), (borrower, "LOAN", "L", amount), (borrower, "DEP", "A", amount), (bank, "DEP", "L", amount)]

def securities_entries(kind, buyer, issuer, amount):
    a = _amt(amount)
    if kind == "NEW_ISSUE_CASH": return [(buyer, "DEP", "A", -a), (issuer, "DEP", "A", a), (buyer, "SEC", "A", a), (issuer, "SEC", "L", a)]
    if kind == "NEW_ISSUE_BANK_DEPOSIT": return [(buyer, "SEC", "A", a), (issuer, "DEP", "A", a), (issuer, "SEC", "L", a), (buyer, "DEP", "L", a)]
    if kind == "SECONDARY": return [(buyer, "DEP", "A", -a), (issuer, "DEP", "A", a), (buyer, "SEC", "A", a), (issuer, "SEC", "A", -a)]
    raise ValueError("kind")

def deposit_balances(entries):
    """Net deposit position per holder as asset-signed (liability shown negative)."""
    d = {}
    for h, i, s, x in entries:
        if i == "DEP": d[h] = d.get(h, 0.0) + (x if s == "A" else -x)
    return d

def no_negative_deposit(balances):
    for h, v in balances.items():
        if h != "BANK" and v < -TOL: raise ValueError("negative deposit " + h)
    return True

def run_round(instruments, supply, orders, cash, issuer):
    """Instruments are processed in the stated order; a buyer's identified cash is consumed across instruments (cash competition)."""
    cash_left = {b: _amt(v) for b, v in cash.items()}; executed = {}; unmet = {}; entries = []; supply_left = {}
    for ins in instruments:
        os_ = []
        for o in orders.get(ins, []):
            if o["buyer"] not in cash_left: raise KeyError(o["buyer"])
            os_.append(dict(buyer=o["buyer"], approved=o["approved"], cash=cash_left[o["buyer"]], priority=o["priority"]))
        r = allocate(supply[ins], os_); executed[ins] = r["executed"]; unmet[ins] = r["unmet"]; supply_left[ins] = r["unmet_supply"]
        for b, v in r["executed"].items():
            if v > 0:
                cash_left[b] -= v; entries += securities_entries("NEW_ISSUE_CASH", b, issuer[ins], v)
    return dict(executed=executed, unmet=unmet, supply_left=supply_left, cash_left=cash_left, entries=entries)

def foreign_execution(desired, currency, supply, basis):
    return foreign_demand(desired, currency, supply, basis)["executed"]

def observed_reference_forces_allocation(): return False
