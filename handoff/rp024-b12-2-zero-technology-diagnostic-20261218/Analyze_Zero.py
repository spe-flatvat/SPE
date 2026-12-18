"""Compare the single B12-2 native job with fixed B11-5 and attribute log changes."""
import argparse
import runpy
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

from Run_Zero import ROUTE, TOLERANCES

POLICIES=("SQ","F","N3")
MODE="B113_reallocation"
RISK="BACKGROUND"
TAG=f"{MODE}__{ROUTE}__{RISK}.csv"
GDP="real_gdp_trn"
ALPHA=.35
ANNUAL=(GDP,"nominal_gdp_trn","desired_real_trn","supply_potential_real_trn","unmet_demand_real_trn",
        "consumption_real_trn","investment_real_trn","household_real_resources","implicit_gdp_deflator",
        "inflation_pct","tax_revenue_trn","social_contributions","gg_pb","central_debt","central_interest_paid",
        "central_uncovered_need","public_reconstruction_nominal_trn")
INVESTMENT=("technology","capital_open","capital_close","formation","depreciation","formation_cfc",
            "ordinary_finance","ordinary_wanted","ordinary_funding_cap","ordinary_authorized",
            "delivery_ratio","allocation_transfer","labor_index","legacy_demand_core")


def checked(root,name):
    with (root/"Manifest.csv").open(newline="") as f:
        entry=next(row for row in csv.DictReader(f) if row["path"]==name)
    b=(root/name).read_bytes()
    assert len(b)==int(entry["bytes"]) and hashlib.sha256(b).hexdigest()==entry["sha256"],name
    return root/name


def weakness(current,previous):
    slack=max(0.,1.-float(current[GDP])/float(current["supply_potential_real_trn"]))
    sales=float(current[GDP])/float(previous[GDP])-1.
    orders=float(current["desired_real_trn"])/float(previous["desired_real_trn"])-1.
    return min(slack,max(0.,-sales,-orders))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("engine","baseline","audit","cache","work","out"):
        p.add_argument("--"+n,type=Path,required=True)
    args=p.parse_args()
    sys.path.insert(0,str(args.engine.resolve()))
    import Analyze as A
    from Fetch import fetch, pinned
    out,work=args.out,args.work
    out.mkdir(parents=True,exist_ok=True)
    normalized=work/"checked"
    A.run(work,args.cache,normalized)
    fixed_checks=A.read(normalized/"Checks.csv")
    failures=sum(int(r["failed"]) for r in fixed_checks)
    A.write(out/"Checks_Fixed_Analyzer.csv",fixed_checks)
    if failures:
        shutil.copyfile(normalized/"Check_Failures.csv",out/"Check_Failures_Fixed_Analyzer.csv")
    old_annual=f"Annual/{ROUTE}__{MODE}__{RISK}.csv"
    base=args.baseline
    old=[A.read(checked(base,name)) for name in (old_annual,"Investment/"+TAG)]
    checked(args.audit,"Report.md")
    audit=A.read(checked(args.audit,"Results/Contribution_Annual.csv"))
    audit={(r["policy"],int(r["year"])):r for r in audit if r["version"]=="B11-5:reallocation" and r["path"]==ROUTE}
    assert len(audit)==90
    new=[A.read(normalized/group/TAG) for group in ("Annual","Investment")]
    native=work/"native"/f"{MODE}__{ROUTE}"
    raw=A.read(native/"Annual_BASE.csv")
    assert len(raw)==len(new[0])==len(new[1])==90
    expected={("C","NEGATIVE_M05",RISK,p,str(y)) for p in POLICIES for y in range(2026,2056)}
    assert all({A.key(r) for r in ledger}==expected and len(ledger)==90 for ledger in (raw,*new,*old))
    raw_by_key={A.key(r):r for r in raw}
    const=json.loads((work/"Cases.json").read_text())[MODE]
    assert const==json.loads(checked(args.engine,"Cases.json").read_text())[MODE]
    schedule=json.loads((native/"Schedule.json").read_text())
    fixed_schedules=json.loads(checked(args.engine,"Native_Schedules.json").read_text())
    assert schedule==fixed_schedules[f"{MODE}__{ROUTE}"]
    k0=580*const["k"]
    external={(r["policy"],int(r["year"])):r for r in A.read(out/"External_Path_Trace.csv")}
    assert len(external)==90
    sens = fetch(args.cache,"0311d99ee2efe96591c2f592167d5f0c742a71b9",
                 "handoff/claude-supply-side-audit-n3-gap-20261203/Code/Sens_Run.py")
    events=runpy.run_path(str(sens))["EVENTS"]
    backgrounds={year:math.prod(1-loss for start,kind,loss in events
                                if start==year and kind in ("climate","disaster"))
                 for year in range(2026,2056)}
    vat={(r["policy"],r["year"]):r["vat_standard_rate"] for r in A.read(
        pinned(args.cache,"b105","Annual_C_NEGATIVE_M05_OFF.csv")) if r["risk_case"]=="BACKGROUND"}
    maxima={}
    checks={}
    focused_failures=[]
    def eq(name,a,b,key,kind="indexes_and_log"):
        gap=abs(a-b)
        maxima[name]=max(maxima.get(name,0.),gap)
        checks[name]=checks.get(name,0)+1
        if not math.isfinite(gap) or gap>TOLERANCES[kind]:
            focused_failures.append(dict(check=name,key=key,actual=a,expected=b,gap=gap))

    for source,destination in (("Annual_BASE.csv","Native_Annual.csv"),("Fiscal_BASE.csv","Native_Fiscal.csv"),
                              ("VAT_Trace.csv","VAT_Trace.csv"),("Schedule.json","Native_Schedule.json"),
                              ("Dependencies.json","Native_Dependencies.json"),("Validation.json","Native_Validation.json")):
        shutil.copyfile(native/source,out/destination)
    for group in ("Annual","Investment","Allocation","Fiscal"):
        shutil.copyfile(normalized/group/TAG,out/f"{group}.csv")
    shutil.copyfile(work/"Cases.json",out/"Cases.json")
    shutil.copyfile(work/"Jobs.json",out/"Jobs.json")
    compare=[]
    decomp=[]
    sums=[]
    for policy in POLICIES:
        selection=lambda ledger:sorted((r for r in ledger if r["policy"]==policy),key=lambda r:int(r["year"]))
        before_a,before_i=map(selection,old)
        after_a,after_i=map(selection,new)
        sums_formation={0:[0.,0.],1:[0.,0.]}
        for j,(bo,bi,an,ai) in enumerate(zip(before_a,before_i,after_a,after_i,strict=True)):
            year=2026+j
            key=f"{policy}/{year}"
            native_row=raw_by_key[A.key(an)]
            assert an["converged"]=="True"
            eq("supply_technology_zero_growth",A.val(ai,"technology"),1.,key)
            eq("baseline_supply_technology",A.val(bi,"technology"),.995**j,key)
            external_row=external[policy,year]
            eq("observed_old_demand_nonlabor_factor",A.val(external_row,"nonlabor_factor"),
               .995**j*backgrounds[year],key)
            if policy=="N3":
                eq("fixed_exported_policy_vat",float(native_row["policy_vat_standard_rate"]),
                   float(vat[policy,str(year)]),key)
            eq("fixed_disruption",A.val(ai,"disruption"),A.val(bi,"disruption"),key)
            eq("GDP_min",A.val(an,GDP),min(A.val(an,"desired_real_trn"),A.val(an,"supply_potential_real_trn")),key,"levels_real_trn")
            if not j:
                for metric,value in ((GDP,580.),("nominal_gdp_trn",600.)):
                    eq(metric+"_anchor",A.val(an,metric),value,key,"levels_real_trn")
                eq("opening_asset_anchor",A.val(ai,"capital_open"),k0,key,"levels_real_trn")
            c=dict(policy=policy,year=year,binding_before=bo["binding"],binding_after=an["binding"],
                   external_legacy_nonlabor_rate=-.005,
                   fixed_legacy_background_factor=backgrounds[year],
                   observed_legacy_nonlabor_factor=A.val(external_row,"nonlabor_factor"))
            for keys,left,right in ((ANNUAL,bo,an),(INVESTMENT,bi,ai)):
                for field in keys:
                    a,b=A.num(left,field),A.num(right,field)
                    c.update({field+"_before":a,field+"_after":b,
                              field+"_delta":None if a is None or b is None else b-a})
            math_only=A.val(bo,GDP)*.995**(-j)
            c.update(gdp_tech_only_arithmetic=math_only,gdp_actual_minus_arithmetic=A.val(an,GDP)-math_only,
                     demand_supply_ratio_before=A.val(bo,"desired_real_trn")/A.val(bo,"supply_potential_real_trn"),
                     demand_supply_ratio_after=A.val(an,"desired_real_trn")/A.val(an,"supply_potential_real_trn"))
            factors=[]
            for side,macro,invest,current,stock in ((0,bo,bi,before_a,before_i),(1,an,ai,after_a,after_i)):
                lag=0. if not j else A.val(current[j-1],"unmet_demand_real_trn")/A.val(current[j-1],"desired_real_trn")
                b6=1.-min(.01,.1*lag)
                persistent=min(weakness(current[j-1],current[j-2]),
                               weakness(current[j-2],current[j-3]) if j>=3 else 0.) if j>=2 else 0.
                skill=1.-min(.005,.1*persistent)
                unadjusted=A.val(invest,"labor_index")/(b6*skill)
                eq(f"persistent_weakness_{side}",A.val(invest,"prevailing_weakness"),persistent,key)
                if side==1:
                    eq("native_skill_factor",A.val(native_row,"b5_b10_skill_factor"),skill,key)
                eq(f"native_labor_matches_observed_path_{side}",unadjusted,
                   A.val(external_row,"native_labor")/A.val(external_row,"labor_anchor"),key)
                unadjusted_core=A.val(invest,"legacy_demand_core")/(b6**.65 if policy=="N3" else 1.)
                eq(f"legacy_core_matches_preserved_path_{side}",unadjusted_core,
                   A.val(external_row,"old_core"),key,"levels_real_trn")
                label="after" if side else "before"
                c.update({f"labor_b6_{label}":b6,f"labor_skill_{label}":skill,
                          f"labor_native_index_{label}":unadjusted,
                          f"legacy_core_unadjusted_{label}":unadjusted_core,
                          f"observed_population_{label}":A.val(external_row,"population")})
                # B12-1 stored the common demographic and per-capita labor log terms.
                prior=audit[policy,year]
                population_log=float(prior["ln_labor_pop"])
                perpop_log=float(prior["ln_labor_perpop"])
                c[f"population_index_{label}"]=math.exp(population_log/(1-ALPHA))
                if j:
                    previous=stock[j-1]
                    opening=A.val(previous,"capital_open")
                    formation=A.val(previous,"formation")+A.val(previous,"repair")
                    reduction=A.val(previous,"depreciation")+A.val(previous,"damage")
                    net=opening+formation-reduction
                    f=.5*(math.log((opening+formation)/opening)+math.log(net/(opening-reduction)))
                    sums_formation[side][0]+=ALPHA*f
                    sums_formation[side][1]+=ALPHA*(math.log(net/opening)-f)
                    eq(f"capital_rollforward_{side}",A.val(invest,"capital_open"),net,key,"levels_real_trn")
                effective=A.val(invest,"capital_open")-A.val(invest,"damage")
                cap=A.val(macro,"supply_potential_real_trn")
                y=A.val(macro,GDP)
                terms=dict(ln_technology=math.log(A.val(invest,"technology")),
                           ln_capital=ALPHA*math.log(effective/k0),ln_labor_population=population_log,
                           ln_labor_per_population=perpop_log,
                           ln_labor_policy_native=(1-ALPHA)*math.log(unadjusted)-population_log-perpop_log,
                           ln_labor_b6_skill=(1-ALPHA)*math.log(b6*skill),
                           ln_disruption=math.log(A.val(invest,"disruption")),
                           ln_demand_utilization=math.log(y/cap))
                eq(f"ln_GDP_reconstructed_{side}",sum(terms.values()),math.log(y/580),key)
                eq(f"supply_reconstructed_{side}",580*math.exp(sum(v for n,v in terms.items() if n!="ln_demand_utilization")),
                   cap,key,"levels_real_trn")
                eq(f"capital_attribution_{side}",sum(sums_formation[side])+ALPHA*math.log(effective/A.val(invest,"capital_open")),
                   terms["ln_capital"],key)
                factors.append(dict(**terms,ln_capital_formation=sums_formation[side][0],
                                    ln_capital_depreciation=sums_formation[side][1],ln_gdp=math.log(y/580)))
            d=dict(policy=policy,year=year)
            for field in factors[0]:
                before,after=(entry[field] for entry in factors)
                d.update({field+"_before":before,field+"_after":after,field+"_delta":after-before})
            decomp.append(d)
            compare.append(c)
        block=compare[-30:]
        s=dict(policy=policy,
               supply_bound_before=sum(r["binding_before"]=="SUPPLY" for r in block),
               supply_bound_after=sum(r["binding_after"]=="SUPPLY" for r in block),
               demand_bound_after=sum(r["binding_after"]=="DEMAND" for r in block),
               cumulative_real_gdp_delta=sum(r[GDP+"_delta"] for r in block),
               real_gdp_cagr_before=(block[-1][GDP+"_before"]/580)**(1/29)-1,
               real_gdp_cagr_after=(block[-1][GDP+"_after"]/580)**(1/29)-1)
        s.update({k:v for k,v in block[-1].items() if k not in ("policy","year")})
        sums.append(s)
    A.write(out/"Comparison.csv",compare)
    A.write(out/"Contributions.csv",decomp)
    A.write(out/"Summary_2055.csv",sums)
    A.write(out/"Checks_Focused.csv",(dict(check=k,comparisons=n,max_abs=maxima[k]) for k,n in checks.items()))
    if focused_failures:
        A.write(out/"Check_Failures_Focused.csv",focused_failures)
    info=dict(native_series=3,annual_rows=90,baseline_series_reused=3,fixed_checks=sum(int(r["n"]) for r in fixed_checks),
              fixed_failures=failures,focused_checks=sum(checks.values()),focused_failures=len(focused_failures),
              tolerances=TOLERANCES,convergence_failures=0,scope="C/NEGATIVE_M05 BACKGROUND B113_reallocation")
    (out/"Validation.json").write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info))
    return bool(failures or focused_failures)


if __name__=="__main__":
    sys.exit(main())
