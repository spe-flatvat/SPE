"""FIN balance-sheet roll: capital / liquidity capacity, deposit creation vs own settlement assets, recoveries, explicit funding, securities sales.
Pure functions, trn JPY.  State keys: equity, reserves (own settlement-asset proxy, NOT an interbank settlement balance), deposits (customer deposits), loans_dom, bonds,
ext_claims, other_liab, borrowing, encumbrance (leak memo).  Assets = loans_dom + bonds + ext_claims + reserves (+ equity-funded other items kept in other_liab)."""
from copy import deepcopy
INF = float("inf")
P0 = dict(k_min=0.0371, liq_min=0.15, leak=0.05)
def _need(c, m):
    if not c: raise ValueError(m)
def assets(s): return s["loans_dom"] + s["bonds"] + s["ext_claims"] + s["reserves"]
def balance_gap(s): return assets(s) - (s["deposits"] + s["equity"] + s["other_liab"] + s["borrowing"])
def capacity(s, p=None):
    p = {**P0, **(p or {})}; a = assets(s)
    cap_capital = max(0.0, s["equity"] / p["k_min"] - a) if p["k_min"] > 0 else INF
    free = s["reserves"] - s["encumbrance"] - p["liq_min"] * s["deposits"]
    cap_liq = max(0.0, free) / (p["leak"] + p["liq_min"]) if (p["leak"] + p["liq_min"]) > 0 else INF
    return dict(cap_capital=cap_capital, cap_liquidity=cap_liq, free_liquidity=free, numerator_liq=s["reserves"] - s["encumbrance"], denominator_liq=p["liq_min"] * s["deposits"],
                shared=min(cap_capital, cap_liq), binding="liquidity" if cap_liq <= cap_capital else "capital")
def shared_allocate(cap, requests):
    """Ordered requests share one capacity; nothing is used twice."""
    rem, out = max(cap, 0.0), {}
    for name, amt in requests:
        _need(amt >= 0, "negative request"); q = min(amt, rem); out[name] = out.get(name, 0.0) + q; rem -= q
    return out
def create_deposits(s, q, kind, p=None, strict=True, leak_counter=None):
    """kind: DOMESTIC_LOAN or EXTERNAL_PURCHASE.  Asset +q, customer deposit +q.  The leak is an encumbrance (diagnostic constraint) unless an explicit counter account is given;
    a reserve draw without counter account is rejected."""
    p = {**P0, **(p or {})}; _need(kind in ("DOMESTIC_LOAN", "EXTERNAL_PURCHASE"), "kind"); _need(q >= 0, "negative")
    cap = capacity(s, p)["shared"]
    if strict: _need(q <= cap + 1e-9, "request exceeds shared capacity")
    o = deepcopy(s); o["deposits"] += q; o["encumbrance"] += p["leak"] * q
    if kind == "DOMESTIC_LOAN": o["loans_dom"] += q
    else: o["ext_claims"] += q
    if leak_counter is not None:
        _need(leak_counter >= p["leak"] * q - 1e-12, "counter account smaller than leak")   # settled outside, explicit
    return o
def receive_recovery(s, amount, p=None):
    """The debtor pays out of its customer deposit at FIN: claim -, deposit -; reserves unchanged; encumbrance released pro rata."""
    p = {**P0, **(p or {})}; _need(0 <= amount <= s["ext_claims"] + 1e-12 and amount <= s["deposits"] + 1e-12, "recovery outside balances")
    o = deepcopy(s); o["ext_claims"] -= amount; o["deposits"] -= amount; o["encumbrance"] = max(0.0, o["encumbrance"] - p["leak"] * amount)
    return o
def sell_securities(s, amount, buyer_headroom):
    """Sale of FIN securities to a non-bank buyer paying with deposits: bonds -, deposits -.  Needs an identified buyer headroom."""
    _need(buyer_headroom is not None and 0 <= amount <= min(buyer_headroom, s["bonds"]) + 1e-12 and amount <= s["deposits"] + 1e-12, "no identified buyer capacity")
    o = deepcopy(s); o["bonds"] -= amount; o["deposits"] -= amount; return o
def fund(s, amount, counterparty_available):
    """Explicit funding transaction: reserves +amount, borrowing +amount (a liability that must be repaid).  Rejected without an identified counterparty capacity."""
    _need(counterparty_available is not None and 0 <= amount <= counterparty_available + 1e-12, "no identified counterparty")
    o = deepcopy(s); o["reserves"] += amount; o["borrowing"] += amount; return o
def provision_expense(s, amount):
    """Non-cash credit-loss expense: equity down, the asset's carrying value down (external claims first); no reserve or deposit change."""
    _need(0 <= amount <= s["ext_claims"] + 1e-12, "provision outside carrying"); o = deepcopy(s); o["equity"] -= amount; o["ext_claims"] -= amount
    return o
def pay_dividend(own_cash, due, headroom):
    """Dividend limited by capital headroom and own settlement cash; the rest stays payable (an actual settlement shortage)."""
    paid = max(0.0, min(due, headroom, own_cash)); return dict(paid=paid, payable=due - paid)
def year_roll(s, flows=None):
    """OFF / empty flows returns an identical state."""
    if not flows: return deepcopy(s)
    o = deepcopy(s)
    for k, v in flows.items(): o[k] = o.get(k, 0.0) + v
    return o
def hh_position(deposits, floor, ext_claims, debt, share_cap):
    """Household liquidity: external claims are not cash equivalents; purchase headroom only from deposits above the necessary reserve."""
    _need(0 <= share_cap <= 1 and deposits >= 0, "invalid")
    liquid = max(0.0, deposits - floor)
    return dict(liquid=liquid, net_worth=deposits + ext_claims - debt, cash_equivalent=deposits, headroom=share_cap * liquid)
class Session:
    def __init__(self, state): self.state = deepcopy(state); self.done = {}
    def trial(self, year, fn, *a, **k): return dict(year=year, state=fn(self.state, *a, **k))
    def commit(self, t):
        if t["year"] in self.done: raise RuntimeError("duplicate commit %s" % t["year"])
        self.done[t["year"]] = True; self.state = deepcopy(t["state"]); return self.state
    def discard(self, t): return None
