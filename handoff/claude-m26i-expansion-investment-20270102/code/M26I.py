"""SPE M-26i research module (not part of the formal engine).  Every switch unset = the base formulas, bit for bit.

  SPE_M26I_WEDGE_SUPPLY=1   The nominal supply envelope used by trade settlement includes the same consumer price
                            wedge that the capacity ceiling already adds (M24ae).  No tolerance or check is changed.
  SPE_M26I_REALUC=<w>       Target capital per unit of output reacts to the real user cost of capital:
                              v -> v * (uc_ref / uc_t) ** w
                              uc_t  = max(UC_FLOOR, loan rate - expected inflation + depreciation)
                              pi_e(t) = 0.5 * pi(t-1) + 0.5 * pi_e(t-1),  pi_e(2027) = reference trend
                            Only earlier accepted years are read.  Only the firm's investment decision changes.
                            The loan rate stays fixed, so this is a sensitivity, not a rate model.
  SPE_M26I_ALLOC=INVEST_FIRST
                            Contrast: inside the rationed private pool, firm capital orders are filled first and
                            consumption / housing share the remainder.  Total private delivery is unchanged.
"""
import os
from math import isfinite

LOAN_RATE = 0.0061      # model loan rate (fixed in the base)
TREND = 0.018           # reference deflator trend
DEPRECIATION = 0.0735   # same value as the M25C reference user cost
UC_REF = LOAN_RATE - TREND + DEPRECIATION
UC_FLOOR = 0.02         # declared lower bound; hits are recorded
CTX = {}


def realuc():
    raw = os.getenv("SPE_M26I_REALUC", "")
    if raw == "":
        return None
    w = float(raw)
    if not isfinite(w) or not 0.0 < w <= 1.0:
        raise ValueError(("SPE_M26I_REALUC out of range", w))
    return w


def invest_first():
    raw = os.getenv("SPE_M26I_ALLOC", "")
    if raw not in ("", "INVEST_FIRST"):
        raise ValueError("SPE_M26I_ALLOC must be INVEST_FIRST or unset")
    return raw == "INVEST_FIRST"


def wedge_supply():
    raw = os.getenv("SPE_M26I_WEDGE_SUPPLY", "")
    if raw not in ("", "1"):
        raise ValueError("SPE_M26I_WEDGE_SUPPLY must be 1 or unset")
    return raw == "1"


def open_year(year, annual):
    CTX.clear()
    if realuc() is None:
        return
    series = [float(a["defl"]) for a in annual if "defl" in a]
    expected = TREND
    for before, after in zip(series, series[1:]):
        expected = 0.5 * (after / before - 1.0) + 0.5 * expected
    CTX.update(year=year, pi_e=expected, uc=max(UC_FLOOR, LOAN_RATE - expected + DEPRECIATION),
               floor=int(LOAN_RATE - expected + DEPRECIATION < UC_FLOOR), observations=len(series))


def target_ratio(v):
    w = realuc()
    if w is None:
        return v
    CTX["multiplier"] = (UC_REF / CTX["uc"]) ** w
    return v * CTX["multiplier"]


def trace(row):
    if realuc() is not None:
        row.update(M26I_pi_expected=CTX["pi_e"], M26I_user_cost=CTX["uc"], M26I_uc_floor_hit=CTX["floor"],
                   M26I_ratio_multiplier=CTX["multiplier"], M26I_price_observations=CTX["observations"])
    return row
