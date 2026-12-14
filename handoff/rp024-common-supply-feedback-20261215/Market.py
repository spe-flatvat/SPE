"""A restricted, funded-by-reallocation sensitivity using a signed lagged gap."""
import json
import os

RESPONSE=.05
BUDGET_SHARE=.01

def one(source, old, new):
    if source.count(old)!=1:
        raise ValueError(old)
    return source.replace(old,new)

def pre(p,core):
    return f"""_m_shift=max(-_m_budget,min(_m_budget,{RESPONSE!r}*_m_prior_gap))
_m_service={p}['capital_yield']*(1-{p}['depreciation'])*_m_stock
_m_open=_m_stock
supply+=_m_service"""

def post(p,core,y,desired,cap):
    return f"""_m_signal=_m_prior_gap
_m_limit=_m_budget
_m_prior_gap={desired}-{cap}
_m_budget={BUDGET_SHARE!r}*{y}
_m_stock=(1-{p}['depreciation'])*_m_stock+_m_shift
b24_terms=dict(lagged_signed_gap=_m_signal,budget_limit=_m_limit,
    investment_real=_m_shift,counterpart_consumption_real=-_m_shift,
    stock_open=_m_open,stock_close=_m_stock,service_real=_m_service,
    depreciation={p}['depreciation'],capital_yield={p}['capital_yield'],
    signed_gap=_m_prior_gap,core_real={core})"""

def inject(source,anchor,lines,indent):
    import textwrap
    return one(source,anchor,textwrap.indent(lines,indent)+"\n"+anchor)

def instrument(source):
    if not json.loads(os.environ.get("SPE_RISK_OPTIONS","{}")).get("b24_on"):
        return source
    source=inject(source,"    rows=[];C=I=K=H=0.","_m_prior_gap=_m_budget=_m_stock=0.","    ")
    source=inject(source,"        desired=coreY",pre("p","coreY"),"        ")
    # Gross orders are reallocated between private final consumption and equipment;
    # the exact counterpart leaves aggregate first-round desired demand unchanged.
    source=inject(source,"        direct=f['direct_tax']",
                  post("p","coreY","Y","desired","capacity"),"        ")
    return source

def instrument_n3(source):
    source=inject(source," for y in range(2026,2056):",
        """from os import environ as _m_env
import json as _m_json
_m_active=_m_json.loads(_m_env.get("SPE_RISK_OPTIONS","{}")).get("b24_on",False)
_m_prior_gap=_m_budget=_m_stock=0."""," ")
    source=inject(source,"  capacity=t['coreY']",
                  "if _m_active:\n"+"\n".join(" "+x for x in pre("par","t['coreY']").splitlines()),"  ")
    return inject(source,"  annual.append(row)",
        "if _m_active:\n"+"\n".join(" "+x for x in post("par","t['coreY']","Y","z['desired']","capacity").splitlines())
        +"\n row['b24_terms']=b24_terms","  ")
