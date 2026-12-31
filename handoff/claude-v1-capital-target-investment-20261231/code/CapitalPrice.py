"""Research switch: capital-goods price = common (domestic / imported) price x a relative-price drift.

Default OFF.  SPE_CAPITAL_PRICE=COMMON_RELATIVE replaces the fixed SNA-trend quote, which is detached
from the model's own domestic inflation, with

    quote_t = d_t^(1-mu) * (ANCHOR*(1+pi*)^(t-2026)*fx_t*shock_t)^mu * R^(t-2026)

d_t   model domestic (GDP) price level, already containing domestic inflation and price shocks
mu    imported share of capital goods (the model's economy-wide import coefficient; no
      capital-goods-specific share is identified)
pi*   reference foreign inflation used by the run (b103_external_reference)
fx_t  research exchange-rate level (1 unless SPE_FX_PPP / SPE_FX_BOP are set)
R     relative-price drift of gross fixed capital formation against GDP, SNA FY2014->FY2024
SPE_CAPITAL_RELATIVE=ZERO sets R=1; =LONG takes R from the calendar 1994->2024 window.  SPE_CAPITAL_IMPORT=OFF sets mu=0.
"""
import math
import os

MODE = os.getenv("SPE_CAPITAL_PRICE", "")
if MODE not in ("", "COMMON_RELATIVE"):
    raise ValueError("SPE_CAPITAL_PRICE must be COMMON_RELATIVE or unset")
RELATIVE = os.getenv("SPE_CAPITAL_RELATIVE", "SNA")
IMPORT = os.getenv("SPE_CAPITAL_IMPORT", "ON")
if RELATIVE not in ("SNA", "ZERO", "LONG") or IMPORT not in ("ON", "OFF"):
    raise ValueError(("capital price option", RELATIVE, IMPORT))

# Fiscal-year deflators, calendar 2020 = 100 (Cabinet Office SNA, FY2024 annual estimate).
GFCF_DEFLATOR = {2014: 97.4, 2024: 115.1}
GDP_DEFLATOR = {2014: 96.3, 2024: 109.5}


# Calendar-year levels (nominal / chained 2020 real x 100), SNA FY2024 annual estimate, tables fcm1n / fcm1rn.
GFCF_LONG = {1994: 109.8031, 2024: 114.0467}
GDP_LONG = {1994: 112.3652, 2024: 108.5128}


def drift():
    if RELATIVE == "ZERO":
        return 1.0
    if RELATIVE == "LONG":
        return ((GFCF_LONG[2024] / GFCF_LONG[1994]) / (GDP_LONG[2024] / GDP_LONG[1994])) ** (1.0 / 30.0)
    gfcf = (GFCF_DEFLATOR[2024] / GFCF_DEFLATOR[2014]) ** 0.1
    gdp = (GDP_DEFLATOR[2024] / GDP_DEFLATOR[2014]) ** 0.1
    return gfcf / gdp


def quote(year, anchor, domestic, import_share, reference_inflation, fx_level, shock_level):
    """Return (price, decomposition).  2026 equals the anchor by construction."""
    mu = import_share if IMPORT == "ON" else 0.0
    n = year - 2026
    imported = anchor * (1.0 + reference_inflation) ** n * fx_level * shock_level
    common = math.exp((1.0 - mu) * math.log(domestic) + mu * math.log(imported))
    relative = drift() ** n
    return common * relative, dict(CAP_domestic_price=domestic, CAP_import_price=imported, CAP_import_weight=mu,
                                   CAP_common_price=common, CAP_relative_drift=relative,
                                   CAP_price=common * relative, CAP_price_over_domestic=common * relative / domestic)
