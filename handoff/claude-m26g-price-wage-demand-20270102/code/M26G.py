"""SPE M-26g research module (not part of the formal engine).  Every switch unset = the base formulas, bit for bit.

Research switches (default OFF, independent of each other)
  SPE_M26G_TAXREAL=1   the household's consumption target is set from income measured at the consumer price, so a
                       consumption-tax price change reaches the quantity bought:
                           target(t) = apc * p(t) * sum_i w_i Y(t-i)/p(t-i),   p includes the consumer tax factor f
                       and the extra "x f" of the base rule is dropped.
  SPE_M26G_DEFLHIST=1  past cash income is converted to the current price level before it is averaged
                       (p includes the GDP deflator d); without it the base averages nominal amounts of three years.
With both on, p = d x f.  The weights (0.5, 0.3, 0.2), the propensity and the funding limits are unchanged.

Diagnostic shocks (never adoption candidates; first year = SPE_M26A_YEAR, default 2030)
  SPE_M26G_VATPROBE=<x>   consumption-tax rates + x (standard and food), from the shock year on (SQ / N3 runs)
  SPE_M26G_COSTPROBE=<x>  external price shock: x added to the inflation input of the shock year only
  SPE_M26G_WAGEPROBE=<x>  compensation x (1+x), from the shock year on
"""
import os
from copy import deepcopy
from math import isfinite


def _on(name):
    raw = os.getenv(name, "")
    if raw not in ("", "1"):
        raise ValueError((name, "must be 1 or unset"))
    return raw == "1"


def _num(name, lo, hi, default=0.0):
    raw = os.getenv(name, "")
    if raw == "":
        return default
    value = float(raw)
    if not isfinite(value) or not lo <= value <= hi:
        raise ValueError((name, "out of range", value))
    return value


def taxreal():
    return _on("SPE_M26G_TAXREAL")


def deflhist():
    return _on("SPE_M26G_DEFLHIST")


def active():
    return taxreal() or deflhist()


def price(deflator, factor):
    """The price level used to compare incomes of different years under the switches that are on."""
    value = (deflator if deflhist() else 1.0) * (factor if taxreal() else 1.0)
    if not isfinite(value) or value <= 0.0:
        raise ValueError(("M26G price", deflator, factor))
    return value


def permanent(state, current, level, weights, average):
    """Average of cash income in constant prices, restated at this year's price level.  The history lives in the trial
    copy of the household state, like the nominal history of the base rule."""
    history = [current / level, *state.get("m26g_real_history", [])]
    state["m26g_real_history"] = history[:len(weights)]
    return level * average(history, weights)


def _first():
    return int(_num("SPE_M26A_YEAR", 2027, 2055, 2030))


def rate_probe(year, rate):
    x = _num("SPE_M26G_VATPROBE", -0.05, 0.05)
    return rate + x if x and rate is not None and year >= _first() else rate


def wage_probe(year):
    x = _num("SPE_M26G_WAGEPROBE", -0.05, 0.05)
    return 1.0 + x if x and year >= _first() else 1.0


def cost_probe(options):
    x = _num("SPE_M26G_COSTPROBE", -0.05, 0.05)
    if not x:
        return options
    options = deepcopy(options)
    options["inflation"][_first() - 2026] += x
    return options
