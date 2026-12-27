"""Fiscal source-to-transaction boundaries for the SQ annual job."""
from collections import defaultdict

PRIMARY = ("income_tax", "consumption_tax", "corporate_tax", "other_tax",
           "social_contributions", "other_revenue", "pension", "medical",
           "care", "other_benefits", "payroll", "supplies", "depreciation",
           "net_fixed_capital", "other_nonfinancial", "other_expense",
           "transfer_in", "transfer_out")


def inputs(rules, fiscal):
    """Bridge fiscal book classifications without reallocating residuals."""
    external = [v for key, v in rules.items() if key != "SOCIAL_SECURITY"]
    value = {k: sum(v[k] for v in external) for k in
             ("payroll", "supplies", "depreciation", "net_fixed_capital")}
    value["gross_capital"] = value["depreciation"] + value["net_fixed_capital"]
    value["producer_operations"] = value["payroll"] + value["supplies"]
    value["external_budget"] = (fiscal["GENERAL_GOVERNMENT"]["primary_expenditure"]
                                - fiscal["SOCIAL_SECURITY"]["primary_expenditure"])
    if min(value["gross_capital"], value["producer_operations"]) < 0:
        raise ValueError("Net government disposal needs a separate asset-sale contract")
    return value


def net_claims(claims):
    result = defaultdict(float)
    for payer, payee, _, amount in claims:
        result[payer] -= amount
        result[payee] += amount
    return result
