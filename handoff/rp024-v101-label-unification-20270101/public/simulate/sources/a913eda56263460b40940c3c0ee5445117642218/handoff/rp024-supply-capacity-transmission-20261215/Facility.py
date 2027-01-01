"""Disentangle the educational facility from the aggregate F capital stock."""
import json
import os

def one(source, old, new):
    if source.count(old)!=1:
        raise ValueError(old)
    return source.replace(old,new)

def instrument(source):
    opt=json.loads(os.environ["SPE_RISK_OPTIONS"])
    active=opt.get("b22_variant")=="FACILITY_LEDGER"
    source=one(source,"    rows=[];C=I=K=H=0.",
        "    facility_filtered=facility_tag=facility_previous=0.\n    rows=[];C=I=K=H=0.")
    anchor="        desired=coreY"
    source=one(source,anchor,f"""
        _edu_domestic=_edu.s['domestic_share']
        _edu_dep=_edu.s['facility_depreciation']
        _edu_flow=z['education_facility_domestic_nominal_trn']/coreD
        _edu_supply_old=p['capital_yield']*(1-p['depreciation'])*facility_tag
        _edu_supply_new=p['capital_yield']*(1-_edu_dep)*facility_previous
        _edu_adjust=(_edu_supply_new-_edu_supply_old) if {active!r} else 0.
        supply+=_edu_adjust
        _edu_begin_tag=facility_tag
        _edu_begin_physical=facility_previous
        if i:
            facility_filtered=(1-p['lambda_I'])*facility_filtered+p['lambda_I']*_edu_flow
            facility_tag=(1-p['depreciation'])*facility_tag+facility_filtered
        facility_previous=z['facility_stock_real_proxy_trn']*_edu_domestic
"""+anchor)
    anchor="        Y=min(desired,capacity)"
    return one(source,anchor,"""        b22_terms=dict(coreY=coreY,coreD=coreD,labor=labor,nonlabor_factor=nonlabor_factor,
            desired=desired,capacity=capacity,K=K,H=H,supply=supply,investment=I,
            facility_flow_real=_edu_flow,facility_tag_open=_edu_begin_tag,facility_tag_close=facility_tag,
            facility_filtered_real=facility_filtered,facility_physical_open=_edu_begin_physical,
            facility_physical_close=facility_previous,capital_depreciation=p['depreciation'],
            investment_smoothing=p['lambda_I'],facility_depreciation=_edu_dep,
            yield_factor=p['capital_yield'],facility_service_old=_edu_supply_old,
            facility_service_new=_edu_supply_new,facility_service_net=_edu_adjust,
            effective_education_labor=z['education_effective_labor_added'],
            skill_stock=z['skill_stock_worker_equivalents'],
            education_primary_nom=z['education_primary_cost_trn'],
            facility_domestic_nom=z['education_facility_domestic_nominal_trn'],
            education_investment_lag='previous closing stock')
"""+anchor)
