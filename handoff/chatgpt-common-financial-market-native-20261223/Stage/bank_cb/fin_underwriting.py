"""Government-bond underwriting capacity with explicit, separated constraints (pure functions, trillion JPY).
Order of the existing rule (verified on the fixed ledger): households/NFC -> banks (shared liquidity & capital pool) -> insurers/pensions (finite custody pool) -> unabsorbed.
The institutional issuance frame is an INPUT (never changed).  No central-bank automatic underwriting, no fund creation, no residual plug.
None = unidentified (never 0).  Counterfactual relaxations are labelled and can never be committed."""
import math
LIQ_MIN, LEAK, K_MIN = 0.15, 0.05, 0.0371     # model parameters of credit_choice (diagnostic assumptions, not observed)
LIQ_USE = LIQ_MIN + LEAK
TOL = 1e-9
class UnderwritingError(ValueError): pass

def _nn(x, name):
    if x is None or isinstance(x, bool) or not isinstance(x, (int, float)) or math.isnan(x) or x < 0: raise UnderwritingError(f"{name} invalid: {x!r}")

def free_liquidity(reserves, encumbered, liq_min, deposits, leak=LEAK):
    """Deposits are LIABILITIES requiring a reserve share; they are never free funds.  raw = R - encumbered - liq_min*D."""
    for k, v in (("reserves", reserves), ("encumbered", encumbered), ("liq_min", liq_min), ("deposits", deposits)): _nn(v, k)
    raw = reserves - encumbered - liq_min * deposits; free = max(0.0, raw)
    return dict(raw=raw, free=free, capacity=free / (leak + liq_min) if leak + liq_min > 0 else float("inf"))

def bank_order(requested, free_liq, free_cap, liq_use=LIQ_USE, cap_use=K_MIN):
    """Deposit-creating purchase: liquidity use liq_use and capital use cap_use per unit.  Approved = min(requested, free_liq/liq_use, free_cap/cap_use).
    Unknown capacity (None) -> unidentified (None), never silently 0 or unlimited."""
    _nn(requested, "requested")
    if free_liq is None or free_cap is None: return dict(approved=None, reason="UNIDENTIFIED", liq_used=None, cap_used=None, shortfall=None, required_liq=requested * liq_use, margin_liq=None)
    _nn(free_liq, "free_liq"); _nn(free_cap, "free_cap")
    q_l, q_c = free_liq / liq_use, (free_cap / cap_use if cap_use > 0 else float("inf"))
    take = max(0.0, min(requested, q_l, q_c))
    if take >= requested - TOL: reason = "APPROVED"
    else:
        lim = "LIQUIDITY" if q_l <= q_c else "CAPITAL"; reason = ("PARTIAL_" if take > TOL else "REJECT_") + lim
    return dict(approved=take, reason=reason, liq_used=take * liq_use, cap_used=take * cap_use, shortfall=requested - take, required_liq=requested * liq_use, margin_liq=free_liq - requested * liq_use)

def finite_pool_use(pool, demand):
    _nn(pool, "pool"); _nn(demand, "demand"); use = min(pool, demand); return use, pool - use

def nonadditivity(effect_both, effect_a, effect_b): return effect_both - effect_a - effect_b

def entries_for(buyer, q):
    """Double entry for a primary purchase.  FIN: deposit creation.  HH/NFC/INS: deposit (custody) transfer."""
    if q < 0: raise UnderwritingError("negative purchase")
    base = [("GOV", "BOND", "L", q), (buyer, "BOND", "A", q), ("GOV", "DEP", "A", q)]
    return base + ([("FIN", "DEP", "L", q)] if buyer == "FIN" else [(buyer, "DEP", "A", -q)])
def balanced(entries, tol=1e-9):
    a = sum(d for _, _, k, d in entries if k == "A"); l = sum(d for _, _, k, d in entries if k == "L"); return abs(a - l) <= tol

def underwrite_year(offer, hh_cap, nfc_cap, bank_free_liq, bank_free_cap, ins_pool, boj_authority=False, relax_bank=0.0, relax_ins=0.0):
    """One year of primary placement.  relax_* (extra capacity, in purchase units) make the result a COUNTERFACTUAL diagnostic (no entries)."""
    if boj_authority: raise UnderwritingError("AUTO_UNDERWRITING_FORBIDDEN")
    for k, v in (("offer", offer), ("hh_cap", hh_cap), ("nfc_cap", nfc_cap), ("ins_pool", ins_pool), ("relax_bank", relax_bank), ("relax_ins", relax_ins)): _nn(v, k)
    hh = min(hh_cap, offer); nfc = min(nfc_cap, offer - hh); R = offer - hh - nfc
    if bank_free_liq is None or bank_free_cap is None: raise UnderwritingError("bank capacity unidentified: placement not computable")
    b = bank_order(R, bank_free_liq + relax_bank * LIQ_USE, bank_free_cap + relax_bank * K_MIN)
    ins, ins_left = finite_pool_use(ins_pool + relax_ins, R - b["approved"])
    settled = hh + nfc + b["approved"] + ins; una = offer - settled
    cf = bool(relax_bank or relax_ins)
    ent = [] if cf else sum((entries_for(k, q) for k, q in (("HH", hh), ("NFC", nfc), ("FIN", b["approved"]), ("INS", ins)) if q > 0), [])
    return dict(offer=offer, hh=hh, nfc=nfc, bank=b["approved"], ins=ins, settled=settled, unabsorbed=una, bank_reason=b["reason"],
                bank_binding=b["reason"] != "APPROVED", ins_binding=una > TOL, counterfactual=cf, entries=ent, ins_pool_left=ins_left)

def unraised(above_frame, unabsorbed):
    """Unraised need = frame excess + market unabsorbed (kept separate, then added).  Never plugged."""
    _nn(above_frame, "above_frame"); _nn(unabsorbed, "unabsorbed"); return dict(frame=above_frame, market=unabsorbed, total=above_frame + unabsorbed, automatic_funding=0.0)

def gap_decomposition(debt_a, debt_b, pb_a, pb_b, unc_a, unc_b):
    """gap_t - gap_{t-1} = d(need) - d(uncovered); need_t = d(debt)_t + uncovered_t (annual flows).  A lower debt with higher uncovered is NOT an improvement."""
    rows, gap = [], debt_a[0] - debt_b[0]
    for t in range(1, len(debt_a)):
        na = debt_a[t] - debt_a[t-1] + unc_a[t]; nb = debt_b[t] - debt_b[t-1] + unc_b[t]
        dn, du = na - nb, unc_a[t] - unc_b[t]; gap += dn - du
        rows.append(dict(t=t, d_need=dn, d_unc=du, d_pb=pb_a[t] - pb_b[t], gap=gap))
    return rows

class UnderwritingLedger:
    """Annual trial/commit/discard.  Default OFF.  Counterfactual results cannot be committed; one commit per year."""
    def __init__(self, enabled=False): self.enabled = enabled; self.committed = {}; self._t = None
    def trial(self, year, result):
        if year in self.committed: raise UnderwritingError("year already committed")
        self._t = (year, result)
    def discard(self): self._t = None
    def commit(self):
        if self._t is None: raise UnderwritingError("no trial")
        y, r = self._t
        if r["counterfactual"]: raise UnderwritingError("COUNTERFACTUAL_CANNOT_BE_COMMITTED")
        if not balanced(r["entries"]): raise UnderwritingError("entries not balanced")
        if abs(sum(e[3] for e in r["entries"] if e[0] == "GOV" and e[1] == "BOND") - r["settled"]) > 1e-9: raise UnderwritingError("holdings not conserved")
        if not self.enabled: self._t = None; return False
        if y in self.committed: raise UnderwritingError("year already committed")
        self.committed[y] = r; self._t = None; return True
