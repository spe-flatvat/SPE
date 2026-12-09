"""Common household cell incidence and consumption accounting."""
import json
import math
import os
from pathlib import Path


def hook(s,a,b):
    if s.count(a)!=1:
        raise ValueError("Pinned source anchor mismatch: "+a)
    return s.replace(a,b)


def options():
    return json.loads(os.environ.get("SPE_RISK_OPTIONS","{}")).get("household",{})


def fixed_grid():
    return json.loads((Path(__file__).resolve().parent/"Grid.json").read_bytes())


def incidence(mpc,cash,vat,medical,identified=(),variant=None):
    """Allocate the observable channels. Unidentified net cash retains flat MPC."""
    v=options() if variant is None else variant
    grid=GRID["income_cells"]
    result=[]
    income_mass=sum(x["share"]*x["income_yen"] for x in grid)
    for i,x in enumerate(grid):
        specific=identified[i] if identified else 0.
        vat_i=vat*x["share"]*x["income_yen"]/income_mass
        med_i=medical*x["share"]
        allocated=vat_i+med_i+specific
        active=x["mpc"] if v.get("mpc_mode")=="cell" else mpc
        result.append((vat_i,med_i,specific,allocated,active))
    allocated=math.fsum(r[3] for r in result)
    residue=cash-allocated
    correction=math.fsum((r[4]-mpc)*r[3] for r in result)
    effective=math.fsum(r[4]*r[3] for r in result)+mpc*residue
    if not math.isclose(effective,mpc*cash+correction,abs_tol=1e-10):
        raise ValueError("Household current cash identity")
    return dict(cells=result,raw=cash,residue=residue,effective=effective,correction=correction,
                flat_mpc=mpc,effective_mpc=effective/cash if abs(cash)>1e-9 else None)


GRID=fixed_grid()


def overrides(v):
    table={"mpc":"generic_mpc","dom":"domestic_share","lam":"lambda_C"}
    result={key:v[k] for k,key in table.items() if k in v}
    if "share" in v:
        result.update(household_income_share=v["share"],taxable_share=.30/v["share"])
    return result


def common(src,factor,adjust):
    v=options()
    if v:
        src=hook(src,"    rows=[];C=I=K=H=0.",
            f"    p=dict(p,**{overrides(v)!r})\n    rows=[];C=I=K=H=0.")
    needle="        Ctarget="
    src=hook(src,needle,
        "        from Household import incidence\n"
        "        hh_trace=incidence(p['generic_mpc'],cash-ss['household']-_pension[i]['household_cash_delta_trn'],f['household']-reclassified,med['household'])\n"
        "        from Household import sqf_sources\n"
        "        hh_trace.update(sources=sqf_sources(hh_trace,f['household']-reclassified,med['household'],ss['household'],_pension[i]['household_cash_delta_trn'],cash))\n"
        "        hh_trace.update(feedback=feedback,deflator=coreD,dom=p['domestic_share'],lam=p['lambda_C'])\n"
        +needle)
    a=src.index(needle)
    b=src.index("\n",a)
    src=src[:b]+"\n        Ctarget+=p['domestic_share']*hh_trace['correction']/coreD\n        hh_trace['target']=Ctarget"+src[b:]
    anchor="        r.update(capital_replacement_investment_real_trn"
    if anchor in src:
        src=hook(src,anchor,"        r['c42_household']=hh_trace\n"+anchor)
    return src


def n3_instrument(runner):
    v=options()
    runner.par.update(overrides(v))
    if "uplift" in v:
        runner.ci["config"]["income_scale"]=v["uplift"]
    src=runner.resolved_runtime
    src=hook(src,"  Ctarget=",
        "  from Household import incidence\n"
        "  cs=[x for x in co.households if x['year']==y]\n"
        "  identified=[-x['flat_tax_delta_trn']+x['premium_saved_trn']-x['EITC_removal_trn'] for x in cs]\n"
        "  from Household import n3_extras,replaced_vat\n"
        "  _ex,_info=n3_extras(co,y,native,cs)\n"
        "  identified=[p+q for p,q in zip(identified,_ex)]\n"
        "  _rep=replaced_vat(w)\n"
        "  hh_trace=incidence(mpc,cash-ss['household']-pen['household_cash_delta_trn']-_rep,"
        "t['vat']['household']+self.local_connection[-1]['VAT_HH_cash_change_trn']-_rep,"
        "w['medical_only_household_cash_delta_trn'],identified)\n"
        "  from Household import n3_sources\n"
        "  hh_trace.update(sources=n3_sources(hh_trace,cs,co,y,native,w,_rep,ss,pen,cash))\n"
        "  hh_trace.update(feedback=feedback,deflator=d,dom=par['domestic_share'],lam=par['lambda_C'])\n"
        "  Ctarget=")
    a=src.index("  Ctarget=");b=src.index("\n",a)
    src=src[:b]+"\n  Ctarget+=par['domestic_share']*hh_trace['correction']/d\n  hh_trace['target']=Ctarget"+src[b:]
    runner.resolved_runtime=hook(src,"  annual.append(row)","  row['c42_household']=hh_trace\n  annual.append(row)")


def attribution(src):
    # Keep both original hard checks and reconstruct the new target channel
    # independently from its 29 constituents. Filtering uses effective self.par.
    key="  self.ck(s['case']+str(y)+':Ctarget_sources'"
    return hook(src,key,"  traces=v['hh_trace']\n"
        "  targets['cell_mpc_reweighting']=dom*sum((r[4]-mpc)*(r[0]+r[1]+r[2]) for r in traces['cells'])/d\n"+key)

def n3_extras(co, y, native, cells):
    amounts = [0.] * len(GRID["income_cells"])
    if "inkind" in options().get("alloc", ()):
        for cell in cells:
            amounts[cell["cell"]] += .7 * cell["in_kind_trn"]
    return amounts, {}


def replaced_vat(w):
    return (w.get("quantity_replaced_price_benefit_trn") or 0.) if options().get("vatnet") else 0.


def sqf_sources(trace, vat, medical, legacy, pension, cash):
    return dict(vat=vat, medical=medical, excluded_legacy=legacy, excluded_pension=pension,
                gross_cash=cash, unidentified=trace["raw"]-vat-medical, estate_cash=0.,
                vat_replaced=0., in_kind_allocated=0.)


def n3_sources(trace, cells, co, year, native, w, replaced, ss, pen, cash):
    def sum_rows(rows, field):
        return math.fsum(x[field] for x in rows if x["year"] == year)

    kind=.7*sum_rows(cells,"in_kind_trn")
    values=dict(vat=math.fsum(x[0] for x in trace["cells"]),
                medical=w["medical_only_household_cash_delta_trn"],
                flat_tax=-sum_rows(cells,"flat_tax_delta_trn"),
                premium=sum_rows(cells,"premium_saved_trn"),
                eitc=-sum_rows(cells,"EITC_removal_trn"), in_kind=kind,
                dividends=.8*sum_rows(co.firms,"dividend_delta_trn"),
                pension_policy=sum_rows(co.pension,"household_pension_cash_delta_trn"),
                fund_debit=-(native.get("pension_domestic_income_debit_trn") or 0.),
                estate_cash=-(native.get("wealth_tax_delta_trn") or 0.),
                payroll=native.get("public_payroll_delta_trn") or 0.)
    values["unidentified"]=trace["raw"]-math.fsum(values.values())
    return dict(values,gross_cash=cash,excluded_legacy=ss["household"],
                excluded_pension=pen["household_cash_delta_trn"],vat_replaced=replaced,
                in_kind_allocated=kind if "inkind" in options().get("alloc",()) else 0.)
