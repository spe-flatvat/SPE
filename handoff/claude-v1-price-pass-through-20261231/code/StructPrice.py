"""DomesticPricePath with the demand-pull term replaced by kappa x min(0.3, max(0, gap)).  Research only."""
import math
import os

from Price import DomesticPricePath


class StructPricePath(DomesticPricePath):
    def __init__(self, settings, kappa):
        super().__init__(settings)
        if not 0.0 <= kappa <= 0.5:
            raise ValueError("SPE_STRUCT_PRICE out of range")
        self.kappa = kappa
        self.previous_extra = 0.0

    def begin(self, year, base):
        prev, inertia_prev = self.price, self.previous_inflation
        state = super().begin(year, base)
        if year == 2026:
            state["struct_extra_log"] = 0.0
            return state
        gap = max(0.0, self.signed_gap)
        demand = self.kappa * min(.30, gap)
        domestic = state["domestic_log_inflation"] - state["demand_log_inflation"] + demand
        if os.getenv("SPE_FX_PPP") or os.getenv("SPE_FX_BOP"):   # research: partial PPP exchange rate, predetermined by last year's inflation
            import ExternalGov as EG
            change = EG.fx_step(year, inertia_prev, math.log1p(self.reference))
            domestic += .5 * change
            state.update(fx_log_change=change, external_log_inflation=state["external_log_inflation"] + .5 * change)
        shock_log = math.log1p(state["shock_pp"] / math.exp(domestic))
        probe = os.getenv("SPE_PRICE_SHOCK", "")
        if probe and year == int(probe.split(":")[0]):
            shock_log += float(probe.split(":")[1])
        import PriceCost   # research: cost pass-through (default OFF, zero)
        domestic += PriceCost.dq(year)
        rate = domestic + shock_log
        current = prev * math.exp(rate)
        relative = state["contract_price"] / current
        # extra inflation relative to the engine's rule, including its own inertia carry-over (applied to capital goods too)
        extra = demand - state["demand_log_inflation"] + .25 * self.previous_extra
        self.previous_extra = extra
        state.update(adjusted_deflator=current, demand_log_inflation=demand, domestic_log_inflation=domestic,
                     shock_log_inflation=shock_log, log_inflation=rate, consumption_price=current, investment_price=current,
                     recovery_price=current, wage_reset_factor=relative ** .5 if self.real_feedback else 1.0,
                     finance_price_factor=(1.0 + relative) * .5 if self.real_feedback else 1.0, struct_extra_log=extra)
        self.price = current
        self.previous_inflation = rate
        return state
