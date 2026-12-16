"""Production capital and native C runner adapters."""
import json
import os

from Transmission import one

INITIAL_OUTPUT = 580.
INITIAL_CAPITAL = 3. * INITIAL_OUTPUT
DEPRECIATION = .05
CAPITAL_ELASTICITY = .35
NORMAL_FINANCE_SHARE = DEPRECIATION * INITIAL_CAPITAL / INITIAL_OUTPUT


class Production:
    def __init__(self, labor_anchor):
        self.options = json.loads(os.environ["SPE_RISK_OPTIONS"])
        self.capital = INITIAL_CAPITAL
        self.previous_output = INITIAL_OUTPUT
        self.labor_anchor = labor_anchor
        self.technology = 1.

    def open(self, year, labor, legacy_demand_core):
        i = year - 2026
        physical = self.options["capital"][i]
        damage = physical["damage_tw_real_trn"] + physical["damage_na_real_trn"]
        # Only the direct noncapital disruption remains in technology services.
        disruption = self.options["multipliers"][i]
        if i:
            self.technology *= 1. + self.options["b10_technology_growth"]
        state = dict(year=year, capital_open=self.capital, damage=damage,
                     repair=physical["repairs_real_trn"], technology=self.technology,
                     disruption=disruption, labor=labor,
                     labor_index=labor/self.labor_anchor,
                     legacy_demand_core=legacy_demand_core,
                     ordinary_finance=NORMAL_FINANCE_SHARE*self.previous_output if i else 0.,
                     displaced=physical.get("displaced_real_trn", 0.),
                     reconstruction_imports=physical.get("imported_real_trn", 0.))
        state["capacity"] = INITIAL_OUTPUT * self.technology * disruption * (
            (self.capital-damage)/INITIAL_CAPITAL)**CAPITAL_ELASTICITY * (
            state["labor_index"]**(1.-CAPITAL_ELASTICITY))
        return state

    def close(self, state, orders, desired, output, trace):
        initial = state["year"] == 2026
        # Incremental ordinary investment comes from the existing policy order
        # equations. Negative orders reduce regular purchasing, never the stock.
        finance = max(0., state["ordinary_finance"] + sum(orders)) if not initial else 0.
        available = max(0., finance-state["displaced"])
        fill = min(1., output/desired)
        realized = available*fill
        depreciation = DEPRECIATION*self.capital if not initial else 0.
        closing = self.capital-depreciation-state["damage"]+realized+state["repair"]
        if min(closing, fill, state["capacity"]) <= 0.:
            raise ValueError(("invalid production state", state, closing, fill))
        state.update(policy_net_orders=sum(orders), financed_orders=finance,
                     available_orders=available, delivery_ratio=fill, formation=realized,
                     investment_unfilled=available-realized, depreciation=depreciation,
                     replacement=min(realized,depreciation), expansion=max(0.,realized-depreciation),
                     capital_close=closing, output=output, desired=desired)
        trace.update({"b10_"+name:value for name,value in state.items()})
        self.capital = closing
        self.previous_output = output


# Common diagnostic coefficients, anchored to B10-1 and held across policies.
RESERVE_SHARE = .10
MAX_SLOWDOWN = .35
SKILL_RESPONSE = .10
SKILL_LOSS_CAP = .005


class DemandProduction(Production):
    def __init__(self, labor_anchor):
        super().__init__(labor_anchor)
        self.last_sales = INITIAL_OUTPUT
        self.previous_desired = INITIAL_OUTPUT
        self.previous_margin = INITIAL_OUTPUT
        self.previous_weakness = 0.
        self.previous_expansion = 0.
        self.persistent_weakness = 0.
        self.persistent_expansion = 0.
        self.weak_streak = 0
        self.mode = os.environ["SPE_B102_MODE"]

    def open(self, year, labor, legacy_demand_core):
        weak = self.persistent_weakness if self.mode != "NO_WEAKNESS" else 0.
        strong = self.persistent_expansion if self.mode != "NO_EXPANSION" else 0.
        skill = 1.-min(SKILL_LOSS_CAP,SKILL_RESPONSE*weak)
        state = super().open(year,labor*skill,legacy_demand_core)
        baseline = state["ordinary_finance"]
        # Reserve stays within the inherited envelope. Demand can release it;
        # an unfilled order is an investment signal, never a financing source.
        capacity = min(baseline,max(0.,self.previous_margin))
        preference = baseline*(1.-RESERVE_SHARE-min(MAX_SLOWDOWN,2.*weak)+
                               min(RESERVE_SHARE,2.*strong))
        authorized = min(capacity,preference)
        state.update(skill_factor=skill, prevailing_weakness=weak,prevailing_expansion=strong,
                     preceding_weak_streak=self.weak_streak,preceding_operating_proxy=self.previous_margin,
                     ordinary_funding_cap=capacity,ordinary_wanted=preference,ordinary_authorized=authorized,
                     funding_reserve=capacity-authorized,ordinary_unfunded=preference-authorized,
                     demand_shift=authorized-baseline)
        return state

    def reprice(self,state,price):
        if "finance_price_factor" not in price:
            return
        cap=state["ordinary_funding_cap"]
        ceiling=min(cap,cap*price["finance_price_factor"])
        authorized=min(ceiling,state["ordinary_wanted"])
        state.update(before_price_funding_cap=cap,
                     nominal_investment_commitment=cap*price["contract_price"],
                     funding_price_effect=ceiling-cap,ordinary_funding_cap=ceiling,
                     ordinary_authorized=authorized,funding_reserve=ceiling-authorized,
                     ordinary_unfunded=state["ordinary_wanted"]-authorized,
                     demand_shift=authorized-state["ordinary_finance"])

    def close(self, state, orders, desired, output, trace):
        baseline = state["ordinary_finance"]
        state["ordinary_finance"] = state["ordinary_authorized"]
        super().close(state,orders,desired,output,trace)
        price=trace["native_core_deflator"]
        wages=trace["wage_bill"]/price
        employer=trace["employer_contribution"]/price
        operating_proxy=output-wages-employer
        utilization=output/state["capacity"]
        # Weakness requires slack and weak demand or realized sales, whereas
        # utilization itself can fall as the production frontier expands.
        sales_growth=output/self.last_sales-1.
        orders_growth=desired/self.previous_desired-1.
        slack=max(0.,1.-utilization)
        weakness=min(slack,max(0.,-orders_growth,-sales_growth))
        expansion=max(0.,min(orders_growth,utilization),1.-output/desired)
        self.weak_streak=self.weak_streak+1 if weakness>1e-12 else 0
        self.persistent_weakness=min(weakness,self.previous_weakness)
        self.persistent_expansion=min(expansion,self.previous_expansion)
        self.previous_weakness=weakness
        self.previous_expansion=expansion
        self.previous_desired=desired
        self.last_sales=output
        self.previous_margin=operating_proxy
        trace.update(b10_ordinary_finance=baseline,
                     b102_utilization=utilization,b102_sales_growth=sales_growth,
                     b102_order_growth=orders_growth,b102_current_weakness=weakness,
                     b102_current_expansion=expansion,b102_weak_streak=self.weak_streak,
                     b102_real_wage_cost=wages,b102_real_employer_cost=employer,
                     b102_operating_proxy=operating_proxy,
                     b102_replacement_shortfall=max(0.,state["depreciation"]-state["formation"]),
                     b102_extra_disposal=0.)


def production_model(labor_anchor):
    model=Production if os.environ["SPE_B102_MODE"]=="OFF" else DemandProduction
    return model(labor_anchor)


def common(source):
    source=one(source,"        b6_core_native=coreY", """        if i==0:
            from Growth import production_model
            production=production_model(labor_anchor)
        b6_core_native=coreY""")
    anchor="        b7_state=b7_model.begin(y,coreD) if b7_model else None"
    source=one(source,anchor,"""        production_state=production.open(y,labor*b6_factor,b6_core_native)
        b6_factor*=production_state.get("skill_factor",1.)
        coreY=production_state["capacity"]
        coreN=coreY*coreD
"""+anchor+"""
        if b7_state and hasattr(production,"reprice"):
            production.reprice(production_state,b7_state)""")
    source=one(source,"        desired=coreY+p['capacity_absorption']*supply+",
                       "        supply=0.\n        finite+=production_state.get('demand_shift',0.)\n        desired=b6_core_native+")
    source=one(source,"        capacity=coreY+supply+p['slack']*coreY+education_level",
                       "        capacity=coreY")
    source=one(source,"close(Y-coreY,p['capacity_absorption']*supply+C+I+",
                      "close(Y-b6_core_native,p['capacity_absorption']*supply+C+I+")
    a=source.index("        if b6_config:\n            b6=transition")
    b=source.index("        if b7_model:",a)
    return source[:a]+"""        production.close(production_state,(I,),desired,Y,b5_state)
        b6_lag=max(0.,desired-Y)/max(desired,1e-12)
"""+source[b:]


def n3(source):
    source=one(source," for y in range(2026,2056):",""" from Growth import production_model
 production=production_model(self.base[2026]['labor']) if b6_config else None
 for y in range(2026,2056):""")
    anchor="  b7_state=b7_model.begin(y,d) if b7_model else None"
    source=one(source,anchor,"""  legacy=t['coreY']
  investment_shift=0.
  if production:
   legacy=(t.get('b5_state') or {}).get('b10_legacy_demand_core',legacy)
   production_state=production.open(y,t['labor'],legacy)
   t=dict(t,coreY=production_state["capacity"],coreN=production_state["capacity"]*d,
          labor=production_state["labor"])
"""+anchor+"""
  if production:
   if b7_state and hasattr(production,"reprice"): production.reprice(production_state,b7_state)
   investment_shift=production_state.get("demand_shift",0.)""")
    source=one(source,"  capacity=t['coreY']+supply+s['cap_scale']*par['slack']*t['coreY']+t['education_level']",
                      "  if production: supply=0.\n  capacity=t['coreY'] if production else t['coreY']+supply+s['cap_scale']*par['slack']*t['coreY']+t['education_level']")
    source=one(source,"  basewant=t['coreY']+par['capacity_absorption']*supply+",
                      "  basewant=legacy+investment_shift+par['capacity_absorption']*supply+")
    source=one(source,"GDP_core_difference_trn=t['coreY']-self.sq[y]['coreY']",
        "GDP_core_difference_trn=legacy-((self.sq[y].get('b5_state') or {}).get('b10_legacy_demand_core',self.sq[y]['coreY']) if production else self.sq[y]['coreY'])")
    source=one(source,"GDP_other_difference_trn=t['education_nom']",
                      "GDP_other_difference_trn=investment_shift+t['education_nom']")
    a=source.index("  if b6_config:\n   b6=transition")
    b=source.index("  if b7_model:",a)
    return source[:a]+"""  if production:
   production.close(production_state,(I,privI,pubI),z['desired'],Y,b5_state)
   b6_lag=max(0.,z['desired']-Y)/max(z['desired'],1e-12)
"""+source[b:]
