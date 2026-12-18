"""Read-only observations from the native demand and allocation locals."""


def capture(source, n3):
    if n3:
        close="   "+"production.close(production_state,(I,privI,pubI),z['desired'],Y,b5_state)"
        values="""consumption=C, target=Ctarget, legacy_table_C=t['C'], filtered_policy_investment=I,
   extra_private_investment=privI, extra_public_investment=pubI,
   extra_government_purchases=g*s['domestic']/d, education=t['education_nom']/d+t['education_level'],
   service=w['service_production_nominal_delta_trn']/d, finite_other=t['finite'],
   supply_absorption=par['capacity_absorption']*supply, natural_b4=b4_cash, policy_cash=cash"""
    else:
        close="        "+"production.close(production_state,(I,),desired,Y,b5_state)"
        values="""consumption=C, target=Ctarget, legacy_table_C=0., filtered_policy_investment=I,
            extra_private_investment=0., extra_public_investment=0., extra_government_purchases=0.,
            education=education_nom/coreD+education_level,
            service=0., finite_other=finite-production_state['demand_shift'],
            supply_absorption=p['capacity_absorption']*supply, natural_b4=b4_cash, policy_cash=cash"""
    spaces=close[:len(close)-len(close.lstrip())]
    return one(source,close,close+"\n"+spaces+
               "b5_state.update({'b126_'+key: value for key,value in dict("+values+").items()})")


def common(source):
    return capture(cycle_original_common(source),False)


def n3(source):
    return capture(cycle_original_n3(source),True)
