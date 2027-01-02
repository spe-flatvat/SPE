"""SPE M-26m research module (not part of the formal engine).  Every switch unset = the base formulas, bit for bit.

Only the firm's investment *decision* changes.  The production function (public capital G keeps its contribution),
capacity, demand allocation, funding screens, supply rationing, delivery and the capital roll are untouched.

  SPE_M26M_SCOPE=PRIVATE   The firm compares its own business capital B with a target for business capital only.
                           target ratio     v_B = B0 / ((1 - s0) * base real GDP)      (same base year as v0)
                           gap capital      B (public G and NPISH N are not in the gap)
                           profit target    elasticity of market capacity to B:  alpha_B = alpha_m * B / (B + N + G)
                           recovery damage/backlog  B's share (damage is proportional to stocks in M-25e)
                           speed            phi applies to B's own gap; the business share .955 that the formal
                                            all-economy gap carried is not applied a second time.
  SPE_M26M_UCSIGMA=<s>     One elasticity s of the target capital ratio to the real user cost of private capital
                               v -> v0 * ... * (rel0 / rel) ** s * (uc_ref / uc_t) ** s
                               uc_t = max(UC_FLOOR, loan rate - expected inflation + delta_B)
                               pi_e(t) = .5 pi(t-1) + .5 pi_e(t-1), pi_e(2027) = reference trend
                           rel = capital goods price / deflator.  Only earlier accepted years are read.
                           The formal rule has elasticity 1 to rel and none to the interest/inflation part.
                           Not combined with SPE_M25C_SIGMA or SPE_M26I_REALUC.
  SPE_M26M_SHOCK_UC=<pt>   Diagnostic, decision only: user cost + pt from SPE_M26A_YEAR (default 2030) on.
                           v *= (uc_ref / (uc_ref + pt)) ** (s, or 1 without SPE_M26M_UCSIGMA)
"""
import os
from contextlib import contextmanager
from math import isfinite

LOAN_RATE = 0.0061      # model loan rate (fixed in the base)
TREND = 0.018           # reference deflator trend
UC_FLOOR = 0.02         # declared lower bound; hits are recorded
CTX = {}


def _num(name, lo, hi):
    raw = os.getenv(name, "")
    if raw == "":
        return None
    x = float(raw)
    if not isfinite(x) or not lo <= x <= hi:
        raise ValueError((name, "out of range", x))
    return x


def private():
    raw = os.getenv("SPE_M26M_SCOPE", "")
    if raw not in ("", "PRIVATE"):
        raise ValueError("SPE_M26M_SCOPE must be PRIVATE or unset")
    if raw:
        import M25E
        if not M25E.firm_on():
            raise ValueError("SPE_M26M_SCOPE needs SPE_M25E_FIRM=1")
    return raw == "PRIVATE"


def sigma():
    s = _num("SPE_M26M_UCSIGMA", 0.0, 1.0)
    if s is not None and (os.getenv("SPE_M25C_SIGMA", "") or os.getenv("SPE_M26I_REALUC", "")):
        raise ValueError("SPE_M26M_UCSIGMA cannot be combined with SPE_M25C_SIGMA or SPE_M26I_REALUC")
    return s


def shock():
    return _num("SPE_M26M_SHOCK_UC", -0.03, 0.05)


def active():
    return private() or sigma() is not None or shock() is not None


def open_year(year, annual):
    CTX.clear()
    if not active():
        return
    import M25E
    series = [float(a["defl"]) for a in annual if "defl" in a]
    expected = TREND
    for before, after in zip(series, series[1:]):
        expected = 0.5 * (after / before - 1.0) + 0.5 * expected
    delta = M25E.rates()["B"]
    raw = LOAN_RATE - expected + delta
    CTX.update(year=year, pi_e=expected, uc=max(UC_FLOOR, raw), uc_ref=LOAN_RATE - TREND + delta,
               floor=int(raw < UC_FLOOR), observations=len(series))


def scope(v0_formal, capital):
    """Return (v0, capital, alpha factor) for the firm rule."""
    if not private():
        return v0_formal, capital, 1.0
    import M25E
    held = M25E.CTX["kp"] - capital          # labour-saving stock already removed by M26D.productive
    b = M25E.CTX["B"] - held
    v0 = M25E.CTX["B0"] / ((1 - M25E.CTX["s0"]) * M25E.BASE_REAL_GDP)
    share_b = M25E.CTX["B"] / M25E.CTX["kp"]
    CTX.update(B=b, share_b=share_b, v0_private=v0)
    return v0, b, share_b


@contextmanager
def recovery_scope():
    """Damage and backlog restated on business capital while the target rule runs (restored afterwards)."""
    import M25C
    if not private():
        yield
        return
    saved = M25C.CTX["damage"], M25C.CTX["backlog"]
    M25C.CTX.update(damage=saved[0] * CTX["share_b"], backlog=saved[1] * CTX["share_b"])
    try:
        yield
    finally:
        M25C.CTX.update(damage=saved[0], backlog=saved[1])


def ratio(v, rel0, rel):
    """Apply the calibrated user-cost elasticity and the diagnostic shock to the target ratio."""
    if not active():
        return v
    s = sigma()
    multiplier = 1.0
    if s is not None:
        multiplier = (rel0 / rel) ** (s - 1.0) * (CTX["uc_ref"] / CTX["uc"]) ** s
        CTX["uc_multiplier"] = multiplier
        CTX["price_multiplier"] = (rel0 / rel) ** s
    pt = shock()
    if pt is not None:
        import M26A
        if CTX["year"] >= M26A._first():
            multiplier *= (CTX["uc_ref"] / (CTX["uc_ref"] + pt)) ** (1.0 if s is None else s)
    return v * multiplier


def trace(row, target, gap_capital, v, gross):
    if active():
        row.update(M26M_private=int(private()), M26M_target=target, M26M_gap_capital=gap_capital, M26M_ratio=v,
                   M26M_pi_expected=CTX["pi_e"], M26M_user_cost=CTX["uc"], M26M_uc_floor_hit=CTX["floor"],
                   M26M_rate_multiplier=CTX.get("uc_multiplier", 1.0), M26M_gross_wanted=gross)
    return row
