"""SPE M-26c research module (not part of the formal engine).  Every switch unset = the base formulas, bit for bit.

Research switches (default OFF, independent of each other)
  SPE_M26C_EXPECT=1     expected demand:
                          g_e(t) = w*g(t-1) + (1-w)*g_e(t-1)   (w = g_ema = 0.5; the base expression uses the same
                                                               realised growth twice, so it does not smooth)
                          the unmet demand passed to the investment rule is the part that lasted two years:
                          min(unmet(t-1), unmet(t-2))
  SPE_M26C_TARGET=<k>   target capital: the profit-side (user cost) target is set with an expected shortage premium
                          mu = k * ln(1 + min(0.3, lasting unmet / capacity)),   v -> v * (1 + mu)
                        k = expected annual relative price rise per unit of lasting excess demand.  Only the firm's
                        investment decision changes; no price, order, loan or delivery is forced.

Diagnostic shocks (never adoption candidates; first year = SPE_M26A_YEAR, default 2030)
  SPE_M26C_LAB=<x>          labour input x (1+x), from the shock year on
  SPE_M26C_PROBE_YEAR=<y>   first year of the existing household income probe (SPE_REAL_INCOME_PROBE, formal 2035)
  SPE_M26C_PROBE_PERSIST=1  the probe is paid every year from that year on
"""
import os
from math import isfinite, log

CTX = {}
BACKLOG_CAP = 0.3     # the same ceiling the existing backlog increment uses


def _num(name, default, lo, hi):
    raw = os.getenv(name, "")
    if raw == "":
        return default
    value = float(raw)
    if not isfinite(value) or not lo <= value <= hi:
        raise ValueError((name, "out of range", value))
    return value


def _on(name):
    raw = os.getenv(name, "")
    if raw not in ("", "1"):
        raise ValueError((name, "must be 1 or unset"))
    return raw == "1"


def expect_on():
    return _on("SPE_M26C_EXPECT")


def kappa():
    return _num("SPE_M26C_TARGET", None, 0.0, 2.0)


def active():
    return expect_on() or kappa() is not None


def _unmet(row):
    if "research_desired_volume" not in row:
        return 0.0
    return max(0.0, float(row["research_desired_volume"]) - float(row["research_realized_volume"]))


def open_year(year, annual):
    CTX.clear()
    one = _unmet(annual[-1])
    two = _unmet(annual[-2]) if len(annual) >= 2 else 0.0
    CTX.update(year=year, unmet_prior=one, lasting=min(one, two), capacity=float(annual[-1]["capacity"]))


def growth(st, year, weight, previous):
    if not expect_on():
        return weight * st.get("g", 0.0) + (1 - weight) * previous
    value = weight * st.get("g", 0.0) + (1 - weight) * st.get("ge_%d" % (year - 1), 0.0)
    st["ge_%d" % year] = value          # keyed by year: repeated trials of one year give the same value
    CTX["growth"] = value
    return value


def signal(value):
    """Investment signal (realised, orders, prior capacity, net return, anchor return)."""
    if value is None or not expect_on():
        return value
    return (value[0], value[0] + CTX["lasting"]) + tuple(value[2:])


def premium():
    k = kappa()
    if k is None:
        return 0.0
    return k * log(1.0 + min(BACKLOG_CAP, CTX["lasting"] / CTX["capacity"]))


def profit_target(capital, ratio, capacity, alpha):
    mu = premium()
    if mu:
        ratio = ratio * (1.0 + mu)
    return capital * (ratio * capacity / capital) ** (1.0 / (1.0 - alpha))


def trace(row):
    """Extra columns only when a switch is set (the base output layout is unchanged otherwise)."""
    if active():
        row.update(M26C_unmet_prior=CTX["unmet_prior"], M26C_lasting_unmet=CTX["lasting"],
                   M26C_premium=premium(), M26C_expected_growth=CTX.get("growth", ""))
    return row


def labor(year, value):
    x = _num("SPE_M26C_LAB", 0.0, -0.05, 0.05)
    return value * (1.0 + x) if x and year >= int(_num("SPE_M26A_YEAR", 2030, 2027, 2055)) else value


def probe_amount(year, amount):
    first = int(_num("SPE_M26C_PROBE_YEAR", 2035, 2027, 2055))
    return amount if (year >= first if _on("SPE_M26C_PROBE_PERSIST") else year == first) else 0.


def probe(year, rules, adapter):
    """The formal loop pays the probe only inside its 2035 branch; pay it in the other shock years here."""
    if year != 2035 and os.getenv("SPE_REAL_INCOME_PROBE") and hasattr(adapter, "income_amount"):
        rules["CENTRAL"]["other_benefits"] += adapter.income_amount(year)
