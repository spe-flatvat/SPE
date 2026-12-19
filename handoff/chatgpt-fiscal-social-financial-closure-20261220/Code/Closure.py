"""Evidence-bounded extensions of the settlement bridge."""
from collections import defaultdict


def carve_patient(claims, patient_claim):
    """Identify the model patient charge within existing household consumption.

    The provider remains the domestic producer aggregate. No additional
    expenditure is booked and existing purchase credit terms are preserved.
    """
    remaining = max(0.0, float(patient_claim or 0.0))
    tagged = []
    for payer, payee, item, amount in claims:
        if payer == "HH" and payee == "NFC" and item == "consumption_incl_vat" and remaining:
            allocated = min(remaining, amount)
            tagged.append((payer, payee, "patient_charge_within_consumption", allocated))
            remaining -= allocated
            amount -= allocated
        if amount:
            tagged.append((payer, payee, item, amount))
    return tagged


def operating_gap(original_claims, result):
    """Compare cash after reclassification with the native accrued resources."""
    gap = defaultdict(float)
    excluded = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")
    for payer, payee, item, amount in original_claims:
        if not item.startswith(excluded):
            gap[payer] += amount
            gap[payee] -= amount
    for _, payer, payee, item, _, paid in result["ledger"]:
        if not item.startswith(excluded):
            gap[payer] -= paid
            gap[payee] += paid
    for _, payer, payee, _, _, paid in result["repayments"]:
        gap[payer] -= paid
        gap[payee] += paid
    return gap
