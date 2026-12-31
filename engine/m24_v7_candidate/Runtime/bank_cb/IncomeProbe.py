"""Identified transfer through the existing engine transaction adapter."""
from math import isfinite

from NativeRebate import Txn


class HouseholdBenefit:
    def __init__(self, prior, appropriation):
        if not isfinite(appropriation) or appropriation <= 0:
            raise ValueError("Income probe requires a positive appropriation")
        self.prior = prior
        self.appropriation = appropriation
        self.amt = prior.amt if prior is not None and hasattr(prior, "amt") else {}

    def income_amount(self, year):
        return self.appropriation if year == 2035 else 0.

    def rebate_total(self, year):
        # The engine subtracts identified adapter benefits from the unidentified outlay.
        rebate = self.prior.rebate_total(year) if hasattr(self.prior, "rebate_total") else 0.
        return rebate + self.income_amount(year)

    def extra_transfers(self, year, context):
        transfers = list(self.prior.extra_transfers(year, context)) if self.prior else []
        amount = self.income_amount(year)
        if amount:
            transfers.append(Txn("GOV", "HH", "research_income_probe", amount))
        return transfers
