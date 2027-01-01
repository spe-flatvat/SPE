"""A lagged difference ledger against native capital and effective labor."""
from pathlib import Path

from Transmission import one

REFERENCE = Path(__file__).with_name("SQ_Core_Reference.csv")


def labor_factor(config, lag):
    return 1. - min(config["labor_cap"], config["labor_response"] * lag)


def services(depreciation, yield_rate, renewal_stock, policy_stock):
    return yield_rate * (1.-depreciation) * (renewal_stock + policy_stock)


def transition(config, year, core, core_native, desired, capacity, output, depreciation, yield_rate,
               orders, renewal_open, policy_open, lag, labor_native, factor, policy_native_close, skills):
    benchmark = config["renewal"][str(year)]
    short = max(0., core_native-output)
    aggregate_unmet = max(0., desired-output)
    loss_share = short/core_native
    renewal_deferred = min(benchmark * min(config["renewal_cap"],loss_share),short)
    eligible = sum(max(0.,i) for i in orders)
    unfilled = min(aggregate_unmet,eligible*min(1.,config["rationing_weight"]*aggregate_unmet/max(desired,1e-12)))
    renewal_close = (1.-depreciation)*renewal_open-renewal_deferred
    policy_close = (1.-depreciation)*policy_open-unfilled
    return dict(renewal_benchmark=benchmark, renewal_deferred=renewal_deferred,
                renewal_realized=benchmark-renewal_deferred, renewal_open=renewal_open,
                renewal_close=renewal_close, policy_open=policy_open, policy_close=policy_close,
                depreciation=depreciation, yield_rate=yield_rate,
                renewal_depreciation=-depreciation*renewal_open,
                policy_depreciation=-depreciation*policy_open,
                policy_orders_eligible=eligible, policy_net_orders=sum(orders),
                policy_unfilled=unfilled, policy_gross_delivered=eligible-unfilled,
                policy_net_realized=sum(orders)-unfilled,
                policy_native_stock=policy_native_close, policy_adjusted_stock=policy_native_close+policy_close,
                supply_correction=services(depreciation,yield_rate,renewal_open,policy_open),
                desired=desired, capacity=capacity, output=output, utilization=output/capacity,
                core_real=core, unadjusted_core=core_native, effective_labor_native=labor_native,
                effective_labor_used=labor_native*factor, labor_factor=factor,
                lagged_shortfall_rate=lag, current_shortfall_rate=loss_share,
                native_skill_stock_proxy=skills, renewal_unspent=renewal_deferred, policy_unspent=unfilled)


def common(source):
    source=one(source,"    rows=[];C=I=K=H=0.", """    from Capacity import labor_factor, services, transition
    from Price import PricePath
    from Transmission import inputs
    b7_settings=(inputs() or {}).get("b7")
    b7_model=PricePath(b7_settings) if b7_settings else None
    b6_renewal=b6_policy=b6_lag=0.
    rows=[];C=I=K=H=0.""")
    # A evolves its legacy nominal core recursively. Reuse the native opening
    # state before calculating the next year, then layer B6 and B7 once.
    source=one(source,"        if i:\n            birth=", """        if i and b6_config and b6_config.get("legacy_core_state"):
            coreY,coreN,coreD=b9_legacy_core
        if i:
            birth=""")
    anchor="        f=tax_flows(c,p,y,coreN,omit,halt)"
    source=one(source,anchor,"""        from Transmission import inputs
        b6_config=(inputs() or {}).get("b6")
        b6_factor=labor_factor(b6_config,b6_lag) if b6_config else 1.
        b6_core_native=coreY
        b9_legacy_core=(coreY,coreN,coreD)
        if b6_config:
            coreY*=b6_factor**p['labor_response']
            coreN=coreY*coreD
        b7_state=b7_model.begin(y,coreD) if b7_model else None
        if b7_state:
            coreD=b7_state["adjusted_deflator"]
            coreN=coreY*coreD
"""+anchor)
    source=one(source,"b4_settings, y, coreY, labor, labor_anchor, coreD, gap, p['income_feedback']",
                      "dict(b4_settings, wage_reset_factor=b7_state['wage_reset_factor'] if b7_state else 1.), "
                      "y, coreY, labor*b6_factor, labor_anchor, coreD, gap, p['income_feedback']")
    supply="        supply=p['capital_yield']*(1-p['depreciation'])*K+p['education_yield']*(1-p['education_decay'])*H"
    source=one(source,supply,supply+"""
        if b6_config:
            supply+=services(p['depreciation'],p['capital_yield'],b6_renewal,b6_policy)""")
    source=one(source,"pressure=p['price_pressure_coefficient']*unmet/coreY",
                      "pressure=0. if b7_state else p['price_pressure_coefficient']*unmet/coreY")
    anchor="        gap=Y-coreY;internal_cum"
    return one(source,anchor,"""        if b6_config:
            b6=transition(b6_config,y,coreY,b6_core_native,desired,capacity,Y,p['depreciation'],
                          p['capital_yield'],(I,),b6_renewal,b6_policy,b6_lag,labor,b6_factor,K,H)
            b5_state.update({'b6_'+name:value for name,value in b6.items()})
            b6_renewal,b6_policy,b6_lag=b6['renewal_close'],b6['policy_close'],b6['current_shortfall_rate']
        if b7_model:
            b7_model.close(b7_state,coreY,desired,capacity,Y,b5_state)
        gap=Y-coreY;internal_cum""")
    # C paths reset the production core from the nonlabor path each year.


def n3(source):
    source=one(source," for y in range(2026,2056):", """ from Capacity import labor_factor, services, transition
 from Price import PricePath
 b7_settings=(b4_schedule or {}).get("b7")
 b7_model=PricePath(b7_settings) if b7_settings else None
 b6_config=(b4_schedule or {}).get("b6")
 b6_renewal=b6_policy=b6_lag=0.
 for y in range(2026,2056):""")
    anchor="  if s['dynamic']:\n   md.rows.append"
    source=one(source,anchor,"""  b6_factor=labor_factor(b6_config,b6_lag) if b6_config else 1.
  b6_core_native,b6_labor_native=t['coreY'],t['labor']
  if b6_config:
   t=dict(t,coreY=t['coreY']*b6_factor**par['labor_response'],labor=t['labor']*b6_factor)
   t['coreN']=t['coreY']*d
  b7_state=b7_model.begin(y,d) if b7_model else None
  if b7_state:
   d=b7_state["adjusted_deflator"]
   t=dict(t,coreD=d,coreN=t['coreY']*d)
"""+anchor)
    source=one(source,"  capacity=t['coreY']", """  if b6_config:
   supply+=services(par['depreciation'],par['capital_yield'],b6_renewal,b6_policy)
  capacity=t['coreY']""")
    source=one(source,"nom=Y*d*(1+par['price_pressure_coefficient']*unmet/t['coreY'])",
                      "nom=Y*d if b7_state else Y*d*(1+par['price_pressure_coefficient']*unmet/t['coreY'])")
    source=one(source,"b5_config,y,t['coreY'],t['labor']",
                      "dict(b5_config,wage_reset_factor=b7_state['wage_reset_factor'] if b7_state else 1.),y,t['coreY'],t['labor']")
    return one(source,"  gap=Y-t['coreY'];prevN=nom", """  if b6_config:
   b6=transition(b6_config,y,t['coreY'],b6_core_native,z['desired'],capacity,Y,par['depreciation'],
                 par['capital_yield'],(I,privI),b6_renewal,b6_policy,b6_lag,b6_labor_native,b6_factor,
                 K+privK,None)
   b5_state.update({'b6_'+name:value for name,value in b6.items()})
   b6_renewal,b6_policy,b6_lag=b6['renewal_close'],b6['policy_close'],b6['current_shortfall_rate']
  if b7_model:
   b7_model.close(b7_state,t['coreY'],z['desired'],capacity,Y,b5_state)
  gap=Y-t['coreY'];prevN=nom""")
