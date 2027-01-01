"""M24k: export order formation, export capacity sharing, consumption-to-investment shift and NPISH investment.
Every switch is default OFF.  Diagnostic assumptions, not estimates.

SPE_EXPORT_DEMAND   "" (current engine: export orders = base ratio x SAME-YEAR nominal GDP)
                    "VOLUME": real export orders = base-year real volume x (1+g)^(t-2026), g = SPE_EXPORT_GROWTH (default 0)
                    "PATH":   real export orders read from SPE_EXPORT_PATH_CSV (year,real_volume), common to all policies
                    In both, the yen price is the domestic producer deflator (exchange rate and foreign-price pass-through are
                    not identified); foreign price elasticity is zero.
SPE_EXPORT_SUPPLY   "" (export orders are filled first; private domestic demand takes all capacity rationing)
                    "SHARED": when capacity binds, exports and private domestic demand are filled in the same proportion.
SPE_SHIFT           "" (current rule: rationed replacement orders take capacity from consumption) | "NONE" (no shift)
SPE_NPISH_INV       "" (NPISH investment = base ratio x same-year nominal GDP)
                    "VOLUME": base-year real volume x investment price; cash settlement and arrears are unchanged.
Payment capacity of the rest of the world is not touched: orders are never removed for lack of cash.
"""
import csv
import math
import os

BASE_YEAR = 2026
BASE_REAL_GDP = 580.0   # the engine's 2026 anchor: nominal 600 at deflator 600/580


def _switch(name, allowed):
    v = os.getenv(name, "")
    if v not in ("",) + allowed:
        raise ValueError(f"{name} must be one of {allowed} or unset")
    return v


def demand():
    v = _switch("SPE_EXPORT_DEMAND", ("VOLUME", "PATH"))
    if v != "VOLUME" and os.getenv("SPE_EXPORT_GROWTH"):
        raise ValueError("SPE_EXPORT_GROWTH needs SPE_EXPORT_DEMAND=VOLUME")
    if (v == "PATH") != bool(os.getenv("SPE_EXPORT_PATH_CSV")):
        raise ValueError("SPE_EXPORT_PATH_CSV goes with SPE_EXPORT_DEMAND=PATH")
    return v


def supply():
    return _switch("SPE_EXPORT_SUPPLY", ("SHARED",))


def shift():
    return _switch("SPE_SHIFT", ("NONE",))


def npish_investment():
    return _switch("SPE_NPISH_INV", ("VOLUME",))


def _path():
    out = {}
    for r in csv.DictReader(open(os.environ["SPE_EXPORT_PATH_CSV"], encoding="utf-8")):
        y, v = int(r["year"]), float(r["real_volume"])
        if y in out or not math.isfinite(v) or v < 0:
            raise ValueError("bad export path")
        out[y] = v
    return out


def real_orders(year, base_ratio):
    """Policy-common real export orders; uses no model outcome of any year."""
    if demand() == "PATH":
        return _path()[year]
    g = float(os.getenv("SPE_EXPORT_GROWTH", "0"))
    return base_ratio * BASE_REAL_GDP * (1.0 + g) ** (year - BASE_YEAR)


def share(s, pool_private, exports):
    """Common fill ratio when exports join the rationed pool. s = private-only ratio, pool_private its denominator."""
    if not 0.0 < s < 1.0 or exports <= 0.0:
        return s
    return (s * pool_private + exports) / (pool_private + exports)


def shift_none(*_args, **_kwargs):
    return 0.0, 0.0, 0.0


def npish_volume(base_ratio):
    return base_ratio * BASE_REAL_GDP
