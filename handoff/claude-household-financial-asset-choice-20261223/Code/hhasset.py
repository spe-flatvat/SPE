"""Common household: savings, financial asset choice, domestic/foreign allocation. Pure, default OFF, never called by native. Units: trillion JPY.
Observed composition is a reference only (never forced). Expected return and valuation are not cash. Insurance/pension claims are not free cash."""
from math import isfinite
ENABLED = False

def _chk(*xs):
    for x in xs:
        if x is None or not isfinite(x) or x < 0: raise ValueError("bad amount")

def household_funds(opening_deposit, confirmed_income, living, debt_due, floor, order="DEBT_FIRST"):
    """Only the opening deposit (never negative) and CONFIRMED income are spendable. Contractual debt service first (baseline), then living, then the liquidity floor; the rest is investable."""
    if order not in ("DEBT_FIRST", "LIVING_FIRST"): raise ValueError("order")
    _chk(confirmed_income, living, debt_due, floor)
    if opening_deposit is None or not isfinite(opening_deposit): raise ValueError("bad amount")
    pool = max(0.0, opening_deposit) + confirmed_income
    if order == "DEBT_FIRST": d = min(debt_due, pool); l = min(living, pool - d)
    else: l = min(living, pool); d = min(debt_due, pool - l)
    left = pool - d - l; fk = min(floor, left)
    return dict(pool=pool, debt_paid=d, debt_unpaid=debt_due - d, living_paid=l, living_unpaid=living - l, floor_kept=fk, floor_shortfall=floor - fk, investable=left - fk)

def asset_scores(mu, sigma, rf, lam):
    _chk(rf, lam)
    return {k: max(0.0, mu[k] - rf - lam * sigma[k] ** 2) for k in mu}

def target_weights(scores):
    for v in scores.values(): _chk(v)
    tot = sum(scores.values())
    return {k: (v / tot if tot > 0 else 0.0) for k, v in scores.items()}

def reference_weights(stocks):
    _chk(*stocks.values()); tot = sum(stocks.values()); return {k: v / tot for k, v in stocks.items()}

def desired_purchases(investable, weights, invest_share):
    _chk(investable)
    if not (0.0 <= invest_share <= 1.0) or sum(weights.values()) > 1.0 + 1e-9: raise ValueError("share/weights")
    return {k: investable * invest_share * w for k, w in weights.items()}

def execute(desired, supply, approval, buyer_cash):
    """Per asset: min(desired, counterparty supply, approval); then limited by buyer cash pro rata. Unmet is reported, never created."""
    _chk(buyer_cash); ex = {}
    for k in desired:
        _chk(desired[k], supply[k], approval[k]); ex[k] = min(desired[k], supply[k], approval[k])
    tot = sum(ex.values()); f = min(1.0, buyer_cash / tot) if tot > 0 else 0.0
    ex = {k: v * f for k, v in ex.items()}; un = {k: desired[k] - ex[k] for k in desired}
    return dict(executed=ex, unmet=un, unmet_total=sum(un.values()))

def sell(holdings, requested, buyer_cash, basis):
    _chk(holdings, requested, buyer_cash)
    return min(holdings, requested, buyer_cash) if basis else 0.0

def insurance_free_cash(balance): _chk(balance); return 0.0

def expected_income(holding, rate):
    _chk(holding, rate); return dict(cash=0.0, memo=holding * rate)

def valuation(holding, rate):
    _chk(holding)
    if rate < -1.0: raise ValueError("rate")
    return dict(cash_change=0.0, holding_after=holding * (1.0 + rate))

def foreign_demand(desired, currency, supply, basis):
    """Demand is kept; execution only with supply, a currency and a settlement basis (otherwise limited STOP: demand only)."""
    _chk(desired, supply)
    if currency and basis and supply > 0: return dict(demand=desired, executed=min(desired, supply), status="EXECUTED")
    return dict(demand=desired, executed=0.0, status="LIMITED_STOP_DEMAND_ONLY")

def remaining_supply(total_supply, firm_fixed_acquisition):
    _chk(total_supply, firm_fixed_acquisition)
    if firm_fixed_acquisition > total_supply + 1e-12: raise ValueError("acquisition above supply")
    return total_supply - firm_fixed_acquisition

def purchase_entries(kind, buyer, other, amount):
    _chk(amount)
    if kind == "NEW_ISSUE": return [(buyer, "DEP", "A", -amount), (other, "DEP", "A", amount), (buyer, "SEC", "A", amount), (other, "SEC", "L", amount)]
    if kind == "SECONDARY": return [(buyer, "DEP", "A", -amount), (other, "DEP", "A", amount), (buyer, "SEC", "A", amount), (other, "SEC", "A", -amount)]
    raise ValueError("kind")

def balanced(entries):
    a = sum(x for _, _, s, x in entries if s == "A"); l = sum(x for _, _, s, x in entries if s == "L")
    return abs(a - l) < 1e-12

def close_deposit(opening, inflow, outflow, purchases):
    _chk(opening, inflow, outflow, purchases); c = opening + inflow - outflow - purchases
    if c < -1e-12: raise ValueError("negative deposit")
    return c

class TrialLedger:
    def __init__(self): self.ids = set(); self.pending = None; self.done = []
    def stage(self, ident, entries):
        if ident in self.ids: raise PermissionError("trial id already committed")
        self.pending = (ident, list(entries))
    def discard(self): self.pending = None
    def commit(self):
        if self.pending is None: raise ValueError("nothing staged")
        ident, e = self.pending; self.ids.add(ident); self.done.extend(e); self.pending = None
    def committed(self): return list(self.done)
