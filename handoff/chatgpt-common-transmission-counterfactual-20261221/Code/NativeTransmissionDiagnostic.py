"""Restricted N3 diagnostic interventions; no change when the route is off."""
import ast
import csv
import math
import os
from pathlib import Path


class Diagnostic:
    def __init__(self, policy, personal_mode):
        self.mode = os.getenv("SPE_TRANSMISSION_CF", "")
        self.investment_prices = {}
        self.reference_reviews = {}
        self.addback = 0.
        if not self.mode:
            return
        if (policy, personal_mode) != ("N3", "BOTH"):
            raise ValueError("Transmission diagnostics require N3_BOTH")
        if self.mode in ("CF2_25", "CF2_50", "CF2_75"):
            self.addback = int(self.mode.rsplit("_",1)[1])/100
            return
        root = Path(os.environ["SPE_TRANSMISSION_REFERENCE"])
        if self.mode == "CF1":
            with (root/"Kernel_ON_Annual.csv").open() as stream:
                self.investment_prices = {int(row["year"]):float(row["defl"]) for row in csv.DictReader(stream)}
            if set(self.investment_prices) != set(range(2026,2056)) or any(
                    not math.isfinite(x) or x <= 0 for x in self.investment_prices.values()):
                raise ValueError("invalid fixed reference price path")
        elif self.mode == "CF3":
            with (root/"Policy_Tax.csv").open() as stream:
                self.reference_reviews = {int(row["year"]):row for row in csv.DictReader(stream)}
            if set(self.reference_reviews) != set(range(2027,2056)):
                raise ValueError("invalid fixed reference review path")
        else:
            raise ValueError(self.mode)

    def review(self, year, executed, reason, growth, state):
        if not self.reference_reviews:
            return executed, reason, growth, state
        row = self.reference_reviews[year]
        rate = float(row["rate_standard"])
        return rate, row["n3_reason"], (float(row["n3_prior_growth"]) if row["n3_prior_growth"] else None), {
            "rate":rate, "queue":ast.literal_eval(row["n3_queue"])}

    def formation(self, year, nominal, default_price):
        price = self.investment_prices.get(year, default_price)
        return nominal / price, price
