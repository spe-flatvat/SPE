"""Project the single N3 native result and compare B11-5, B12-2 and B12-3."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

from Run_Expansion import MODE,TAG,TOLERANCES,read,baseline_input

VERSIONS=("B115","B122","B123")
GDP="real_gdp_trn"
MACRO=(GDP,"nominal_gdp_trn","supply_potential_real_trn","desired_real_trn","unmet_demand_real_trn",
       "consumption_real_trn","investment_real_trn","household_real_resources","implicit_gdp_deflator",
       "inflation_pct","tax_revenue_trn","social_contributions","gg_pb","central_uncovered_need","central_debt",
       "central_interest_paid","binding")
CAPITAL=("technology","labor_index","capital_open","capital_close","formation","depreciation","formation_cfc",
         "ordinary_finance","ordinary_wanted","before_price_funding_cap","ordinary_funding_cap","ordinary_authorized",
         "delivery_ratio","allocation_transfer","prevailing_weakness","prevailing_expansion","legacy_demand_core","demand_shift")


def verified(root,path):
    entry=next(r for r in read(root/"Manifest.csv") if r["path"]==path)
    p=root/path
    data=p.read_bytes()
    assert len(data)==int(entry["bytes"]) and hashlib.sha256(data).hexdigest()==entry["sha256"],path
    return p


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("engine","base","b12","cache","work","out"):
        p.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    fixed,b12,work,out=args.base,args.b12,args.work,args.out
    sys.path.insert(0,str(args.engine.resolve()))
    import Analyze as a
    from Fetch import pinned
    mode=f"{MODE}__C_NEGATIVE_M05"
    native=work/"native"/mode
    analyzed=work/"checked"
    engine=verified(args.engine,"Analyze.py").read_text()
    old='''            rate=q["neutral"]-min(.35,2*a("prevailing_weakness"))+min(1-q["neutral"],2*a("prevailing_expansion"))'''
    adjusted='''            applied=opt("b123_applied_expansion")
            if applied is None:
                applied=min(1-q["neutral"],2*a("prevailing_expansion"))
            rate=q["neutral"]-min(.35,2*a("prevailing_weakness"))+applied'''
    assert engine.count(old)==1
    scope=dict(vars(a),__name__="B123_fixed_analyzer")
    exec(compile(engine.replace(old,adjusted),"B11-4 analyzer with B12-3 applied-E oracle","exec"),scope)
    scope["run"](work,args.cache,analyzed)
    checks=a.read(analyzed/"Checks.csv")
    a.write(out/"Checks_Native.csv",checks)
    native_failures=sum(int(r["failed"]) for r in checks)
    if native_failures:
        shutil.copyfile(analyzed/"Check_Failures.csv",out/"Check_Failures_Native.csv")
    def n3(rows):
        result=sorted((r for r in rows if r["policy"]=="N3"),key=lambda r:int(r["year"]))
        assert [int(r["year"]) for r in result]==list(range(2026,2056))
        assert all((r["condition"],r["path"],r["risk_case"])==("C","NEGATIVE_M05","BACKGROUND") for r in result)
        return result
    an=[n3(read(path)) for path in (verified(fixed,"Annual/C_NEGATIVE_M05__"+MODE+"__BACKGROUND.csv"),
                                   verified(b12,"Annual.csv"),analyzed/"Annual"/TAG)]
    inv=[n3(read(path)) for path in (verified(fixed,"Investment/"+TAG),verified(b12,"Investment.csv"),
                                    analyzed/"Investment"/TAG)]
    raw_all=read(native/"Annual_BASE.csv")
    raw=n3(raw_all)
    assert len(raw_all)==90 and all(r["resolution_converged"]=="True" for r in raw_all)
    auxiliary=read(native/"Annual_VAT_OFF.csv")
    assert len(auxiliary)==90 and all(not r.get("b5_b10_b123_applied_expansion") for r in auxiliary)
    external=n3([dict(r,condition="C",path="NEGATIVE_M05",risk_case="BACKGROUND")
                 for r in read(verified(b12,"External_Path_Trace.csv"))])
    e_schedule=baseline_input(fixed)
    assert e_schedule==[{k:int(v) if k=="year" else float(v) for k,v in r.items()}
                        for r in read(work/"Fixed_Expansion.csv")]
    assert json.loads((native/"Schedule.json").read_text())==json.loads(verified(b12,"Native_Schedule.json").read_text())
    assert json.loads((work/"Cases.json").read_text())==json.loads(verified(b12,"Cases.json").read_text())
    assert (native/"Dependencies.json").read_bytes()==verified(b12,"Native_Dependencies.json").read_bytes()
    for group in ("Annual","Investment","Allocation","Fiscal"):
        a.write(out/(group+".csv"),(r for r in read(analyzed/group/TAG) if r["policy"]=="N3"))
    a.write(out/"Native_Annual.csv",raw)
    a.write(out/"Native_Fiscal.csv",(r for r in read(native/"Fiscal_BASE.csv") if r["policy"]=="N3"))
    for name in ("Schedule.json","Dependencies.json","Validation.json"):
        shutil.copyfile(native/name,out/("Native_"+name))
    for name in ("Cases.json","Jobs.json","Fixed_Expansion.csv"):
        shutil.copyfile(work/name,out/name)
    v=lambda r,n:float(r[n])
    error={}
    counts={}
    failures=[]
    def eq(name,x,y,t="money",key=""):
        d=abs(x-y)
        error[name]=max(error.get(name,0.),d)
        counts[name]=counts.get(name,0)+1
        if not math.isfinite(d) or d>TOLERANCES[t]:
            failures.append(dict(check=name,key=key,actual=x,expected=y,gap=d))
    base_support={(r["policy"],r["year"]):r for r in read(verified(b12,"Native_Annual.csv"))
                  if r["policy"] in ("SQ","F")}
    supports=[r for r in raw_all if r["policy"] in ("SQ","F")]
    assert len(supports)==len(base_support)==60
    shared_support_fields=("real_gdp_trn","nominal_gdp_trn","desired_real_trn","supply_potential_real_trn",
                           "consumption_real_trn","investment_real_trn","b5_b10_capital_close",
                           "b5_b10_ordinary_wanted","b5_b10_ordinary_authorized","b5_b10_labor_index",
                           "tax_revenue_trn","gg_pb","central_uncovered_need")
    for r in supports:
        assert not r.get("b5_b10_b123_applied_expansion")
        old=base_support[r["policy"],r["year"]]
        for n in shared_support_fields:
            eq("SQ_F_internal_vs_B122",v(r,n),v(old,n),key=r["policy"]+"/"+r["year"])
    results=[]
    reaction=[]
    replay_expansion=[]
    rates={(r["policy"],r["year"]):r["vat_standard_rate"] for r in read(
        pinned(args.cache,"b105","Annual_C_NEGATIVE_M05_OFF.csv")) if r["risk_case"]=="BACKGROUND"}
    expansion_now=[]
    weakness_now=[]
    for i,row in enumerate(raw):
        year=2026+i
        key=f"N3/{year}"
        state=inv[2][i]
        prior=an[2][i-1] if i else an[2][i]
        current=an[2][i]
        util=v(current,GDP)/v(current,"supply_potential_real_trn")
        growth=v(current,"desired_real_trn")/v(prior,"desired_real_trn")-1
        sales=v(current,GDP)/v(prior,GDP)-1
        expansion_now.append(max(0.,min(growth,util),1.-v(current,GDP)/v(current,"desired_real_trn")))
        weakness_now.append(min(max(0.,1.-util),max(0.,-growth,-sales)))
        strong=min(expansion_now[i-2:i]) if i>=2 else 0.
        weak=min(weakness_now[i-2:i]) if i>=2 else 0.
        b6=1.-min(.01,.1*v(prior,"unmet_demand_real_trn")/v(prior,"desired_real_trn")) if i else 1.
        skill=1.-min(.005,.1*weak)
        natural=v(row,"b5_b10_b123_natural_expansion")
        applied=v(row,"b5_b10_b123_applied_expansion")
        applied_fixed=e_schedule[i]["fixed_expansion"]
        exp_ref=external[i]
        for label,val,expected in (
            ("natural_E",natural,min(.1,2*strong)),("applied_E",applied,applied_fixed),
            ("persistent_expansion",v(state,"prevailing_expansion"),strong),
            ("persistent_weakness",v(state,"prevailing_weakness"),weak),
            ("B6",v(row,"b5_b10_b123_b6_factor"),b6),("skill",v(row,"b5_b10_skill_factor"),skill),
            ("unadjusted_labor_index",v(state,"labor_index")/(b6*skill),v(exp_ref,"native_labor")/v(exp_ref,"labor_anchor")),
            ("technology",v(state,"technology"),1.),("N3_VAT",v(row,"policy_vat_standard_rate"),float(rates["N3",str(year)]))):
            eq(label,val,expected,"index",key)
        for raw_field,ref_field in (("nonlabor_factor","nonlabor_factor"),("labor_native","native_labor"),
                                    ("labor_anchor","labor_anchor"),("population","population"),("old_core_native","old_core")):
            eq("captured_"+raw_field,v(row,"b5_b10_b123_"+raw_field),v(exp_ref,ref_field),
               "index" if raw_field=="nonlabor_factor" else "money",key)
        finance=v(state,"ordinary_finance")
        eq("wanted_formula",v(state,"ordinary_wanted"),finance*(.9-min(.35,2*weak)+applied),key=key)
        if not i:
            eq("real_anchor",v(current,GDP),580.,key=key)
            eq("nominal_anchor",v(current,"nominal_gdp_trn"),600.,key=key)
        line=dict(year=year)
        route=dict(year=year)
        for version,j in zip(VERSIONS,range(3)):
            for field in (*MACRO,*CAPITAL):
                r=(an if field in MACRO else inv)[j][i]
                line[f"{field}_{version}"]=r[field] if field=="binding" else a.num(r,field)
            st=inv[j][i]
            ef=min(.10,2*v(st,"prevailing_expansion"))
            wf=min(.35,2*v(st,"prevailing_weakness"))
            line[f"natural_E_{version}"]=ef
            line[f"applied_E_{version}"]=applied if j==2 else ef
            line[f"weakness_deduction_{version}"]=wf
            # This residual keeps channels other than the old core and usual investment shift intact.
            for label,value in (("unattributed_desired",v(an[j][i],"desired_real_trn")-v(st,"legacy_demand_core")-v(st,"demand_shift")),
                                ("desired_supply_ratio",v(an[j][i],"desired_real_trn")/v(an[j][i],"supply_potential_real_trn"))):
                route[f"{label}_{version}"]=value
        old_finance=v(inv[1][i],"ordinary_finance")
        old_e=line["applied_E_B122"]
        old_w=line["weakness_deduction_B122"]
        delta_finance=finance-old_finance
        delta_e=applied-old_e
        delta_w=line["weakness_deduction_B123"]-old_w
        route.update(wanted_finance=delta_finance*(.9-old_w+old_e),wanted_E=old_finance*delta_e,
                     wanted_weakness=-old_finance*delta_w,wanted_interaction=delta_finance*(delta_e-delta_w))
        route["wanted_reconstruction_residual"]=(v(state,"ordinary_wanted")-v(inv[1][i],"ordinary_wanted")
           -sum(route[n] for n in ("wanted_finance","wanted_E","wanted_weakness","wanted_interaction")))
        eq("wanted_change_decomposition",route["wanted_reconstruction_residual"],0.,key=key)
        reference=v(an[0][i],GDP)*.995**(-i)
        total=v(current,GDP)-v(an[1][i],GDP)
        gap=reference-v(an[1][i],GDP)
        route.update(tech_only_arithmetic=reference,b122_arithmetic_gap=gap,
                     fixed_E_total_effect_gdp=total,gap_recovered_share=total/gap if abs(gap)>TOLERANCES["money"] else None)
        for field in (*MACRO,*CAPITAL,"natural_E","applied_E","weakness_deduction"):
            if field=="binding":
                continue
            a0,a1,a2=(line[f"{field}_{version}"] for version in VERSIONS)
            if None not in (a0,a1,a2):
                line.update({field+"_B122_minus_B115":a1-a0,
                             field+"_B123_minus_B122":a2-a1,field+"_B123_minus_B115":a2-a0})
        for f in ("real_gdp_trn","desired_real_trn","consumption_real_trn","capital_open","capital_close",
                  "formation","ordinary_wanted","ordinary_authorized","allocation_transfer","demand_shift"):
            route[f+"_effect"]=line[f+"_B123_minus_B122"]
        replay_expansion.append(dict(year=year,natural_E=natural,applied_E=applied,fixed_E=applied_fixed,
            expansion_indicator=strong,weakness_indicator=weak,**{n:v(row,"b5_b10_b123_"+n)
                for n in ("nonlabor_factor","population","labor_native","labor_anchor","old_core_native")}))
        results.append(line)
        reaction.append(route)
    periods=[dict(version=version,supply_bound_years=sum(row[f"binding_{version}"]=="SUPPLY" for row in results),
                  first_demand_bound=next((r["year"] for r in results if r[f"binding_{version}"]=="DEMAND"),None),
                  gdp_cumulative=sum(r[f"{GDP}_{version}"] for r in results),gdp_2055=results[-1][f"{GDP}_{version}"])
             for version in VERSIONS]
    for name,rows in (("Comparison",results),("Reaction_Chain",reaction),("Expansion_Trace",replay_expansion),
                      ("Period_Summary",periods),("Checks_Focused",
                       [dict(check=n,comparisons=c,max_abs=error[n]) for n,c in counts.items()])):
        a.write(out/(name+".csv"),rows)
    if failures:
        a.write(out/"Check_Failures_Focused.csv",failures)
    status=dict(diagnostic_series=1,diagnostic_rows=30,internal_base_SQ_F_rows=60,internal_VAT_OFF_rows=90,
                fixed_checks=sum(int(r["n"]) for r in checks),fixed_failures=native_failures,
                focused_checks=sum(counts.values()),focused_failures=len(failures),tolerances=TOLERANCES)
    (out/"Validation.json").write_text(json.dumps(status,indent=2)+"\n")
    print(json.dumps(status))
    return bool(failures or native_failures)


if __name__=="__main__":
    sys.exit(main())
