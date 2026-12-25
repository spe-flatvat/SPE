"""M24g: what the consumer-price factor does to the household NOMINAL consumption budget, and a price/volume record.  Default OFF.

SPE_HH_PRICE_RULE   "" (current: nominal desired = money target x price factor, i.e. the real quantity wanted is held)
                    "PARTIAL_05" (M24h diagnostic candidate: Q = Q0 (P/P0)^-0.5, so nominal = target x factor^0.5; 0.5 is not an estimate)
                    "NOMINAL_BUDGET" (candidate, a BEHAVIOUR assumption: the money target is spent as it is; the quantity bought moves instead)
                    The consumer price itself (and the tax on tax-inclusive purchases) is unchanged in both.
SPE_PRICE_AUDIT     "ON": write Price_Volume_Annual.csv from accepted values (observation only).
The engine measures real output as expenditure / GDP deflator; the consumer-price factor is not in that deflator.  The column
real_gdp_cpi_volume is an alternative MEASUREMENT (household market purchases deflated by deflator x factor); it is not fed back.
"""
import math
import os

COLUMNS = ("year", "policy", "rule", "money_target", "price_factor", "budget_factor", "desired_nominal", "financed_nominal", "market_nominal",
           "deflator", "cpi_index", "market_volume_model", "market_volume_cpi", "gdp_nominal", "real_gdp_model", "real_gdp_cpi_volume")


def rule():
    v = os.getenv("SPE_HH_PRICE_RULE", "")
    if v not in ("", "NOMINAL_BUDGET", "PARTIAL_05"): raise ValueError("SPE_HH_PRICE_RULE must be NOMINAL_BUDGET, PARTIAL_05 or unset")
    return v


def budget_factor(price_factor):
    r = rule()
    if r == "NOMINAL_BUDGET": return 1.0
    return math.sqrt(price_factor) if r == "PARTIAL_05" else price_factor


def enabled():
    v = os.getenv("SPE_PRICE_AUDIT", "")
    if v not in ("", "ON"): raise ValueError("SPE_PRICE_AUDIT must be ON or unset")
    return v == "ON"


def row(year, policy, price_factor, gross, deflator, accepted):
    g = accepted["gdp_nominal"]
    return dict(year=year, policy=policy, rule=rule() or "REAL_QUANTITY", money_target=accepted["HH_native_target"], price_factor=price_factor,
                budget_factor=budget_factor(price_factor), desired_nominal=accepted["HH_C_desired"], financed_nominal=accepted["HH_C_financed"],
                market_nominal=gross, deflator=deflator, cpi_index=deflator * price_factor, market_volume_model=gross / deflator,
                market_volume_cpi=gross / (deflator * price_factor), gdp_nominal=g, real_gdp_model=g / deflator,
                real_gdp_cpi_volume=(g - gross * (1.0 - 1.0 / price_factor)) / deflator)
