"""Common gross fixed capital formation price sensitivity and native commitment bridge."""
import csv
import math
import os
from pathlib import Path

from invest_surplus import capital_update, convert_nominal_to_real, investment_split

MODE = os.getenv("SPE_INVESTMENT_PRICE", "")
if MODE not in ("", "SNA_TREND"):
    raise ValueError(MODE)


class InvestmentPrice:
    def __init__(self, anchor):
        self.anchor = anchor
        self.growth = None
        if MODE:
            path = Path(os.environ["SPE_INVESTMENT_SNA"])
            with path.open(newline="") as f:
                gfcf = {int(row["fiscal_year"]): float(row["value"]) for row in csv.DictReader(f)
                        if row["kind"] == "published_deflator" and row["item"].endswith("総固定資本形成")}
            self.growth = (gfcf[2024] / gfcf[2014]) ** (1/10) - 1
            if not math.isfinite(self.growth) or self.growth <= -1:
                raise ValueError("invalid SNA capital price growth")

    def quote(self, year, native):
        if self.growth is None:
            return native
        return self.anchor * (1+self.growth)**(year-2026)

    def contract(self, year, native_state):
        if self.growth is None:
            return native_state
        price = self.quote(year, native_state["adjusted_deflator"])
        # The investment quote is known when this diagnostic's annual order is
        # placed. There is no separate sectoral contract surprise in the data.
        return dict(native_state, contract_price=price, finance_price_factor=1.)


def realised(nominal, opening, depreciation, price):
    formation = convert_nominal_to_real(nominal, price)
    return formation, capital_update(opening,formation,depreciation), investment_split(formation,depreciation)
