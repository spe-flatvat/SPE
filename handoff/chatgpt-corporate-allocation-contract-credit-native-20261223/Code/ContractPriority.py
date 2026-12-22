"""Candidate A: reserve the cash-funded NFC principal before paid capital orders."""
from math import fsum
from alloc import allocate, contract_due


def reserve(*, year, cohorts, term, pre_principal, ledger, planned):
    # Same FCE trial ledger. Replace only the identifiable current investment
    # cash debit. Do not add borrowing, unpaid invoices, or next year's receipts.
    capital_cash = fsum(
        paid
        for _, payer, payee, item, _, paid in ledger
        if payer == "NFC" and payee != "NFC" and item.startswith("capex_purchase")
    )
    funds = max(0., pre_principal + capital_cash)
    due = contract_due(cohorts, year, 1. / term)["total"]
    return {**allocate(funds, due, max(0., planned), "CONTRACT_SENIOR"),
            "due": due, "pre_investment_own_cash": funds, "paid_nfc_capital_cash": capital_cash}
