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


def common(source):
    source=one(source,"        b6_core_native=coreY", """        if i==0:
            from Growth import Production
            production=Production(labor_anchor)
        b6_core_native=coreY""")
    anchor="        b7_state=b7_model.begin(y,coreD) if b7_model else None"
    source=one(source,anchor,"""        production_state=production.open(y,labor*b6_factor,b6_core_native)
        coreY=production_state["capacity"]
        coreN=coreY*coreD
"""+anchor)
    source=one(source,"        desired=coreY+p['capacity_absorption']*supply+",
                       "        supply=0.\n        desired=b6_core_native+")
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
    source=one(source," for y in range(2026,2056):",""" from Growth import Production
 production=Production(self.base[2026]['labor']) if b6_config else None
 for y in range(2026,2056):""")
    anchor="  b7_state=b7_model.begin(y,d) if b7_model else None"
    source=one(source,anchor,"""  legacy=t['coreY']
  if production:
   legacy=(t.get('b5_state') or {}).get('b10_legacy_demand_core',legacy)
   production_state=production.open(y,t['labor'],legacy)
   t=dict(t,coreY=production_state["capacity"],coreN=production_state["capacity"]*d)
"""+anchor)
    source=one(source,"  capacity=t['coreY']+supply+s['cap_scale']*par['slack']*t['coreY']+t['education_level']",
                      "  if production: supply=0.\n  capacity=t['coreY'] if production else t['coreY']+supply+s['cap_scale']*par['slack']*t['coreY']+t['education_level']")
    source=one(source,"  basewant=t['coreY']+par['capacity_absorption']*supply+",
                      "  basewant=legacy+par['capacity_absorption']*supply+")
    source=one(source,"GDP_core_difference_trn=t['coreY']-self.sq[y]['coreY']",
        "GDP_core_difference_trn=legacy-((self.sq[y].get('b5_state') or {}).get('b10_legacy_demand_core',self.sq[y]['coreY']) if production else self.sq[y]['coreY'])")
    a=source.index("  if b6_config:\n   b6=transition")
    b=source.index("  if b7_model:",a)
    return source[:a]+"""  if production:
   production.close(production_state,(I,privI,pubI),z['desired'],Y,b5_state)
   b6_lag=max(0.,z['desired']-Y)/max(z['desired'],1e-12)
"""+source[b:]
