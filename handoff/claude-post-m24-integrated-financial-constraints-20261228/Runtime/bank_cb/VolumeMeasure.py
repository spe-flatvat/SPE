"""M24h: constant-base-price volume measurement, observation only.  Default OFF.

SPE_VOLUME_MEASURE  "ON": write Volume_Measure_Annual.csv from accepted values.  Nothing is fed back into the solution.

The household market basket is the only expenditure component whose purchaser price carries the consumer-price factor
(price / 2026 price, net of the common deflator d).  The engine books a share m of those purchases as imports, so the basket
enters expenditure-side GDP with (1-m); that net part is valued at base prices, every other component stays at d:
    real_gdp_constant_price = (gdp_nominal - (1-m) * C * (1 - 1/factor)) / d
"""
import math
import os

COMPONENTS = (("owner_service", 1), ("HH_market_consumption", 1), ("C_npish", 1), ("HH_housing_inv", 1), ("I_firm", 1), ("I_gg", 1), ("I_npish", 1),
              ("G_cash", 1), ("G_noncash_cfc", 1), ("X", 1), ("M", -1))
COLUMNS = ("year", "policy", "behaviour", "price_factor", "deflator", "import_share", "market_consumption_nominal", "market_imports_nominal",
           "gdp_nominal", "gdp_components_residual", "unpaid_domestic_orders", "unpaid_household_orders", "price_wedge_in_gdp", "real_gdp_current", "real_gdp_constant_price",
           "gdp_deflator_current", "gdp_deflator_constant_price", "market_price_index", "market_volume_current", "market_volume_constant_price",
           "money_target", "desired_nominal", "financed_nominal", "unmet_nominal", "money_target_unspent", "disposable_income")


def enabled():
    v = os.getenv("SPE_VOLUME_MEASURE", "")
    if v not in ("", "ON"): raise ValueError("SPE_VOLUME_MEASURE must be ON or unset")
    return v == "ON"


def measure(gdp_nominal, market, import_share, factor, deflator, separated=False):
    """(price wedge inside nominal GDP, real GDP at constant base prices).  separated: imports are already booked ex tax (M24i)."""
    wedge = (1.0 if separated else 1.0 - import_share) * market * (1.0 - 1.0 / factor)
    return wedge, (gdp_nominal - wedge) / deflator


def row(year, policy, behaviour, factor, deflator, accepted):
    g, c, m = accepted["gdp_nominal"], accepted["HH_market_consumption"], accepted["import_leak_share"]
    separated = os.getenv("SPE_IMPORT_TAX", "") == "SEPARATE"
    wedge, real = measure(g, c, m, factor, deflator, separated)
    return dict(year=year, policy=policy, behaviour=behaviour, price_factor=factor, deflator=deflator, import_share=m,
                market_consumption_nominal=c, market_imports_nominal=m * c / factor if separated else m * c, gdp_nominal=g,
                gdp_components_residual=g - math.fsum(s * accepted[k] for k, s in COMPONENTS) + float(accepted.get("cash_delivery_unpaid_domestic_orders") or 0.0), price_wedge_in_gdp=wedge,
                real_gdp_current=g / deflator, real_gdp_constant_price=real, gdp_deflator_current=deflator, gdp_deflator_constant_price=g / real,
                market_price_index=deflator * factor, market_volume_current=c / deflator, market_volume_constant_price=c / (deflator * factor),
                money_target=accepted["HH_native_target"], desired_nominal=accepted["HH_C_desired"], financed_nominal=accepted["HH_C_financed"],
                unmet_nominal=accepted["HH_C_desired"] - c, money_target_unspent=accepted["HH_native_target"] - accepted["HH_C_desired"],
                disposable_income=accepted["HH_disposable"],
                unpaid_domestic_orders=float(accepted.get("cash_delivery_unpaid_domestic_orders") or 0.0), unpaid_household_orders=float(accepted.get("cash_delivery_unpaid_household_orders") or 0.0))
