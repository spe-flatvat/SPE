"""Pure functions: (A) corporate investment nominal->real conversion, replacement/expansion split, capital update;
(B) government surplus fund per scope with carry-forward and trial/commit/discard.
Units: one consistent unit chosen by the caller.  Defaults reproduce the existing behaviour (NATIVE conversion; surplus not booked = OFF).
Nothing creates deposits, credit or income; unspent budget stays with the firm; uncovered financing need is never an asset;
no automatic spending, repayment or cross-scope transfer."""
from math import fsum

# ---------------- (A) investment ----------------
def convert_nominal_to_real(amount, price, unit="NOMINAL"):
    """Single conversion only: an amount already tagged REAL is rejected (double real-isation guard)."""
    if unit != "NOMINAL": raise ValueError("amount is not NOMINAL: converting twice")
    if price is None or price <= 0 or amount is None or amount < 0: raise ValueError("price/amount")
    return amount / price

def price_for_capital(p_gdp, p_investment=None):
    """Investment-goods price if identified, else the GDP deflator as a labelled PROXY (never silently)."""
    if p_investment is not None:
        if p_investment <= 0: raise ValueError("price")
        return p_investment, "IDENTIFIED"
    if p_gdp is None or p_gdp <= 0: raise ValueError("price")
    return p_gdp, "PROXY_GDP_DEFLATOR"

def real_formation(budget_nominal, price, mode="NATIVE", real_authorized=None, base_price=None):
    """NATIVE: budget/price (existing).  CAPPED: also limited by the real amount authorised by the decision; the unspent nominal amount stays
    with the firm (no new money).  BASE_PRICE: budget/base_price (diagnostic only, the CF1 convention)."""
    if budget_nominal is None or budget_nominal < 0 or price is None or price <= 0: raise ValueError("input")
    if mode == "NATIVE": f = budget_nominal / price
    elif mode == "CAPPED":
        if real_authorized is None or real_authorized < 0: raise ValueError("authorised amount required")
        f = min(budget_nominal / price, real_authorized)
    elif mode == "BASE_PRICE":
        if base_price is None or base_price <= 0: raise ValueError("base price required")
        return dict(formation=budget_nominal / base_price, spent=budget_nominal, unspent=0.0)
    else: raise ValueError(mode)
    spent = f * price
    return dict(formation=f, spent=spent, unspent=budget_nominal - spent)

def investment_split(formation, depreciation):
    """Replacement = what covers depreciation; expansion = excess; shortfall = depreciation not covered."""
    if formation < 0 or depreciation < 0: raise ValueError("negative")
    return dict(replacement=min(formation, depreciation), expansion=max(formation - depreciation, 0.0), shortfall=max(depreciation - formation, 0.0))

def capital_update(opening, formation, depreciation):
    c = opening + formation - depreciation
    if c < 0: raise ValueError("negative capital")
    return c

def formation_effects(inv_s, p_s, inv_b, p_b):
    """Real-formation difference F_s - F_b split exactly into nominal-volume (at base price) and price effects: dI/P_b + I_s (1/P_s - 1/P_b)."""
    for v in (inv_s, p_s, inv_b, p_b):
        if v is None or v != v: return None
    vol = (inv_s - inv_b) / p_b; pri = inv_s * (1 / p_s - 1 / p_b)
    return dict(volume=vol, price=pri, total=inv_s / p_s - inv_b / p_b)

def coverage(formation, depreciation):
    return None if depreciation <= 0 else formation / depreciation

# ---------------- (B) government surplus fund ----------------
SCOPES = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")
class SurplusFund:
    """Per-scope surplus stock.  accrue(kind='SURPLUS') adds; kind 'UNCOVERED' (financing need not met) is rejected as an asset.
    use() needs an explicit authorisation (None = automatic spending/repayment: forbidden).  One commit per year; trial/discard."""
    def __init__(self, opening=None):
        self.stock = {s: 0.0 for s in SCOPES}; self.years = set()
        for s, v in (opening or {}).items():
            if s not in SCOPES or v < 0: raise ValueError("opening")
            self.stock[s] = v
    def trial(self): return _Trial(self)
class _Trial:
    def __init__(self, fund): self.F = fund; self.acc = {}; self.use_ = {}; self.keys = set(); self.open = True
    def accrue(self, year, scope, amount, key, kind="SURPLUS"):
        if not self.open: raise RuntimeError("closed")
        if scope not in SCOPES: raise KeyError(scope)
        if kind != "SURPLUS": raise ValueError("only a realised surplus can be an asset; uncovered need is not")
        if amount is None or amount < 0 or amount != amount: raise ValueError("amount")
        if (year, scope, key) in self.keys: raise ValueError("duplicate source")
        self.keys.add((year, scope, key)); self.acc[scope] = self.acc.get(scope, 0.0) + amount
    def use(self, scope, amount, authorisation=None):
        if not self.open: raise RuntimeError("closed")
        if scope not in SCOPES: raise KeyError(scope)
        if amount < 0: raise ValueError("amount")
        if amount > 0 and authorisation is None: raise ValueError("automatic spending/repayment/transfer is forbidden")
        if amount > self.F.stock[scope] + self.acc.get(scope, 0.0) + 1e-12: raise ValueError("use exceeds stock")
        self.use_[scope] = self.use_.get(scope, 0.0) + amount
    def discard(self): self.acc = {}; self.use_ = {}; self.open = False
    def commit(self, year):
        if not self.open: raise RuntimeError("closed")
        if year in self.F.years: raise ValueError("year already committed")
        for s in SCOPES: self.F.stock[s] = self.F.stock[s] + self.acc.get(s, 0.0) - self.use_.get(s, 0.0)
        self.F.years.add(year); self.open = False
        return dict(self.F.stock)

def surplus_journal(scope, amount):
    """Counter-posting for a booked surplus: scope deposit DR / scope surplus reserve (net-asset memo) CR.  Sum is zero."""
    if scope not in SCOPES or amount < 0: raise ValueError("input")
    lines = [(f"{scope}.deposit", "DR", amount), (f"{scope}.surplus_reserve", "CR", amount)]
    if abs(sum(a if d == "DR" else -a for _, d, a in lines)) > 1e-12: raise RuntimeError("unbalanced")
    return lines

def debt_identity_residual(d_debt, pb, net_interest, drawdown, acquisition, uncovered, surplus):
    """Work's fixed sign convention: dDebt = -PB + net_interest - drawdown + acquisition - uncovered + surplus.  Residual = lhs - rhs (0 if closed)."""
    return d_debt - (-pb + net_interest - drawdown + acquisition - uncovered + surplus)
