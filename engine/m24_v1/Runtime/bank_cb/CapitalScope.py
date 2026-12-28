"""Scope physical capital separately from economic orders and settlement."""
from collections import defaultdict
from math import fsum, isclose
import os

MODE = os.getenv("SPE_CAPITAL_SCOPE", "")
if MODE not in ("", "ON1", "ON2"):
    raise ValueError(MODE)


def initialise(growth):
    if MODE == "ON1":
        # B11-2 all_2020_2024_envelope90, matched numerator and denominator.
        growth.INITIAL_CAPITAL = 3.660510817795365 * growth.INITIAL_OUTPUT
        growth.DEPRECIATION = 0.0734790496342681


def account(row, invoices, quote, total_orders_cut, depreciation, accepted):
    cuts = defaultdict(list)
    seen = set()
    for invoice in invoices:
        if invoice["item"].startswith("capex_purchase"):
            key = invoice["invoice_id"]
            if key in seen:
                raise ValueError(("Duplicate capital invoice", key))
            seen.add(key)
            cuts[invoice["payer"]].append(invoice["identified_unfulfilled"] + invoice["supply_short"])
    if set(cuts) - {"HH", "NPISH", "GOV", "NFC", "FIN"}:
        raise ValueError(("Unclassified capital invoice", sorted(cuts)))
    if not isclose(fsum(fsum(v) for v in cuts.values()), total_orders_cut, rel_tol=0, abs_tol=1e-8):
        raise ValueError("Capital withholding fails the native ledger")
    household = (row["HH_housing_inv"] - fsum(cuts["HH"])) / quote
    firm = (row["I_firm"] - fsum(cuts["NFC"] + cuts["FIN"])) / quote
    government = (row["I_gg"] - fsum(cuts["GOV"])) / quote
    npish = (row["I_npish"] - fsum(cuts["NPISH"])) / quote
    if not isclose(fsum([household, firm, government, npish]), accepted, rel_tol=0, abs_tol=1e-8):
        raise ValueError("Scope components fail gross realised formation")
    replacement = min(firm, row["F_fin_repl"] / quote)
    # NPISH is observed as a sector total. Its dwelling/non-dwelling split is unknown.
    # ON2 provisionally retains mixed/unknown NPISH as an explicit sensitivity.
    physical = accepted if MODE=="ON1" else accepted-household
    return physical, dict(capital_scope=MODE, capital_asset_class_unknown_npish=npish,
        capital_formation_gross_real=accepted, capital_housing_real=household,
        capital_firm_real=firm, capital_government_real=government, capital_npish_real=npish,
        capital_firm_replacement_real=replacement, capital_firm_expansion_real=firm-replacement,
        capital_replacement_proxy=min(depreciation,physical),
        capital_expansion_proxy=max(0.,physical-depreciation),
        capital_replacement_shortfall=max(0.,depreciation-physical))
