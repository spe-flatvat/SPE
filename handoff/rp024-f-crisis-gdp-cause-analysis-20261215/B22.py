"""Instrument the compiled F path, limiting changes to its GDP equation."""
import json
import os

def instrument(source):
    opt=json.loads(os.environ["SPE_RISK_OPTIONS"])
    variant=opt.get("b22_variant","TRACE")
    reconstruction=tuple(row["reconstruction_net_demand_real_trn"] for row in opt["capital"])
    anchor="        desired=coreY"
    assert source.count(anchor)==1
    before=f"""
        _b22_recon={reconstruction!r}[i]
        _b22_removed=_b22_recon if i and {variant in ('F_NO_RECON_DEMAND','F_BOTH')!r} else 0.
        _b22_capacity=.01*coreY if i and {variant in ('F_CAPACITY_1PP','F_BOTH')!r} else 0.
        finite-=_b22_removed
"""
    source=source.replace(anchor,before+anchor)
    anchor="        Y=min(desired,capacity)"
    assert source.count(anchor)==1
    before="""        capacity+=_b22_capacity
        b22_terms=dict(coreY=coreY,coreN=coreN,coreD=coreD,C=C,I=I,K=K,H=H,
            raw_supply=supply,absorption=p['capacity_absorption'],slack=p['slack'],
            education_nom=education_nom,education_level=education_level,finite=finite,
            reconstruction_input=_b22_recon,reconstruction_removed=_b22_removed,capacity_added=_b22_capacity,
            education_service_nom=z['education_service_domestic_nominal_trn'],
            medical_service_nom=w['service_production_nominal_delta_trn'],
            desired=desired,capacity=capacity,hh_cash=cash,income_feedback=feedback,Ctarget=Ctarget,
            invest_nom=invest_nom,risk=risk,nonlabor_factor=nonlabor_factor,labor=labor,
            vat_investment=locals().get('vat_investment_add_nominal',0.))
"""
    return source.replace(anchor,before+anchor)
