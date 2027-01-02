"""SPE M-26a research module (not part of the formal engine).  Every switch unset = the base formulas.

Candidate correction (default OFF)
  SPE_M26A_TARGET_ALPHA=1  the supply-side target capital is inverted with the capital elasticity that the production
                           function actually uses (alpha_m under SPE_M25E_FIRM=1), not the formal 0.35.

Forced diagnostic shocks (never adoption candidates; SPE_M26A_YEAR = first shock year, default 2030)
  SPE_M26A_GOV=<trn>       government net fixed capital order + trn (nominal), shock year only
  SPE_M26A_TRANSFER=<trn>  government other_benefits + trn (nominal) with no named recipient (observed: goes to the
                           unidentified sector, not to households), shock year only
  SPE_M26A_ORDER=<trn>     business expansion investment order + trn (real), shock year only
  SPE_M26A_CREDIT=<x>      bank approval usable by business x x, from the shock year on
  SPE_M26A_OWNCASH=<x>     business own investment funds x x (unused cash stays as deposit), from the shock year on;
                           applied to the year-opening loan application and to the in-year funding plan
  SPE_M26A_OWNCASH_INYEAR=<x>  same factor on the in-year funding plan only: a shortfall the year-opening application
                           did not foresee
  SPE_M26A_TFP=<x>         technology level x (1+x), from the shock year on
"""
import os
from math import isfinite



def _num(name, default, lo, hi):
    raw = os.getenv("SPE_M26A_" + name, "")
    if raw == "":
        return default
    value = float(raw)
    if not isfinite(value) or not lo <= value <= hi:
        raise ValueError(("SPE_M26A_" + name + " out of range", value))
    return value


def _year():
    import M25E
    return int(M25E.CTX["year"])


def _first():
    return int(_num("YEAR", 2030, 2027, 2055))


def once(name, lo=-30.0, hi=30.0):
    value = _num(name, 0.0, lo, hi)
    return value if value and _year() == _first() else 0.0


def factor(name):
    value = _num(name, 1.0, 0.0, 3.0)
    return value if value != 1.0 and _year() >= _first() else 1.0


def technology(year, level):
    x = _num("TFP", 0.0, -0.05, 0.05)
    return level * (1.0 + x) if x and year >= _first() else level


def fiscal(year, rules):
    if year != _first():
        return
    gov, transfer = _num("GOV", 0.0, -30.0, 30.0), _num("TRANSFER", 0.0, -30.0, 30.0)
    if gov:
        rules["CENTRAL"]["net_fixed_capital"] += gov
    if transfer:
        rules["CENTRAL"]["other_benefits"] += transfer


def target_alpha(formal):
    raw = os.getenv("SPE_M26A_TARGET_ALPHA", "")
    if raw not in ("", "1"):
        raise ValueError("SPE_M26A_TARGET_ALPHA must be 1 or unset")
    if not raw:
        return formal
    import M25E
    return M25E.CTX["alpha_m"] if M25E.firm_on() else formal
