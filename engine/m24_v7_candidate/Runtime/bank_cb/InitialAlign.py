"""Research switches: apply two calibrated coefficients on the same basis they were measured on.

Both default OFF.  Neither targets a demand/capacity ratio.

SPE_ALIGN_APC=MARKET
    The household propensity apc0 = observed consumption (including imputed rent of owner-occupied
    dwellings) / observed disposable income (including the owner-occupiers' operating surplus).
    The native household rule applies it to cash income WITHOUT that surplus and the model then adds
    imputed rent on top.  The market propensity removes rent from the numerator and the surplus from
    the denominator, using the same SNA FY2024 accounts.

SPE_ALIGN_IMPORT=APPLIED_BASE
    The import coefficient = observed imports / final expenditure including imputed rent and
    government compensation of employees, but the model applies it to expenditure excluding both.
    The coefficient is restated on the base it is applied to.
"""
import os

APC = os.getenv("SPE_ALIGN_APC", "")
IMPORT = os.getenv("SPE_ALIGN_IMPORT", "")
if APC not in ("", "MARKET") or IMPORT not in ("", "APPLIED_BASE"):
    raise ValueError(("initial alignment option", APC, IMPORT))


def propensity(apc0, P):
    """Return (propensity used, trace)."""
    if not APC:
        return apc0, {}
    rent = P["owner_service_ratio"] * P["gdp_gdp"]
    surplus = P["owner_os_share"] * P["HH_os_net"]
    market = (P["HH_cons"] - rent) / (P["HH_disp"] + P["HH_pens_adj"] - surplus)
    if not 0.0 < market <= apc0:
        raise ValueError(("market propensity out of range", market, apc0))
    return market, dict(ALIGN_apc_total=apc0, ALIGN_apc_market=market, ALIGN_rent_obs=rent,
                        ALIGN_owner_surplus_obs=surplus)


def import_share(m0, P, payroll_ratio):
    """payroll_ratio: government compensation / nominal GDP in the 2026 fiscal anchor."""
    if not IMPORT:
        return m0, {}
    base = (P["gdp_Cpriv"] - P["NPISH_CFC"] + P["gdp_G"] - P["GG_CFC"] + P["gdp_GFCF"] + P["gdp_X"])
    rent = P["owner_service_ratio"] * P["gdp_gdp"]
    payroll = payroll_ratio * P["gdp_gdp"]
    restated = m0 * base / (base - rent - payroll)
    if not 0.0 <= restated <= 0.6:
        raise ValueError(("restated import coefficient out of range", restated))
    return restated, dict(ALIGN_import_original=m0, ALIGN_import_applied=restated, ALIGN_import_base_obs=base,
                          ALIGN_rent_obs=rent, ALIGN_payroll_obs=payroll)
