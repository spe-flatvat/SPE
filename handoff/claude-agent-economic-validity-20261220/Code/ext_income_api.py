"""Pure functional API for Business Work: stock-linked external property income with holder attribution.
external_property_income(state, year, claims, params, os_total, profit_aftertax, table, holder_shares=None)
 -> (new_state, new_claims, noncash, records, attribution)
Never creates deposits, BOP funding, credit or receivable deletions. Reinvested earnings are non-cash (equity position increments)."""
import copy, hashlib, json
from ext_income import step, Params, new_state, load_table

CASH_ITEMS = ("direct_dividend", "direct_interest", "portfolio_bond_interest")
PRE = "property_income_external_"

def external_property_income(state, year, claims, params, os_total, profit_aftertax, table, holder_shares=None):
    st, rec = step(state, year, table, params, os_total, profit_aftertax)
    new = {}
    for r in rec:
        if r["item"] in CASH_ITEMS: new[(r["payer"], r["payee"], PRE + r["item"])] = r["accrual"]
    out = []; seen = set()
    for p, q, k, a in claims:
        key = (p, q, k)
        if key in new: out.append((p, q, k, new.pop(key))); seen.add(key)
        else: out.append((p, q, k, a))
    out += [(*k, a) for k, a in new.items()]
    noncash = []; attribution = {"income": {}, "equity_assets": {}, "equity_liabilities": {}}
    for r in rec:
        if r["item"] != "direct_reinvested": continue
        a = r["accrual"]
        if r["side"] == "credit":
            sh = (holder_shares or {})
            for h, w in sh.items():
                noncash.append(("ROW", h, PRE + "direct_reinvested", a * w)); attribution["equity_assets"][h] = attribution["equity_assets"].get(h, 0.0) + a * w
            rest = a * (1 - sum(sh.values()))
            noncash.append(("ROW", "CLR", PRE + "direct_reinvested", rest)); attribution["equity_assets"]["CLR"] = attribution["equity_assets"].get("CLR", 0.0) + rest
        else:
            noncash.append(("CLR", "ROW", PRE + "direct_reinvested", a)); attribution["equity_liabilities"]["CLR(issuer unidentified)"] = a
    # direct holder routing of cash dividends: cut the two existing legs by the same amount (no new money)
    if holder_shares:
        legs = {(p, q, k): a for p, q, k, a in out}
        div = [r for r in rec if r["side"] == "credit" and r["item"] == "direct_dividend"][0]["accrual"]
        for h, w in holder_shares.items():
            target = div * w; pool = ("CLR", h, "property_income_received"); src = ("ROW", "CLR", PRE + "direct_dividend")
            m = max(0.0, min(target, legs.get(pool, 0.0), legs.get(src, 0.0)))
            if m > 0:
                legs[pool] -= m; legs[src] -= m; legs[("ROW", h, PRE + "direct_dividend_holder")] = legs.get(("ROW", h, PRE + "direct_dividend_holder"), 0.0) + m
                attribution["income"][h] = attribution["income"].get(h, 0.0) + m
        out = [(*k, a) for k, a in legs.items() if a > 0]
    return st, out, noncash, rec, attribution

class Session:
    """same-opening trial / commit once / discard / rollover for the external-income state"""
    class DuplicateCommit(Exception): pass
    def __init__(self, state): self.state = copy.deepcopy(state); self.committed = []; self.last_hash = None
    def trial(self, year, *a, **k): return external_property_income(copy.deepcopy(self.state), year, *a, **k)
    def commit(self, year, *a, **k):
        if year in self.committed: raise Session.DuplicateCommit(year)
        if self.committed and year != self.committed[-1] + 1: raise ValueError("non-consecutive")
        r = external_property_income(copy.deepcopy(self.state), year, *a, **k); self.state = r[0]; self.committed.append(year); return r
    def discard(self, year): return None

def digest(obj): return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()
