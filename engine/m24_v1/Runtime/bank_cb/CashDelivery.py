"""Cash-settled lower bound for identified purchase deliveries."""
from math import fsum

PURCHASES = (
    "capex_purchase",
    "consumption_incl_vat",
    "patient_charge_within_consumption",
    "consumption",
    "gov_supplies_via_producer_aggregate",
    "ss_inkind_market_purchases",
    "ss_inkind_nonmarket_provision_via_producer_aggregate",
)


def delivery_losses(lines):
    """Classify current purchase invoices only. Wages, transfers and old debt do not enter."""
    domestic, capital, household = [], [], []
    for _, payer, payee, item, accrued, paid in lines:
        base = item.removesuffix("_import_content")
        if base not in PURCHASES:
            continue
        unpaid = max(0., accrued - paid)
        if payee == "NFC":
            domestic.append(unpaid)
        if base == "capex_purchase":
            capital.append(unpaid)
        if payer == "HH" and base in ("consumption_incl_vat", "patient_charge_within_consumption"):
            household.append(unpaid)
    return dict(domestic_orders=fsum(domestic), capital_orders=fsum(capital),
                household_orders=fsum(household))
