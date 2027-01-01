"""Common risk-return choice and shared-capacity credit allocation for the FIN sector (pure functions, no I/O, no state).
Units: trillion JPY (amounts), per-year rates (fractions).  All parameters that are not observed are passed in explicitly as
finite diagnostic assumptions; nothing here embeds a domestic-first or external-excluding conclusion.
"""
import math
K_MIN, LIQ_MIN, LEAK = 0.0371, 0.15, 0.05
LIQ_USE = LIQ_MIN + LEAK          # 0.20 of free liquidity consumed per unit of deposit-creating purchase/loan
CAP_PER_UNIT_LIQ = 1.0 / LIQ_USE
KINDS = ("DOMESTIC_LOAN_NFC", "DOMESTIC_LOAN_HH", "EXTERNAL_CLAIM", "GOV_BOND_BUY")

def candidate(cid, kind, amount, *, price_ratio=1.0, coupon_rate=None, coupon_basis=False, maturity_years=None,
              scenarios=None, funding_rate=0.0, liquidity_use=None, capital_use=None, borrower_limit=None, creates_deposit=True):
    """scenarios: list of dicts {p, recovered, written_off, within_horizon(bool)} (p sums to 1); None => UNKNOWN (carry only)."""
    assert kind in KINDS and amount >= 0 and price_ratio > 0
    return dict(id=cid, kind=kind, amount=float(amount), price=price_ratio, coupon=coupon_rate, basis=bool(coupon_basis),
                maturity=maturity_years, scen=scenarios, f=funding_rate,
                liq=(LIQ_USE if creates_deposit else 0.0) if liquidity_use is None else liquidity_use,
                cap=K_MIN if capital_use is None else capital_use,
                limit=amount if borrower_limit is None else float(borrower_limit))

def evaluate(c, horizon=5):
    """Per unit of face, annual basis over `horizon`.  Principal recovery is never profit; coupon income needs a contractual basis;
    unknown due/recovery = carry cost only (neither zero risk nor confirmed loss).  Returns dict of per-unit-face quantities."""
    p = c["price"]; coupon = (c["coupon"] or 0.0) if c["basis"] else 0.0
    fund = c["f"] * p
    if c["scen"] is None:
        exp_rec = 0.0; exp_wo = 0.0; status = "UNKNOWN_RECOVERY"
    else:
        assert abs(sum(s["p"] for s in c["scen"]) - 1) < 1e-9
        exp_rec = sum(s["p"] * s["recovered"] for s in c["scen"] if s.get("within_horizon", True))
        exp_wo = sum(s["p"] * s["written_off"] for s in c["scen"]); status = "SCENARIOS"
    realised_gain = exp_rec * (1.0 - p)             # discount accretion only when recovered; principal itself is not profit
    realised_loss = exp_wo * p                      # carrying value written off
    profit_annual = coupon - fund + (realised_gain - realised_loss) / horizon
    cash_annual = coupon - fund + exp_rec * 1.0 / horizon   # expected cash incl. principal return (NOT profit)
    return dict(status=status, coupon=coupon, fund=fund, exp_recovered=exp_rec, exp_writeoff=exp_wo, profit_annual=profit_annual,
                cash_annual=cash_annual, per_liq=(profit_annual / c["liq"]) if c["liq"] > 0 else float("inf") if profit_annual > 0 else (0.0 if profit_annual == 0 else float("-inf")),
                worst_loss=exp_wo * p)

def decide(c, cases, hurdle=0.0, mode="CENTRAL", horizon=5):
    """cases: {'lo':assumption-substituted candidate,'mid':..,'hi':..} for the same id.  CENTRAL: mid >= hurdle; ROBUST: lo >= hurdle."""
    ev = {k: evaluate(v, horizon) for k, v in cases.items()}
    ref = ev["mid"] if mode == "CENTRAL" else ev["lo"]
    ok = ref["profit_annual"] >= hurdle - 1e-15 and (ref["profit_annual"] > 0 or hurdle < 0)
    return dict(id=c["id"], ok=ok, ev=ev, reason=("OK" if ok else ("NEGATIVE_EXPECTED_RETURN" if ref["profit_annual"] < 0 else "BELOW_HURDLE")))

def rank_key(score, worst_loss, maturity, cid):
    """Explicit tie rule: higher return per unit liquidity, then lower worst-case loss, then shorter KNOWN maturity (unknown last), then id."""
    return (-round(score, 12), round(worst_loss, 12), math.inf if maturity is None else maturity, cid)

def allocate(cands, evals, cap_liq, cap_capital, order="RETURN", fixed_order=None, hurdle=0.0, mode="CENTRAL"):
    """Shared-capacity allocation, no double use.  cands: list; evals: id->decision dict from `decide`.
    order: RETURN (rank by return per liquidity) | FIXED (use fixed_order list of kinds/ids, then rank_key within).
    Returns (decisions, remaining_liq, remaining_cap)."""
    live = []
    for c in cands:
        d = evals[c["id"]]; mid = d["ev"]["mid"]; ref = d["ev"]["mid" if mode == "CENTRAL" else "lo"]
        live.append((c, d, ref))
    def key(t):
        c, d, ref = t
        base = rank_key(ref["per_liq"], d["ev"]["lo"]["worst_loss"], c["maturity"], c["id"])
        if order == "FIXED":
            idx = fixed_order.index(c["kind"]) if c["kind"] in fixed_order else len(fixed_order)
            return (idx,) + base
        return base
    out = []; L = float(cap_liq); K = float(cap_capital)
    for c, d, ref in sorted(live, key=key):
        take = 0.0; reason = d["reason"]
        if not d["ok"] and order == "RETURN":
            reason = d["reason"]                       # declined by judgement (見送り)
        else:
            q = min(c["amount"], c["limit"])
            if c["liq"] > 0: q_l = L / c["liq"]
            else: q_l = q
            q_c = K / c["cap"] if c["cap"] > 0 else q
            take = max(0.0, min(q, q_l, q_c))
            if take >= c["amount"] - 1e-12: reason = "APPROVED"
            elif take > 0: reason = "PARTIAL_" + ("BORROWER_LIMIT" if q <= min(q_l, q_c) else ("LIQUIDITY" if q_l <= q_c else "CAPITAL"))
            else: reason = "REJECT_" + ("BORROWER_LIMIT" if q <= 0 else ("LIQUIDITY" if q_l <= q_c else "CAPITAL"))
            if not d["ok"] and order == "FIXED": reason += "|FIXED_ORDER_IGNORES_RETURN(" + d["reason"] + ")"
            L -= take * c["liq"]; K -= take * c["cap"]
        out.append(dict(id=c["id"], kind=c["kind"], requested=c["amount"], approved=take, reason=reason, score=ref["per_liq"], profit_annual=ref["profit_annual"],
                        exp_loss=ref["worst_loss"], liq_used=take * c["liq"], cap_used=take * c["cap"]))
    assert L >= -1e-9 and K >= -1e-9
    return out, L, K

def sale_value(q_sale, hh_headroom, sale_limit, coupon_rate, shadow_price_per_liq):
    """Government-bond sale (FIN->HH).  Releases LIQ_MIN*q/LIQ_USE = 0.75 q of shared capacity (deposits destroyed) at the cost of the
    forgone coupon (attributed to the HH holder).  Approve only if capacity shadow value beats the forgone coupon.  Finite: min(request, HH headroom, limit)."""
    q = max(0.0, min(q_sale, hh_headroom, sale_limit))
    release = q * LIQ_MIN / LIQ_USE
    forgone = q * coupon_rate
    value = release * shadow_price_per_liq
    return dict(q=q, capacity_released=release, forgone_income=forgone, capacity_value=value, approve=(q > 0 and value > forgone), net=value - forgone,
                hh_deposit_change=-q, fin_deposit_change=-q, hh_bond_change=q)

def shadow_price(alloc, cap_liq_before):
    """Per-unit-liquidity value of the marginal capacity: score of the best candidate NOT fully funded because of liquidity (else 0)."""
    cands = [a["score"] for a in alloc if a["reason"].startswith(("PARTIAL_LIQUIDITY", "REJECT_LIQUIDITY")) and a["profit_annual"] > 0]
    return max(cands) if cands else 0.0

def hh_securities_purchase(headroom, base_share, exp_ret_security, exp_ret_deposit, risk_ok=True):
    """Household security purchase intent: the 5 % diagnostic share is only *used* if the security's expected return is not below the
    deposit's; otherwise 0.  No behavioural coefficient is introduced: share is the caller's diagnostic control.  Asset transfer, not income."""
    if headroom <= 0 or not risk_ok or exp_ret_security < exp_ret_deposit: return 0.0
    return base_share * headroom

class Session:
    """trial / commit / discard of a year allocation; duplicate commit of the same year is rejected; OFF preserves the state."""
    def __init__(self, on=True): self.on = on; self.committed = {}; self._trial = None
    def trial(self, year, alloc): self._trial = (year, alloc)
    def discard(self): self._trial = None
    def commit(self):
        if not self.on: self._trial = None; return False
        y, a = self._trial
        if y in self.committed: raise RuntimeError(f"duplicate commit {y}")
        self.committed[y] = a; self._trial = None; return True
