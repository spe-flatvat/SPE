"""Book the research appropriation as an identified government-to-household benefit."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("stage", type=Path)
stage = parser.parse_args().stage
path = stage / "AgentYear.py"
source = path.read_text()


def replace(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError(f"Unexpected AgentYear source at {old!r}")
    source = source.replace(old, new)


replace('    if os.getenv("SPE_F_REBATE") == "ON" and (os.getenv("SPE_NATIVE_TAX_POLICY") == "F" or os.getenv("SPE_F_REBATE_TEST_ANY_POLICY") == "ON"):',
        '    if os.getenv("SPE_REAL_INCOME_PROBE") or (os.getenv("SPE_F_REBATE") == "ON" and (os.getenv("SPE_NATIVE_TAX_POLICY") == "F" or os.getenv("SPE_F_REBATE_TEST_ANY_POLICY") == "ON")):')
replace('        food_share=.25\n',
        '''        if os.getenv("SPE_REAL_INCOME_PROBE"):
            from IncomeProbe import HouseholdBenefit
            state.adapter = HouseholdBenefit(state.adapter, float(os.environ["SPE_REAL_INCOME_PROBE"]))
        food_share=.25
''')
replace('rules["CENTRAL"]["other_benefits"] += float(os.getenv("SPE_REAL_INCOME_PROBE", "0"))',
        'rules["CENTRAL"]["other_benefits"] += state.adapter.income_amount(year) if hasattr(state.adapter, "income_amount") else 0.')
path.write_text(source)
(stage / "IncomeProbe.py").write_text('''"""Identified transfer through the existing engine transaction adapter."""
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
''')
