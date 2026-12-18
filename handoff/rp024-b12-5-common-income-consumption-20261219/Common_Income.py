"""Shared B12-5 income and consumption bridge, embedded in staged Growth.py."""
import math


def household_bridge(year, capacity, old_core, lag_utilization, deflator, share):
    """Use prior realized utilization in the existing wage productivity input."""
    if not all(math.isfinite(x) and x>0 for x in (capacity,old_core,deflator,share)):
        raise ValueError("Invalid household input")
    if not 0 < lag_utilization <= 1:
        raise ValueError("Invalid preceding realized utilization")
    utilization=1. if year==2026 else lag_utilization
    earned_core=capacity*utilization
    baseline=share*old_core
    return dict(utilization=utilization,earned_core=earned_core,baseline=baseline,
                income_base_nominal=baseline*deflator,
                income_main_delta=share*(earned_core-old_core)*deflator)


def utilization(output, capacity):
    if not 0 < output <= capacity+1e-6:
        raise ValueError("Realized output outside capacity")
    return min(1.,output/capacity)


def household_patch(source, n3):
    if n3:
        indent="  "
        capacity,core,d,p="t['coreY']","legacy","d","par"
        before="y,t['coreY'],t['labor'],self.base[2026]['labor'],d,gap,par['income_feedback']"
        after="y,hh125['earned_core'],t['labor'],self.base[2026]['labor'],d,gap,0."
        resource="par['household_income_share']*t['coreN']+cash+feedback"
        report="n(t['macro_row'],'household_consumption_real_proxy_trn')+C-t['C']"
        allocate="production_state['consumption_increment']=C-t['C']"
        close="   "+"production.close(production_state,(I,privI,pubI),z['desired'],Y,b5_state)"
        fiscal="t['C']"
    else:
        indent="        "
        capacity,core,d,p="coreY","b6_core_native","coreD","p"
        before="y, coreY, labor*b6_factor, labor_anchor, coreD, gap, p['income_feedback']"
        after="y, hh125['earned_core'], labor*b6_factor, labor_anchor, coreD, gap, 0."
        resource="p['household_income_share']*coreN+cash+feedback"
        report="p['household_income_share']*coreY+C"
        allocate=None
        close="        "+"production.close(production_state,(I,),desired,Y,b5_state)"
        fiscal="0."
    start=indent+"feedback="
    lines=source.splitlines()
    original=[line for line in lines if line.startswith(start)]
    if len(original)!=1:
        raise ValueError(("feedback hook",original))
    # Retire the old lagged-gap income everywhere this shared bridge is used.
    source=one(source,original[0],indent+f"""from Growth import household_bridge, utilization
{indent}hh125=household_bridge(y,{capacity},{core},getattr(production,'household_utilization',1.),{d},{p}['household_income_share'])
{indent}feedback=0.""")
    source=one(source,before,after)
    anchor=indent+"feedback += b4_cash"
    source=one(source,anchor,indent+"feedback += b4_cash + hh125['income_main_delta']")
    source=one(source,resource,"hh125['income_base_nominal']+cash+feedback")
    source=one(source,report,"hh125['baseline']+C")
    if allocate:
        source=one(source,allocate,"production_state['consumption_increment']=C")
    spaces=close[:len(close)-len(close.lstrip())]
    source=one(source,close,close+f"""
{spaces}production.household_utilization=utilization(Y,{capacity})
{spaces}if hh125['baseline']+C-production_state['allocation_consumption_debit'] < -1e-6:
{spaces}    raise ValueError('Negative realized consumption')
{spaces}b5_state.update({{f'b125_{{k}}':value for k,value in hh125.items()}})
{spaces}b5_state.update(b125_policy_cash=cash,b125_feedback=feedback,b125_b4_cash=b4_cash,
{spaces}    b125_target=Ctarget,b125_increment=C,b125_legacy_table_C={fiscal},
{spaces}    b125_preallocation=hh125['baseline']+C,b125_realized=hh125['baseline']+C-production_state['allocation_consumption_debit'])""")
    return source


def common(source):
    return household_patch(original_common(source),False)


def n3(source):
    return household_patch(original_n3(source),True)
