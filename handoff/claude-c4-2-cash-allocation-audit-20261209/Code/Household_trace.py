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
        "        from Household import trace as _tr\n        _tr('SQF',locals())\n"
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
        "  from Household import trace as _tr\n  _tr('N3',locals())\n"
        "  hh_trace=incidence(mpc,cash-ss['household']-pen['household_cash_delta_trn'],"
        "t['vat']['household']+self.local_connection[-1]['VAT_HH_cash_change_trn'],"
        "w['medical_only_household_cash_delta_trn'],identified)\n"
        "  hh_trace.update(feedback=feedback,deflator=d,dom=par['domestic_share'],lam=par['lambda_C'])\n"
        "  Ctarget=")
    a=src.index("  Ctarget=");b=src.index("\n",a)
    src=src[:b]+"\n  Ctarget+=par['domestic_share']*hh_trace['correction']/d\n  hh_trace['target']=Ctarget"+src[b:]
    runner.resolved_runtime=hook(src,"  annual.append(row)","  row['c42_household']=hh_trace\n  annual.append(row)")


def trace(kind,L):
    """Audit trace (Claude, C4.2 cash-source audit): record raw cash components for one year."""
    import json,os,sys
    def g(f,default=None):
        try: return f()
        except Exception as e: return default
    def num(rows):
        o={}
        for r in rows:
            for k,v in r.items():
                if isinstance(v,(int,float)) and not isinstance(v,bool) and k not in("year","cell"): o[k]=o.get(k,0.)+v
        return o
    G=sys._getframe(1).f_globals
    rec=dict(kind=kind,pid=os.getpid(),cwd=os.getcwd(),opts=os.environ.get("SPE_RISK_OPTIONS",""),argv=sys.argv[1:4])
    if kind=="N3":
        s,y,t,w,co,ss,pen,old,native,channel=(L.get(k) for k in("s","y","t","w","co","ss","pen","old","native","channel"))
        rec.update(case=g(lambda:s["case"]),year=y,cash=L.get("cash"),t_cash=g(lambda:t["cash"]),cashshift=L.get("cashshift"),
            native_cash=g(lambda:native["policy_household_cash_delta_trn"]),old_cash=g(lambda:old["policy_household_cash_delta_trn"]),
            chan_cash=g(lambda:channel["cash"]),ss_hh=g(lambda:ss["household"]),pen_hh=g(lambda:pen["household_cash_delta_trn"]),
            vat_hh=g(lambda:t["vat"]["household"]),vat_local=g(lambda:L["self"].local_connection[-1]["VAT_HH_cash_change_trn"]),
            med_only=g(lambda:w["medical_only_household_cash_delta_trn"]),old_med_only=g(lambda:old["medical_only_household_cash_delta_trn"]),
            w_hh=g(lambda:w["household_cash_delta_trn"]),cells=g(lambda:num([x for x in co.households if x["year"]==y])),
            firms=g(lambda:num([x for x in co.firms if x["year"]==y])),pension=g(lambda:num([x for x in co.pension if x["year"]==y])),
            feedback=L.get("feedback"),mpc=L.get("mpc"),estate_wealth=g(lambda:w.get("wealth_tax_delta_trn")),
            qty_replaced=g(lambda:w.get("quantity_replaced_price_benefit_trn")),
            native_all=g(lambda:{k:v for k,v in native.items() if isinstance(v,(int,float)) and not isinstance(v,bool)}),
            channel_all=g(lambda:{k:v for k,v in channel.items() if isinstance(v,(int,float)) and not isinstance(v,bool)}),
            w_all=g(lambda:{k:v for k,v in w.items() if isinstance(v,(int,float)) and not isinstance(v,bool)}),
            local_all=g(lambda:{k:v for k,v in L["self"].local_connection[-1].items() if isinstance(v,(int,float)) and not isinstance(v,bool)}),
            t_vat=g(lambda:{k:v for k,v in t["vat"].items() if isinstance(v,(int,float)) and not isinstance(v,bool)}),
            pen_ledger=g(lambda:{k:v for k,v in pen.items() if isinstance(v,(int,float))}),ss_all=g(lambda:{k:v for k,v in ss.items() if isinstance(v,(int,float))}))
    else:
        rec.update(year=g(lambda:L.get("y")),cash=L.get("cash"),keys=sorted(k for k in L if isinstance(L[k],(int,float)) and not isinstance(L[k],bool))[:80],
            nums={k:L[k] for k in L if isinstance(L[k],(int,float)) and not isinstance(L[k],bool)},
            ss=g(lambda:{k:v for k,v in L["ss"].items() if isinstance(v,(int,float))}),
            med=g(lambda:{k:v for k,v in L["med"].items() if isinstance(v,(int,float))}),
            f=g(lambda:{k:v for k,v in L["f"].items() if isinstance(v,(int,float))}),
            pensionrow=g(lambda:{k:v for k,v in (L.get("_pension") or G["_pension"])[L["i"]].items() if isinstance(v,(int,float))}))
    open(os.environ["C42_TRACE_FILE"],"a").write(json.dumps(rec,default=float)+"\n")


def attribution(src):
    # Keep both original hard checks and reconstruct the new target channel
    # independently from its 29 constituents. Filtering uses effective self.par.
    key="  self.ck(s['case']+str(y)+':Ctarget_sources'"
    return hook(src,key,"  traces=v['hh_trace']\n"
        "  targets['cell_mpc_reweighting']=dom*sum((r[4]-mpc)*(r[0]+r[1]+r[2]) for r in traces['cells'])/d\n"+key)
