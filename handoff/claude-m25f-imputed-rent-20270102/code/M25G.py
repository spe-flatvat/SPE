"""M-25f follow-up (m25-i039): keep the dwelling stock out of household cash and out of the market propensity.

M-25e scales the imputed-rent ratio with the dwelling stock.  The same scaled ratios also reached (a) the split of the
household operating surplus and depreciation into cash and non-cash, and (b) the formula of the market consumption
propensity.  SPE_M25F_IMPUTED (default unset = unchanged):
  SEPARATE    both are held at the base-year ratios; the extra imputed surplus is recorded as non-cash income.
  PROPENSITY  sensitivity: only the propensity is held at the base-year ratios.
  CASHSPLIT   sensitivity: only the cash / non-cash split is held at the base-year ratios.
The imputed rent itself (output and consumption) still follows the dwelling stock in every mode.
"""
import os

MODES = ("", "SEPARATE", "PROPENSITY", "CASHSPLIT")


def mode():
    v = os.getenv("SPE_M25F_IMPUTED", "")
    if v not in MODES:
        raise ValueError(("SPE_M25F_IMPUTED must be SEPARATE, PROPENSITY, CASHSPLIT or unset", v))
    return v


def cash_split_at_base():
    return mode() in ("SEPARATE", "CASHSPLIT")


def rent_and_surplus(P):
    """(imputed rent, owner surplus) that enter the market propensity formula."""
    rent = P["owner_service_ratio"] * P["gdp_gdp"]
    surplus = P["owner_os_share"] * P["HH_os_net"]
    if mode() and "m25e_ratio0" in P:
        if mode() in ("SEPARATE", "PROPENSITY"):
            rent, surplus = P["m25e_ratio0"] * P["gdp_gdp"], P["m25e_os0"] * P["HH_os_net"]
        else:   # CASHSPLIT: leave the propensity as it was before the change
            surplus = P["m25e_os0"] * P["m25f_stock_multiplier"] * P["HH_os_net"]
    return rent, surplus


def accounts(row, P):
    """Add the non-cash presentation columns.  Nothing here feeds back into behaviour or cash."""
    mult = P.get("m25f_stock_multiplier", 1.0)
    inc = row["os_hh"] * P["m25e_os0"] * (mult - 1.0) if cash_split_at_base() and "m25e_os0" in P else 0.0
    row.update(M25F_stock_multiplier=mult, M25F_imputed_os_increment=inc,
               M25F_HH_disposable_total=row["HH_disposable"] + inc, M25F_HH_saving_total=row["HH_saving"] + inc,
               M25F_os_nfc_after=row["os_nfc"] - inc)
