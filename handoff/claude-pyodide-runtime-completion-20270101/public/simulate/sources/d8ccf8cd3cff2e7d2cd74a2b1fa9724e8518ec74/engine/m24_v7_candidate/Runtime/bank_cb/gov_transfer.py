"""Pure functions: classification and counterparty structure of government payments / receipts.  Single unit.  None = unidentified (UNID).
A transaction is {payer, payee, nature, accrued, cash, key}.  Splitting replaces an existing transaction by identified parts: accrued and cash are conserved,
non-cash natures carry no cash, an identified part needs an evidence key, a removal of cash is declared and two-sided (payer and payee both reduced)."""
from math import fsum
NONCASH = {"CFC", "IMPUTED_CONTRIBUTION", "IMPUTED_RENT"}
NATURES = {"UNCLASSIFIED_OUTLAY", "WAGE", "INTERMEDIATE", "MARKET_INKIND", "NONMARKET_INKIND", "CASH_TRANSFER", "SUBSIDY", "CAPITAL_FORMATION", "CAPITAL_TRANSFER", "INTEREST",
           "PROPERTY_INCOME", "DIVIDEND", "SALES", "FINE", "OTHER_TRANSFER", "OTHER_REVENUE"} | NONCASH
HOLDERS = {"HH", "NFC", "FIN", "GOV", "SS", "ROW", "NPISH", "UNID", "LOCAL", "CENTRAL"}

def _payee(p): return "UNID" if p is None else p

def split_txn(txn, parts, existing_keys=(), removed_cash=0.0):
    """Replace txn by parts.  Returns a new list of transactions."""
    if removed_cash is None or removed_cash < 0: raise ValueError("removed cash must be non-negative")
    ka = fsum(p["accrued"] for p in parts)
    if abs(ka - txn["accrued"]) > 1e-9: raise ValueError("accrued not conserved")
    kc = fsum(p["cash"] for p in parts) + removed_cash
    if abs(kc - txn["cash"]) > 1e-9: raise ValueError("cash not conserved (removal must be declared)")
    seen = set(); out = []
    for p in parts:
        if p["nature"] not in NATURES: raise ValueError("unknown nature")
        if _payee(p["payee"]) not in HOLDERS: raise ValueError("unknown payee")
        if p["accrued"] < 0 or p["cash"] < 0 or p["cash"] > p["accrued"] + 1e-12: raise ValueError("cash must lie in [0, accrued]")
        if p["nature"] in NONCASH and p["cash"] > 0: raise ValueError("non-cash nature cannot carry cash")
        k = p.get("key")
        identified = p["nature"] != txn["nature"] or _payee(p["payee"]) != _payee(txn["payee"])
        if identified and not k: raise ValueError("identified part needs evidence")
        if k:
            if k in existing_keys or k in seen: raise ValueError("duplicate evidence / already booked")
            seen.add(k)
        out.append(dict(id=txn["id"], payer=p.get("payer", txn["payer"]), payee=_payee(p["payee"]), nature=p["nature"], accrued=p["accrued"], cash=p["cash"], key=k))
    if removed_cash > 0:
        nc = fsum(p["accrued"] for p in out if p["nature"] in NONCASH)
        if removed_cash > nc + 1e-9: raise ValueError("removal exceeds non-cash parts")
    return out

def deposit_effects(items):
    """Deposit change by holder: payer -cash, payee +cash.  Sum is zero by construction (moves between holders; no new deposits)."""
    e = {}
    for t in items:
        c = t["cash"]
        e[t["payer"]] = e.get(t["payer"], 0.0) - c; e[_payee(t["payee"])] = e.get(_payee(t["payee"]), 0.0) + c
    return e

def unpaid(items): return fsum(t["accrued"] - t["cash"] for t in items)
def unpaid_by_part(items): return [t["accrued"] - t["cash"] for t in items]

def consolidate(items, gg=("GOV", "SS", "LOCAL", "CENTRAL")):
    """Eliminate internal GG transfers; each needs both sides recorded."""
    out = []
    for t in items:
        if t["payer"] in gg and _payee(t["payee"]) in gg:
            if not (t.get("side_payer") and t.get("side_payee")): raise ValueError("one-sided internal transfer")
            continue
        out.append(t)
    return out

def inkind_split(total, nonmarket_share):
    """Split in-kind social transfers into (non-market, market) by an observed scope-specific share; None stays None."""
    if total is None or nonmarket_share is None: return None
    if not 0 <= nonmarket_share <= 1: raise ValueError("share")
    return (total * nonmarket_share, total * (1 - nonmarket_share))

class TransferLedger:
    """Year-once ledger with trial/commit/discard.  enabled=False (OFF): commit keeps the original transactions."""
    def __init__(self, enabled=False): self.enabled = enabled; self.years = {}; self.keys = set()
    def trial(self): return _T(self)
class _T:
    def __init__(self, L): self.L = L; self.items = {}; self.original = {}; self.k = set(); self.open = True
    def add_split(self, year, txn, parts, removed_cash=0.0):
        r = split_txn(txn, parts, existing_keys=self.L.keys | self.k, removed_cash=removed_cash)
        self.items.setdefault(year, []).extend(r); self.original.setdefault(year, []).append(dict(txn)); self.k |= {p["key"] for p in r if p.get("key")}
    def discard(self): self.open = False; self.items = {}; self.k = set()
    def commit(self, year=None):
        if not self.open: raise RuntimeError("closed")
        ys = [year] if year is not None else list(self.items)
        for y in ys:
            if y in self.L.years: raise ValueError("year already committed")
        self.open = False
        if year is None and not self.items: raise ValueError("nothing to commit")
        for y in ys:
            self.L.years[y] = (self.items.get(y, []) if self.L.enabled else self.original.get(y, []))
        if self.L.enabled: self.L.keys |= self.k
        return {y: self.L.years[y] for y in ys}
