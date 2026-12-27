"""Government-bond funding need / issuance / market absorption / holder allocation (pure functions, units: trillion JPY).
Separates: funding need, frame-limited offer, buyer orders, approved purchases, settled cash, unabsorbed offer, unraised need.
The existing fiscal issuance frame is an INPUT (never changed here).  No central-bank automatic underwriting; no fictitious funds."""
import credit_choice as CC

def funding_need(deficit, net_redemption=0.0, asset_drawdown=0.0, refinancing=None):
    """net need = deficit + net redemption - drawdown of existing assets (>=0).  Refinancing (rolled maturities) is a separate gross item;
    unknown (None) is kept as None -- net issuance and refinancing are never mixed."""
    net = max(0.0, deficit + net_redemption - asset_drawdown)
    return dict(net_need=net, refinancing=refinancing, gross_need=None if refinancing is None else net + refinancing)

def issue_plan(net_need, frame_cap):
    """Frame-limited offer.  The part above the frame is NOT issued (unraised by the frame), kept as shortfall."""
    offered = max(0.0, min(net_need, frame_cap)); return dict(offered=offered, above_frame=net_need - offered)

def order(buyer, funds, willing, authority=True, kind="PRIVATE", capacity_limit=None):
    """funds: CONFIRMED cash/deposit; willing: purchase wish (diagnostic); authority: legal/mandate basis; capacity_limit: shared FIN capacity."""
    return dict(buyer=buyer, funds=float(funds), willing=float(willing), authority=bool(authority), kind=kind, cap=capacity_limit)

def _entries(buyer, kind, q, issuer="GOV"):
    """Double-entry lines (sector, instrument, side A/L, delta).  Bank deposit creation vs deposit transfer are kept apart."""
    L = [(issuer, "BOND", "L", q), (buyer, "BOND", "A", q), (issuer, "DEP", "A", q)]
    if buyer == "FIN":   L.append(("FIN", "DEP", "L", q))                 # new deposit created; reserves unchanged
    elif buyer == "BOJ": L += [("BOJ", "RESERVES", "L", q), ("FIN", "RESERVES", "A", q), ("FIN", "DEP", "L", q)]   # only with explicit authority
    else:                L += [(buyer, "DEP", "A", -q)]                    # payment by existing deposits (transfer, no creation)
    return L

def balanced(entries, tol=1e-9):
    a = sum(d for s, i, k, d in entries if k == "A"); l = sum(d for s, i, k, d in entries if k == "L")
    return abs(a - l) <= tol

def settle_primary(offered, orders, rule="VOLUNTARY", priority=None):
    """VOLUNTARY: each buyer limited by min(willing, confirmed funds, capacity, remaining); buyers without authority/funds rejected.
    FORCED_RESIDUAL (control): FIN absorbs whatever remains (existing rule, kept as a comparator).  Returns settled, rejected, unabsorbed, entries."""
    rem = offered; settled = {}; rej = []; ent = []
    seq = sorted(orders, key=lambda o: (priority.index(o["buyer"]) if priority and o["buyer"] in priority else 99, o["buyer"]))
    for o in seq:
        b = o["buyer"]
        if b == "FIN" and rule == "FORCED_RESIDUAL": continue
        if b == "BOJ" and not o["authority"]: rej.append((b, "AUTO_UNDERWRITING_FORBIDDEN")); continue
        if not o["authority"]: rej.append((b, "NO_AUTHORITY")); continue
        if o["funds"] <= 0 and b != "FIN": rej.append((b, "NO_CONFIRMED_FUNDS")); continue
        q = min(o["willing"], rem, o["funds"] if b != "FIN" else float("inf"), o["cap"] if o["cap"] is not None else float("inf"))
        q = max(0.0, q)
        if q <= 0: rej.append((b, "NOT_WILLING_OR_NO_CAPACITY")); continue
        settled[b] = settled.get(b, 0.0) + q; rem -= q; ent += _entries(b, o["kind"], q)
    if rule == "FORCED_RESIDUAL" and rem > 0:
        settled["FIN"] = settled.get("FIN", 0.0) + rem; ent += _entries("FIN", "RESIDUAL", rem); rem = 0.0
    return dict(settled=settled, rejected=rej, unabsorbed=max(0.0, rem), entries=ent, raised=sum(settled.values()))

def shortfall(net_need, raised):
    """Unraised need = net need - raised (frame excess + unabsorbed).  Held as a shortfall; connection candidates are NOT adopted."""
    u = max(0.0, net_need - raised)
    return dict(unraised=u, candidates=("delay payment: record as unpaid payable (existing GOV unpaid route)", "expenditure postponement (policy decision, not made here)",
                                        "carry to next year's need (arrears of funding)"), automatic_funding=0.0)

def secondary_sale(holders, seller, buyer, q, buyer_funds):
    """Existing-bond trade at carrying value.  Issuer liability unchanged; no new deposit creation except via bank balance sheets (FIN seller: its deposit liability falls)."""
    q = max(0.0, min(q, holders.get(seller, 0.0), buyer_funds)); h = dict(holders); h[seller] = h.get(seller, 0.0) - q; h[buyer] = h.get(buyer, 0.0) + q
    ent = [(seller, "BOND", "A", -q), (buyer, "BOND", "A", q), (buyer, "DEP", "A", -q)]
    if seller == "FIN": ent.append(("FIN", "DEP", "L", -q))
    else: ent.append((seller, "DEP", "A", q))
    return dict(q=q, holders=h, entries=ent)

def coupon_flows(holders, coupon_rate):
    """Existing coupon on stock by holder (rate fixed by the contract/stock, NOT the new-issue evaluation yield)."""
    pay = {k: v * coupon_rate for k, v in holders.items() if v > 0}; return dict(pay=pay, total=sum(pay.values()))

def redeem(holders, q, gov_cash):
    """Pro-rata redemption of maturing stock paid from confirmed government cash only; the unpaid remainder stays outstanding (no cancellation)."""
    q = max(0.0, q); paid = min(q, max(0.0, gov_cash)); tot = sum(holders.values())
    h = {k: v - (paid * v / tot if tot > 0 else 0.0) for k, v in holders.items()}
    return dict(paid=paid, unpaid=q - paid, holders=h, pay_to={k: paid * v / tot for k, v in holders.items()} if tot > 0 else {})

def fin_voluntary(offer_left, other_cands, other_evals, gov_cand_cases, cap_liq, cap_capital, order="RETURN", mode="CENTRAL", fixed_order=None):
    """FIN voluntary purchase decided in the SAME capacity pool as domestic loans and external claims (credit_choice.allocate)."""
    g = CC.candidate("GOV", "GOV_BOND_BUY", offer_left, **gov_cand_cases["mid"]) if offer_left > 0 else None
    cands = list(other_cands); ev = dict(other_evals)
    if g is not None:
        cases = {k: CC.candidate("GOV", "GOV_BOND_BUY", offer_left, **v) for k, v in gov_cand_cases.items()}
        cands.append(cases["mid"]); ev["GOV"] = CC.decide(cases["mid"], cases, mode=mode)
    res, L, K = CC.allocate(cands, ev, cap_liq, cap_capital, order=order, fixed_order=fixed_order, mode=mode)
    gov = next((a for a in res if a["id"] == "GOV"), None)
    return dict(alloc=res, gov_approved=0.0 if gov is None else gov["approved"], gov_reason=None if gov is None else gov["reason"], left_liq=L, left_cap=K)

class Session:
    def __init__(self, on=True): self.on = on; self.committed = {}; self._t = None
    def trial(self, year, x): self._t = (year, x)
    def discard(self): self._t = None
    def commit(self):
        if not self.on: self._t = None; return False
        y, x = self._t
        if y in self.committed: raise RuntimeError(f"duplicate commit {y}")
        self.committed[y] = x; self._t = None; return True
