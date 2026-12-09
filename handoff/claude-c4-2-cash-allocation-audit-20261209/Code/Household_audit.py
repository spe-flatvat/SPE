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
    rm=v.get("rmpc",mpc)   # audit option: MPC applied to the unallocated remainder
    correction=math.fsum((r[4]-mpc)*r[3] for r in result)+(rm-mpc)*residue
    effective=math.fsum(r[4]*r[3] for r in result)+rm*residue
    if not math.isclose(effective,mpc*cash+correction,abs_tol=1e-10):
        raise ValueError("Household current cash identity")
    return dict(cells=result,raw=cash,residue=residue,effective=effective,correction=correction,
                flat_mpc=rm,effective_mpc=effective/cash if abs(cash)>1e-9 else None)


GRID=fixed_grid()


def _keys():
    g=GRID["income_cells"]
    # Source shares replicate the existing N3 rule (N3_Components): labour .95/.20, financial .05/.10 for non-elder/elder.
    lab=lambda e:.95*(1-e)+.20*e
    fsh=lambda e:.05*(1-e)+.10*e
    fin=[x["share"]*x["income_yen"]*fsh(x["elder_share"]) for x in g]
    eld=[x["share"]*x["elder_share"] for x in g]
    pen=[x["share"]*x["income_yen"]*(1-lab(x["elder_share"])-fsh(x["elder_share"])) for x in g]
    norm=lambda k:[z/math.fsum(k) for z in k]
    return dict(F=norm(fin),E=norm(eld),P=norm(pen))


def n3_extras(co,y,native,cs):
    """Audit candidates (Claude C4.2 cash audit): extra cell-identified N3 cash. + = household receipt, trn nominal."""
    v=options()
    chans=set(v.get("alloc",()))
    K=_keys()
    n=len(GRID["income_cells"])
    out=[0.]*n
    info={}
    if "inkind" in chans:
        for x in cs:
            out[x["cell"]]+=.7*x["in_kind_trn"]
        info["inkind"]=.7*math.fsum(x["in_kind_trn"] for x in cs)
    if "div" in chans:
        a=.8*math.fsum(r["dividend_delta_trn"] for r in co.firms if r["year"]==y)
        out=[o+a*k for o,k in zip(out,K["F"])]; info["div"]=a
    if "pens" in chans:
        a=math.fsum(r["household_pension_cash_delta_trn"] for r in co.pension if r["year"]==y)
        key=K[v.get("pens_key","E")]
        out=[o+a*k for o,k in zip(out,key)]; info["pens"]=a
    if "debit" in chans:
        a=-(native.get("pension_domestic_income_debit_trn") or 0.)
        out=[o+a*k for o,k in zip(out,K["F"])]; info["debit"]=a
    return out,info


def replaced_vat(w):
    """VAT price benefit already replaced by the quantity channel (not household cash). Audit option vatnet."""
    return (w.get("quantity_replaced_price_benefit_trn") or 0.) if options().get("vatnet") else 0.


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
        "  hh_trace.update(audit_extra=_info,audit_replaced=_rep)\n"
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
        "  targets['cell_mpc_reweighting']=dom*(sum((r[4]-mpc)*(r[0]+r[1]+r[2]) for r in traces['cells'])+(traces['flat_mpc']-mpc)*traces['residue'])/d\n"+key)
