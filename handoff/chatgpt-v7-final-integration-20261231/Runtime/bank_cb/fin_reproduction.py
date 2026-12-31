"""Pure functions: bank liquidity reproduction / loan-repayment accounting / insurer-pension custody pool.
Units trillion JPY.  None = unidentified (never zero-filled).  Default OFF.  No fund creation, no residual plug."""

class ReproductionError(Exception): pass

# ---- bank: free liquidity and sequential candidates -------------------------------------------------
def free_liquidity_screen(reserve_proxy, encumbered, liq_min, deposits):
    """free = reserve proxy - encumbered - liq_min * deposits.  Deposits are LIABILITIES, never free funds."""
    if None in (reserve_proxy, encumbered, liq_min, deposits): return None
    return reserve_proxy - encumbered - liq_min * deposits

def sequential_candidates(free_liq, free_cap, candidates, liq_cost, cap_cost, *, native=False):
    """candidates = [(id, requested)] in decision order; approved = min(requested, free_liq/liq_cost, free_cap/cap_cost); the pool is consumed.
    Returns list of dicts and the closing pool.  Nothing is added to the pool."""
    if None in (free_liq, free_cap, liq_cost, cap_cost): raise ReproductionError("UNIDENTIFIED pool or cost")
    out = []; fl, fc = free_liq, free_cap
    remaining_volume = free_cap / cap_cost
    for cid, req in candidates:
        if req < 0: raise ReproductionError("negative request")
        a_l = max(fl, 0.0) / liq_cost; a_c = max(fc, 0.0) / cap_cost
        if native:
            a_c = remaining_volume
        ap = max(0.0, min(req, a_l, a_c))
        approved_native = ap
        if req == 0 or ap >= req - 1e-12: reason = "APPROVED"; ap = req
        elif ap <= 1e-12: ap = 0.0; reason = "REJECT_LIQUIDITY" if a_l <= a_c else "REJECT_CAPITAL"
        else: reason = "PARTIAL_LIQUIDITY" if a_l <= a_c else "PARTIAL_CAPITAL"
        if native:
            ap = approved_native
            remaining_volume -= ap
        out.append(dict(id=cid, requested=req, approved=ap, shortfall=req - ap, reason=reason, required_liq=req * liq_cost,
                        free_liq_before=fl, free_liq_after=fl - ap * liq_cost, liq_used=ap * liq_cost))
        fl -= ap * liq_cost; fc -= ap * cap_cost
    return out, (fl, fc)

# ---- bank: loan / repayment accounting -----------------------------------------------------------
def loan_creation(amount, liq_min, leak):
    """Loan creates deposits (+amount) and loans (+amount); the settlement leak drains reserves; required reserve rises."""
    return dict(d_loans=amount, d_deposits=amount, d_reserves=-leak * amount, d_free_liquidity=-leak * amount - liq_min * amount)

def loan_repayment(amount, liq_min):
    """Repayment extinguishes deposits and loans.  Reserves do NOT rise automatically; free liquidity recovers only through the lower required reserve."""
    return dict(d_loans=-amount, d_deposits=-amount, d_reserves=0.0, d_free_liquidity=liq_min * amount)

def reserve_roll(reserve_open, bank_cash_flow, leak_memo):
    """Identity observed in the fixed Work output: close = open + cash flow - leakage memo."""
    if None in (reserve_open, bank_cash_flow, leak_memo): return None
    return reserve_open + bank_cash_flow - leak_memo

def deposit_roll(dep_open, created, destroyed, other_net):
    if None in (dep_open, created, destroyed, other_net): return None
    return dep_open + created - destroyed + other_net

def continuity(prior_close, open_, tol=1e-9):
    if prior_close is None or open_ is None: return None
    return abs(prior_close - open_) <= tol

# ---- insurer / pension custody pool (PRIVATE scope only) --------------------------------------------------
def investable(custody, floor, benefit_diag):
    if None in (custody, floor, benefit_diag): return None
    return max(custody - floor - benefit_diag, 0.0)

def insurer_purchase(inv, willing, remaining_offer):
    if None in (inv, willing, remaining_offer): return None
    return max(min(inv, willing, remaining_offer), 0.0)

def custody_roll(custody_open, coupon_paid, purchase, premium_cash=None, benefit_cash=None, scope="PRIVATE"):
    """close = open + coupon - purchase (+ identified premium cash - identified benefit cash).  Unidentified premium/benefit are NOT zero-filled:
    status shows UNIDENTIFIED_POLICY_CASH and the diagnostic proxies never enter the pool."""
    if scope != "PRIVATE": raise ReproductionError("public social-security reserves are not part of the private insurer pool")
    if None in (custody_open, coupon_paid, purchase): return None, "UNIDENTIFIED"
    c = custody_open + coupon_paid - purchase
    if premium_cash is None or benefit_cash is None: return c, "UNIDENTIFIED_POLICY_CASH"
    return c + premium_cash - benefit_cash, "IDENTIFIED_POLICY_CASH"

def nonadditivity(both, a, b): return both - a - b

# ---- year ledger -----------------------------------------------------------------------------------------
class ReproductionLedger:
    """trial / commit / discard; one commit per (series, year); duplicate rejection; continuity of opening to prior close; default OFF."""
    def __init__(self, enabled=False): self.enabled = enabled; self.committed = {}; self._t = None; self.closing = {}
    def trial(self, key, opening, entries, closing, counterfactual=False, boj_authority=False):
        if boj_authority: raise ReproductionError("AUTO_UNDERWRITING_FORBIDDEN")
        if key in self.committed: raise ReproductionError("year already committed")
        series, year = key
        prev = self.closing.get((series, year - 1))
        if prev is not None:
            for k, v in opening.items():
                if k in prev and v is not None and prev[k] is not None and abs(prev[k] - v) > 1e-9: raise ReproductionError(f"opening {k} != prior close")
        if abs(sum(e[1] for e in entries if e[2] == "DR") - sum(e[1] for e in entries if e[2] == "CR")) > 1e-9: raise ReproductionError("entries not balanced")
        self._t = (key, closing, counterfactual)
    def discard(self): self._t = None
    def commit(self):
        if not self.enabled or self._t is None: return False
        key, closing, cf = self._t
        if cf: raise ReproductionError("counterfactual cannot be committed")
        if key in self.committed: raise ReproductionError("duplicate commit")
        self.committed[key] = True; self.closing[key] = closing; self._t = None; return True
