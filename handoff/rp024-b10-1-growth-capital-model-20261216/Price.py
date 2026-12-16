"""Lagged, signed price transmission on top of the inherited C price path."""
import math


class PricePath:
    def __init__(self, settings):
        self.settings = settings
        self.wedge = 0.
        self.signed_gap = 0.
        self.last_cost = None
        self.cost_growth = 0.
        self.base_price = None
        self.price = None

    def begin(self, year, base):
        previous = self.wedge
        demand = self.settings["demand_response"] * self.signed_gap
        cost = self.settings["cost_response"] * self.cost_growth
        self.wedge = self.settings["persistence"] * previous + demand + cost
        demand_log = demand
        cost_log = cost
        persistence_log = (self.settings["persistence"]-1.)*previous
        adjusted = base * math.exp(self.wedge)
        baseline_growth = 0. if self.base_price is None else math.log(base/self.base_price)
        target_growth = 0. if year==2026 else math.log1p(.02)
        log_inflation = 0. if self.price is None else math.log(adjusted/self.price)
        wage_factor = math.exp(-self.settings["wage_reset_lag_share"]*(self.wedge-previous))
        state = dict(base_deflator=base, adjusted_deflator=adjusted, log_wedge=self.wedge,
            prior_log_wedge=previous, signed_gap_lag=self.signed_gap, cost_growth_lag=self.cost_growth,
            base_log_inflation=target_growth, inherited_crisis_log_inflation=baseline_growth-target_growth,
            demand_log_inflation=demand_log, cost_log_inflation=cost_log,
            persistence_log_inflation=persistence_log, log_inflation=log_inflation,
            wage_reset_factor=wage_factor)
        self.base_price, self.price = base, adjusted
        return state

    def close(self, state, core, desired, capacity, output, income):
        # The price level cancels from the indexed part of wages and premiums.
        # This makes the cost input real labor expense per unit of real output.
        cost = (income["wage_bill"]+income["employer_contribution"])/(self.price*output)
        self.cost_growth = 0. if self.last_cost is None else math.log(cost/self.last_cost)
        self.signed_gap = (desired-capacity)/core
        self.last_cost = cost
        state.update(real_unit_labor_cost=cost, unit_cost_log_growth=self.cost_growth,
                     signed_gap_current=self.signed_gap, price_core_output=core,
                     legacy_current_markup=0., stabilizer_active=False)
        income.update({"b7_"+k:v for k,v in state.items()})
