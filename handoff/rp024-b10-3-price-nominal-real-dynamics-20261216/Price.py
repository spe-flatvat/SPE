"""Lagged, signed price transmission on top of the inherited C price path."""
import math
import json
import os


class LegacyPricePath:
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

class DomesticPricePath(LegacyPricePath):
    """B10-3 uses prior real states and one explicit external shock input."""

    def __init__(self,settings):
        super().__init__(settings)
        self.options=json.loads(os.environ["SPE_RISK_OPTIONS"])
        self.reference=self.options["b103_external_reference"]
        self.real_feedback=self.options["b103_real_feedback"]
        self.previous_inflation=0.
        self.previous_productivity=None
        self.productivity_change=0.
        self.utilization=1.

    def begin(self,year,base):
        prev=self.price
        i=year-2026
        anchor=600./580.
        ref=math.log1p(self.reference)
        external=.50*ref if i else 0.
        inertia=.25*self.previous_inflation if i else 0.
        demand=.04*min(.20,max(0.,self.signed_gap)) if i else 0.
        idle=-.03*min(.20,1.-self.utilization) if i else 0.
        cost=.15*max(-.08,min(.08,self.cost_growth)) if i else 0.
        productivity=-.05*max(-.08,min(.08,self.productivity_change)) if i else 0.
        domestic=external+inertia+demand+idle+cost+productivity
        shock=self.options["inflation"][i] if i else 0.
        # Preserve the source shock in percentage points of annual inflation.
        shock_log=math.log1p(shock/math.exp(domestic))
        rate=domestic+shock_log
        current=prev*math.exp(rate) if i else anchor
        contract=prev*(1.+self.reference) if i else anchor
        relative=contract/current
        wage=relative**.5 if self.real_feedback else 1.
        finance=(1.+relative)*.5 if self.real_feedback else 1.
        state=dict(base_deflator=base,adjusted_deflator=current,external_reference=self.reference,
            external_log_inflation=external,inertia_log_inflation=inertia,demand_log_inflation=demand,
            idle_log_inflation=idle,cost_log_inflation=cost,productivity_log_inflation=productivity,
            shock_pp=shock,shock_log_inflation=shock_log,domestic_log_inflation=domestic,
            log_inflation=rate,previous_deflator=prev if i else anchor,contract_price=contract,
            consumption_price=current,investment_price=current,recovery_price=current,
            wage_reset_factor=wage,finance_price_factor=finance,real_feedback=self.real_feedback,
            signed_gap_lag=self.signed_gap,utilization_lag=self.utilization,
            cost_growth_lag=self.cost_growth,productivity_growth_lag=self.productivity_change)
        self.price=current
        self.previous_inflation=rate
        return state

    def close(self,state,core,desired,capacity,output,income):
        super().close(state,core,desired,capacity,output,income)
        productivity=output/income["effective_labor"]
        self.productivity_change=(math.log(productivity/self.previous_productivity)
                                  if self.previous_productivity is not None else 0.)
        self.previous_productivity=productivity
        self.utilization=min(1.,output/capacity)
        income.update(b7_productivity=productivity,b7_productivity_growth=self.productivity_change,
                      b7_utilization=self.utilization,
                      b7_counterfactual_indexed_wage_bill=income["wage_bill_before_gap"]/state["wage_reset_factor"],
                      b7_real_wage_contract_effect=(income["wage_bill_before_gap"]-
                          income["wage_bill_before_gap"]/state["wage_reset_factor"])/self.price)


def PricePath(settings):
    if os.environ.get("SPE_B103_MODE","OFF")=="OFF":
        return LegacyPricePath(settings)
    return DomesticPricePath(settings)
