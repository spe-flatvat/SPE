"""SPE M-25c research investment rule (not part of the formal engine).  Every switch unset = the formal formulas.

Only the firm investment *decision* is changed.  Actual capacity, actual demand, funding screens, the authorised
envelope, supply rationing and the capital roll are untouched; nothing is forced to be invested or lent.

  SPE_M25C_NORMAL=1        target capital is set on normal capacity: the one-year disruption multiplier is excluded
  SPE_M25C_DAMAGE=1        capital destroyed this year no longer lowers the target, and capital still waiting for
                           reconstruction is excluded from the target gap (it is ordered once, by the recovery plan)
  SPE_M25C_SIGMA=<s>       elasticity of the target capital ratio to the relative capital price (formal = 1)
  SPE_M25C_EXPECT=DESIRED  expected demand from accepted desired volume (orders incl. unmet) of earlier years only;
                           the formal backlog increment is then off, so unmet demand is not counted twice
  SPE_M25C_PHI=<x>         adjustment speed (formal 0.1)        SPE_M25C_USTAR=<x>  normal utilisation (formal 0.95)
  Decision-only shocks (diagnostics; they change no actual flow or price):
  SPE_M25C_SHOCK_EXPECT=<x>  expected demand x (1+x)
  SPE_M25C_SHOCK_UC=<pt>     user cost of capital + pt (reference user cost UC_REF)
  SPE_M25C_SHOCK_RETURN=<x>  lagged net operating return x x
Information used: the current year's labour and technology (as the formal rule does) and accepted results of years
before the decision year.  No later result is read.
"""
import os

UC_REF = 0.0061 - 0.018 + 0.0735      # model loan rate - deflator trend + depreciation (reference point of the shock only)
ETA = 0.35
CTX = {}


def _num(name, lo, hi):
    v = os.getenv(name, "")
    if not v:
        return None
    x = float(v)
    if not lo <= x <= hi:
        raise ValueError((name, "out of range", x))
    return x


def _on(name):
    v = os.getenv(name, "")
    if v not in ("", "1"):
        raise ValueError((name, "must be 1 or unset"))
    return v == "1"


def active():
    return any(k.startswith("SPE_M25C_") and v for k, v in os.environ.items())


def open_year(year, caprow, backlog, annual):
    CTX.clear()
    CTX.update(year=year, disruption=caprow["disruption"], damage=caprow["damage"], backlog=backlog,
               desired=[a.get("research_desired_volume", a["real_gdp"]) for a in annual])


def adjust(v0, ratio, rel0, rel, capital, capacity, forecast, signal, bp):
    """Return (v, capacity for the target, expected demand, capital for the gap, normal use, speed, signal)."""
    sigma = _num("SPE_M25C_SIGMA", 0.0, 1.0)
    v = v0 * ratio * rel0 / rel if sigma is None else v0 * ratio * (rel0 / rel) ** sigma
    uc = _num("SPE_M25C_SHOCK_UC", -0.03, 0.05)
    if uc is not None:
        v *= (UC_REF / (UC_REF + uc)) ** (1.0 if sigma is None else sigma)
    cap_t, k_gap = capacity, capital
    if _on("SPE_M25C_NORMAL"):
        cap_t = cap_t / CTX["disruption"]
    if _on("SPE_M25C_DAMAGE"):
        cap_t = cap_t * (capital / (capital - CTX["damage"])) ** ETA
        k_gap = capital + CTX["backlog"]
    y = forecast
    mode = os.getenv("SPE_M25C_EXPECT", "")
    if mode not in ("", "DESIRED"):
        raise ValueError("SPE_M25C_EXPECT must be DESIRED or unset")
    if mode == "DESIRED":
        path = CTX["desired"]
        growth = 0.0
        for a, b in zip(path, path[1:]):
            growth = 0.5 * growth + 0.5 * (b / a - 1.0)
        y = path[-1] * (1.0 + growth)
        signal = None
    shock = _num("SPE_M25C_SHOCK_EXPECT", -0.2, 0.2)
    if shock is not None:
        y = y * (1.0 + shock)
    ret = _num("SPE_M25C_SHOCK_RETURN", 0.0, 3.0)
    if ret is not None and signal is not None:
        signal = tuple(signal[:3]) + (signal[3] * ret,) + tuple(signal[4:])
    u = _num("SPE_M25C_USTAR", 0.7, 1.0)
    phi = _num("SPE_M25C_PHI", 0.0, 1.0)
    return v, cap_t, y, k_gap, bp["u_star"] if u is None else u, bp["phi_e"] if phi is None else phi, signal


def trace(row, cap_t, y, k_gap, dep, share, phi, target):
    """Extra columns, only when a switch is set (the formal output layout is unchanged otherwise)."""
    if active():
        gross = (dep + phi * (target - k_gap)) * share
        row.update(M25C_target_capacity=cap_t, M25C_expected_demand=y, M25C_capital_for_gap=k_gap,
                   M25C_target=target, M25C_gross_wanted=max(0.0, gross),
                   M25C_expansion_wanted=max(0.0, gross - dep * share), M25C_recovery_backlog=CTX["backlog"])
    return row
