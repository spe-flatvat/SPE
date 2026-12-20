"""External-claim ledger (claims on non-residents).  Pure functions, trn JPY nominal.
Each claim: origin_year, item, cls (TRADE_CREDIT | DIVIDEND_RECEIVABLE), debtor, holder, acquired_year, due_year (None = unknown),
face (outstanding contractual amount), provision (non-cash, diagnostic), legal_memo (legal claim kept after write-off), recovered_cum.
Rules: recovery needs debtor funds (source) and returns the unspent remainder; zero funds -> zero recovery; transfer changes the holder only
(national net external position unchanged, never counted as a new net acquisition); provision / valuation / write-off are non-cash;
no automatic yield on dividend receivables; interest only with an explicit contract basis; no forgiveness."""
from copy import deepcopy
EPS = 1e-12
def _need(c, m):
    if not c: raise ValueError(m)
def new_claim(origin_year, item, holder, face, debtor="ROW", acquired_year=None, due_year=None):
    _need(face >= 0, "negative face")
    return dict(origin_year=origin_year, item=item, cls="TRADE_CREDIT" if item == "exports" else "DIVIDEND_RECEIVABLE", debtor=debtor, holder=holder,
                acquired_year=origin_year if acquired_year is None else acquired_year, due_year=due_year, face=face, provision=0.0, legal_memo=face, recovered_cum=0.0)
def due_status(c, year):
    if c["face"] <= EPS: return "SETTLED"
    if c["due_year"] is None: return "UNKNOWN_DUE"
    return "NOT_YET_DUE" if year < c["due_year"] else ("DUE" if year == c["due_year"] else "PAST_DUE")
def transfer(c, new_holder):
    _need(new_holder != c["holder"], "same holder"); _need(c["face"] > EPS, "nothing to transfer")
    o = deepcopy(c); o["holder"] = new_holder
    return o, dict(kind="transfer", from_holder=c["holder"], to_holder=new_holder, amount=c["face"], national_net_external_change=0.0)
def recover(c, debtor_funds, cap=float("inf")):
    """Debtor pays out of its own funds; returns (claim, recovered, unspent_funds, entries).  entries: debtor funds -, holder funds +, claim -."""
    _need(debtor_funds >= -EPS and cap >= 0, "negative input")
    q = min(c["face"], max(debtor_funds, 0.0), cap)
    o = deepcopy(c); o["face"] -= q; o["recovered_cum"] += q; o["provision"] = min(o["provision"], o["face"])
    e = [("debtor_funds", c["debtor"], -q), ("holder_funds", c["holder"], q), ("claim", c["holder"], -q)]
    return o, q, max(debtor_funds, 0.0) - q, e
def recover_portfolio(claims, debtor_funds):
    """FIFO by origin year; the debtor's funds are used once (no double use)."""
    out, rec, rem = [], [], max(debtor_funds, 0.0)
    for c in sorted(claims, key=lambda x: (x["origin_year"], x["item"])):
        o, q, rem, _ = recover(c, rem); out.append(o); rec.append(q)
    return out, rec, rem
def set_provision(c, amount):
    """Diagnostic provision: non-cash, equity expense; the claim keeps its face."""
    _need(amount >= 0, "negative provision"); o = deepcopy(c); add = min(amount, o["face"] - o["provision"]); o["provision"] += add
    return o, dict(cash=0.0, equity_change=-add, net_carrying=o["face"] - o["provision"])
def write_off(c, amount):
    """Remove carrying amount: provision is used first, any excess hits equity; the legal claim stays as memo (debtor liability unchanged, no forgiveness)."""
    _need(0 <= amount <= c["face"] + EPS, "write-off outside balance"); o = deepcopy(c)
    use = min(amount, o["provision"]); extra = amount - use; o["provision"] -= use; o["face"] -= amount
    return o, dict(cash=0.0, extra_equity_hit=extra, legal_memo=o["legal_memo"], debtor_liability_change=0.0)
def revalue(c, factor):
    _need(factor >= 0, "negative factor"); carrying = c["face"] * factor
    return dict(kind="valuation", face=c["face"], carrying=carrying, valuation=carrying - c["face"], cash=0.0, income=0.0)
def accrue_interest(c, rate=None, basis=None):
    """Interest only with an explicit contract basis, never on dividend receivables, never by default."""
    if rate is None or not basis or c["cls"] == "DIVIDEND_RECEIVABLE": return 0.0
    return c["face"] * rate
def summary(claims, year):
    d = {}
    for c in claims:
        k = (c["holder"], c["cls"], due_status(c, year)); d[k] = d.get(k, 0.0) + c["face"]
    return d
