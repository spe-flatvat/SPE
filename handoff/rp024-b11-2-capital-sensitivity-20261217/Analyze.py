"""Validate limited execution and attribute annual GDP and capital differences."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path

from Fetch import fetch, pinned, ROUTES
from Run import CONTROL, NH

KEY=("condition","path","risk_case","policy","year")
POLICIES=("SQ","F","N3")
SCOPES=("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")
GDP="real_gdp_trn"
PRICE="implicit_gdp_deflator"
CAPITAL=("capital_open","capital_close","formation","depreciation","repair","damage","capacity",
         "desired","technology","labor_index","disruption","labor","legacy_demand_core")
INVEST=("ordinary_finance","ordinary_funding_cap","ordinary_wanted","ordinary_authorized",
        "policy_net_orders","displaced","available_orders","delivery_ratio","financed_orders",
        "funding_reserve","ordinary_unfunded","investment_unfilled","before_price_funding_cap",
        "preceding_operating_proxy","demand_shift","prevailing_weakness","prevailing_expansion")
RECOVERY=("backlog_open_real_trn","backlog_real_trn","damage_tw_real_trn","damage_na_real_trn",
          "repairs_real_trn","work_units","need_work","physical_limit","funding_limit_work",
          "workforce_limit_b8","materials_limit_b8","public_reconstruction_nominal_trn",
          "direct_core_multiplier","direct_price_shock_pp","ordinary_room_nominal",
          "resolution_iterations","convergence_work_residual","supplemental_issue_residual")
MACRO=(GDP,"nominal_gdp_trn",PRICE,"consumption_real_trn","investment_real_trn","desired_real_trn",
       "supply_potential_real_trn","unmet_demand_real_trn","tax_revenue_trn","social_contributions",
       "gg_pb","central_interest_paid","central_debt","central_uncovered_need","public_reconstruction_nominal_trn")
FISCAL=("primary_revenue","primary_expenditure","pb","balance","debt_open","debt_close",
        "assets_open","assets_close","asset_acquisition","asset_drawdown","net_financing","net_issuance",
        "interest_paid","unallocated_cash","ordinary_issuance","supplemental_issue","frame_cap_nominal",
        "uncovered_need","tax","effective_interest_rate","net_redemption")
SINGLE=("initial_scope_only_nh","nonhousing_retention_normalized_K3","funding_only","neutral_utilization_100")


def read(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def write(path,rows):
    rows=list(rows)
    if not rows:
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",encoding="utf-8",newline="") as f:
        out=csv.DictWriter(f,keys,lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def num(row,key,default=None):
    v=row.get(key)
    return default if v in ("","N/A",None) else float(v)


def val(row,key):
    return num(row,key,0.)


def key(row):
    return tuple(row[k] for k in KEY)


class Checks:
    def __init__(self):
        self.cases={}
        self.failed=[]

    def add(self,name,a,b,ident,tol=2e-7):
        d=abs(a-b)
        r=self.cases.setdefault(name,dict(check=name,n=0,failed=0,max_abs=0.))
        r["n"]+=1
        r["max_abs"]=max(r["max_abs"],d)
        if not math.isfinite(d) or d>tol:
            r["failed"]+=1
            self.failed.append(dict(check=name,key="/".join(ident),actual=a,expected=b,difference=d))

    def bound(self,name,a,b,ident):
        self.add(name,max(0.,a-b),0.,ident)


def input_identity(cases):
    control=cases[CONTROL]
    for name,param in zip(SINGLE,("k","delta","cap","neutral"),strict=True):
        changed={k for k in ("k","delta","cap","neutral") if cases[name][k]!=control[k]}
        assert changed=={param}, (name,changed)
    mix=cases[NH]
    alt=cases["nonhousing_2020_2024_envelope100"]
    assert math.isclose(mix["cap"]*mix["neutral"],alt["cap"]*alt["neutral"],rel_tol=1e-15)
    assert (mix["k"],mix["delta"])==(alt["k"],alt["delta"])


def run(work,cache,out):
    cases=json.loads((work/"Cases.json").read_text())
    input_identity(cases)
    exposure=json.loads(fetch(cache,"5fa8272deacc7adc14b9229e66a8e55cc3ec73d5",
        "handoff/chatgpt-capital-recovery-addon-20261207/Parameters.json").read_text())
    fixed={}
    manifest_path=pinned(cache,"b105","Manifest.csv")
    manifest={r["path"]:r for r in read(manifest_path)}
    for route in ROUTES:
        for label,name in (("base",f"Annual_{route}_OFF.csv"),("b9",f"Annual_{route}_B9.csv"),
                           ("capital",f"Capital_{route}_OFF.csv"),("fiscal",f"Fiscal_{route}_OFF.csv"),
                           ("recovery",f"Recovery_{route}_OFF.csv")):
            path=pinned(cache,"b105",name)
            raw=path.read_bytes()
            assert len(raw)==int(manifest[name]["bytes"])
            assert hashlib.sha256(raw).hexdigest()==manifest[name]["sha256"]
            for row in read(path):
                row_key=(*key(row),row["scope"]) if label=="fiscal" else key(row)
                fixed[label,row_key]=row
    vat_path=pinned(cache,"b105","Policy_VAT_Trace.csv")
    vat_bytes=vat_path.read_bytes()
    assert hashlib.sha256(vat_bytes).hexdigest()==manifest[vat_path.name]["sha256"]
    vat_fixed={key(r):r for r in read(vat_path) if r["mode"]=="OFF" and r["scenario"]=="BASE"}
    # Expected scope is explicit, even if a native job failed before producing rows.
    combinations={(c,"C_NEGATIVE_M05","BACKGROUND") for c in cases}
    combinations.update((c,r,s) for c in (CONTROL,NH) for r,s in (
        ("A_NEGATIVE_M05","BACKGROUND"),("C_BASE_1PCT","BACKGROUND"),("C_NEGATIVE_M05","COMPOUND")))
    checks=Checks()
    status=[]
    values={}
    for case,route,risk in sorted(combinations):
        tag=f"{case}__{route}__{risk}"
        src=work/"native"/tag
        if not (src/"Validation.json").exists():
            status.append(dict(job=tag,rows=0,unconverged=None,status="EXECUTION_FAILED"))
            continue
        family,path=route.split("_",1)
        q=cases[case]
        arr=[r for r in read(src/"Annual_BASE.csv") if r["scenario"]=="BASE"]
        fiscal={(*key(r),r["scope"]):r for r in read(src/"Fiscal_BASE.csv") if r["scenario"]=="BASE"}
        expect={(family,path,risk,p,str(y)) for p in POLICIES for y in range(2026,2056)}
        if set(map(key,arr))!=expect or len(arr)!=90 or len(fiscal)!=360:
            raise ValueError(f"Native keys differ for {tag}")
        native={key(r):r for r in arr}
        vat_actual={key(r):r for r in read(src/"VAT_Trace.csv") if r["scenario"]=="BASE"}
        annual,invest,recovery,fisc=[],[],[],[]
        for r in sorted(arr,key=key):
            k=key(r)
            ident=(case,*k)
            p=k[3]
            year=int(k[-1])
            previous=(*k[:-1],str(year-1))
            initial=year==2026
            g=lambda n:val(r,n)
            a=lambda n:val(r,"b5_b10_"+n)
            opt=lambda n:num(r,"b5_b10_"+n)
            prior_gdp=580. if initial else val(native[previous],GDP)
            k0=580*q["k"]
            cast={name:g(name) for name in MACRO}
            demand,capacity=cast["desired_real_trn"],cast["supply_potential_real_trn"]
            bind="ANCHOR" if initial else "SUPPLY" if capacity<demand-1e-7 else "DEMAND" if demand<capacity-1e-7 else "TIE"
            ordered={**dict(zip(KEY,k,strict=True)), "case":case}
            conv=r["resolution_converged"]=="True"
            y={**ordered,**cast,"binding":bind,"converged":conv,
               "household_real_resources":g("household_resource_nominal_trn")/g(PRICE),
               "central_debt_gdp_pct":100*g("central_debt")/g("nominal_gdp_trn"),
               "inflation_pct":None if initial else 100*math.expm1(g("b5_b7_log_inflation")),
               "capital_close":a("capital_close"),"capital_retention":a("capital_close")/k0,
               "formation":a("formation"),"depreciation":a("depreciation"),
               "net_formation":a("formation")-a("depreciation"),
               "formation_cfc":None if initial else a("formation")/a("depreciation"),
               "formation_lag_gdp":None if initial else a("formation")/prior_gdp,
               "formation_gdp":None if initial else a("formation")/g(GDP),
               "depreciation_gdp":None if initial else a("depreciation")/g(GDP),
               "backlog_real_trn":g("backlog_real_trn"),"work_units":g("work_units"),
               "capacity_capital_factor":((a("capital_open")-a("damage"))/k0)**.35,
               "capacity_labor_factor":a("labor_index")**.65,"technology":a("technology"),
               "disruption":a("disruption"),
               "ordinary_authorized":a("ordinary_authorized"),
               "demand_shift":a("demand_shift"),
               "funding_to_formation_gap":a("ordinary_finance")-a("formation"),
               "legacy_demand_core":a("legacy_demand_core")}
            b10,b9=fixed["base",k],fixed["b9",k]
            for metric in (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt",
                           "central_interest_paid","central_uncovered_need","household_real_resources",
                           "supply_potential_real_trn","desired_real_trn","backlog_real_trn"):
                y["delta_b10_"+metric]=y[metric]-val(b10,metric)
            y["b9_reference_real_gdp"]=num(b9,GDP)
            y["delta_b9_real_gdp"]=y[GDP]-y["b9_reference_real_gdp"]
            y["delta_b10_capital_close"]=a("capital_close")-val(fixed["capital",k],"capital_close")
            annual.append(y)
            values[ident]=y
            def check(name,x,z,tol=2e-7):
                checks.add(name,x,z,ident,tol)
            def bound(name,x,z):
                checks.bound(name,x,z,ident)
            check("nominal_real",g(GDP)*g(PRICE),g("nominal_gdp_trn"))
            check("output_min",g(GDP),min(demand,capacity))
            check("capacity",capacity,580*a("technology")*a("disruption")*
                  y["capacity_capital_factor"]*y["capacity_labor_factor"])
            check("capital_stock_flow",a("capital_close"),
                  a("capital_open")+a("formation")-a("depreciation")+a("repair")-a("damage"))
            check("capital_wear",a("depreciation"),0. if initial else a("capital_open")*q["delta"])
            check("ordinary_envelope",a("ordinary_finance"),0. if initial else prior_gdp*(
                  q["delta"]*k0/580 if q["linked"] else q["cap"]))
            check("investment_demand_delta",a("demand_shift"),a("ordinary_authorized")-(0. if initial else .15*prior_gdp))
            check("decision",a("ordinary_authorized"),min(a("ordinary_funding_cap"),a("ordinary_wanted")))
            check("funding_reserve",a("funding_reserve"),a("ordinary_funding_cap")-a("ordinary_authorized"))
            factor=num(r,"b5_b7_finance_price_factor")
            preprice=opt("before_price_funding_cap")
            if preprice is not None and factor is not None:
                check("price_adjusted_funding",a("ordinary_funding_cap"),min(preprice,preprice*factor))
                check("preprice_margin_cap",preprice,min(a("ordinary_finance"),max(0.,a("preceding_operating_proxy"))))
            rate=q["neutral"]-min(.35,2*a("prevailing_weakness"))+min(1-q["neutral"],2*a("prevailing_expansion"))
            check("wanted",a("ordinary_wanted"),a("ordinary_finance")*rate)
            check("orders",a("available_orders"),max(0.,a("financed_orders")-a("displaced")))
            check("policy_order_bridge",a("financed_orders"),0. if initial else max(
                  0.,a("ordinary_authorized")+a("policy_net_orders")))
            check("delivery",a("formation"),a("available_orders")*a("delivery_ratio"))
            check("delivery_rate",a("delivery_ratio"),min(1.,g(GDP)/demand))
            bound("cap_prior_margin",a("ordinary_funding_cap"),min(a("ordinary_finance"),max(0.,a("preceding_operating_proxy"))))
            check("external_price_reference",g("b5_b7_external_reference"),.02)
            check("disaster_direct_price",g("direct_price_shock_pp"),val(fixed["recovery",k],"direct_price_shock_pp"))
            for n in ("damage_tw_real_trn","direct_core_multiplier"):
                check("fixed_"+n,g(n),val(fixed["recovery",k],n))
            expected_na=(g("capital_open_real_trn")*(1-exposure["depreciation"])*exposure["damage"]["na"]
                         if risk=="COMPOUND" and year==2031 else 0.)
            if risk=="COMPOUND" and initial:
                check("initial_legacy_exposure",g("capital_open_real_trn"),exposure["productive_pool"])
            check("legacy_exposure_intensity",g("damage_na_real_trn"),expected_na)
            check("repair_once",a("repair"),g("repairs_real_trn"))
            check("backlog",g("backlog_real_trn"),g("backlog_open_real_trn")+a("damage")-a("repair"))
            if risk!="BACKGROUND":
                check("work_ceiling",g("work_units"),min(g("need_work"),g("physical_limit"),g("funding_limit_work")))
                check("work_repair",a("repair"),.85*g("work_units"))
                check("physical_ceiling",g("physical_limit"),min(g("workforce_limit_b8"),g("materials_limit_b8")))
                if conv:
                    bound("converged_work_residual",g("convergence_work_residual"),1e-9)
                    bound("converged_issue_residual",g("supplemental_issue_residual"),1e-9)
            if initial:
                check("real_anchor",g(GDP),580.)
                check("nominal_anchor",g("nominal_gdp_trn"),600.)
                check("capital_anchor",a("capital_open"),k0)
            else:
                check("capital_lag",a("capital_open"),val(native[previous],"b5_b10_capital_close"))
                check("price_rollforward",math.log(g(PRICE)/val(native[previous],PRICE)),g("b5_b7_log_inflation"))
            if p=="F":
                check("F_statutory_VAT",g("policy_vat_standard_rate"),val(b10,"vat_standard_rate"))
                for rate_col in ("standard_rate","food_rate","statutory_fixed_basket_index_2026_100"):
                    check("F_VAT_fixed_"+rate_col,float(vat_actual[k][rate_col]),float(vat_fixed[k][rate_col]))
            for scope in SCOPES:
                f=fiscal[(*k,scope)]
                v=lambda n:val(f,n)
                check("fiscal_pb",v("pb"),v("primary_revenue")-v("primary_expenditure"))
                check("fiscal_debt",v("debt_close"),v("debt_open")+v("net_financing"))
                check("fiscal_assets",v("assets_close"),v("assets_open")+v("asset_acquisition")-v("asset_drawdown"))
                check("fiscal_cash",v("unallocated_cash"),v("balance")+v("net_financing")+v("asset_drawdown")-v("asset_acquisition"))
                check("OFF_supplemental",v("supplemental_issue"),0.)
                if scope=="CENTRAL":
                    bound("central_ordinary_issuance_cap",v("ordinary_issuance"),v("frame_cap_nominal"))
                    check("central_annual_uncovered",g("central_uncovered_need"),v("uncovered_need"))
                    check("central_annual_interest",g("central_interest_paid"),v("interest_paid"))
                if not initial:
                    check("fiscal_debt_lag",v("debt_open"),val(fiscal[(*previous,scope)],"debt_close"))
                fisc.append({**ordered,"scope":scope,**{n:num(f,n) for n in FISCAL}})
                if case==CONTROL:
                    for n in FISCAL:
                        if num(f,n) is not None and num(fixed["fiscal",(*k,scope)],n) is not None:
                            check("fixed_fiscal_control",v(n),val(fixed["fiscal",(*k,scope)],n))
            for n in ("balance","debt_close","net_issuance","interest_paid"):
                check("GG_sum",val(fiscal[(*k,SCOPES[-1])],n),sum(val(fiscal[(*k,s)],n) for s in SCOPES[:3]))
            if case==CONTROL:
                for n in (*MACRO,"household_real_resources","central_debt_gdp_pct"):
                    fixed_n="central_debt_pct" if n=="central_debt_gdp_pct" else n
                    check("fixed_macro_control",y[n],val(b10,fixed_n))
                for n in CAPITAL:
                    check("fixed_capital_control",a(n),val(fixed["capital",k],n))
                for n in RECOVERY:
                    if num(r,n) is not None and num(fixed["recovery",k],n) is not None:
                        check("fixed_recovery_control",g(n),val(fixed["recovery",k],n))
            invest.append({**ordered,**{n:opt(n) for n in (*CAPITAL,*INVEST)},
                           "capacity_capital_factor":y["capacity_capital_factor"],
                           "capacity_labor_factor":y["capacity_labor_factor"],
                           "net_formation":y["net_formation"],"formation_cfc":y["formation_cfc"],
                           "formation_gdp":y["formation_gdp"],"formation_lag_gdp":y["formation_lag_gdp"],
                           "ordinary_envelope_minus_formation":y["funding_to_formation_gap"]})
            recovery.append({**ordered,**{n:num(r,n) for n in RECOVERY},
                "legacy_exposure_open":num(r,"capital_open_real_trn"),
                "legacy_exposure_depreciation":num(r,"depreciation_real_trn"),
                "b10_absolute_damage_na":val(fixed["recovery",k],"damage_na_real_trn"),
                "realized_damage_na_delta":g("damage_na_real_trn")-val(fixed["recovery",k],"damage_na_real_trn")})
        write(out/"Annual"/f"{tag}.csv",annual)
        write(out/"Investment"/f"{tag}.csv",invest)
        write(out/"Fiscal"/f"{tag}.csv",fisc)
        if risk=="COMPOUND":
            write(out/"Recovery"/f"{tag}.csv",recovery)
        status.append(dict(job=tag,rows=len(arr),unconverged=sum(not x["converged"] for x in annual),status="EXECUTED"))
    derive(values,cases,out,checks)
    write(out/"Checks.csv",checks.cases.values())
    failures=out/"Check_Failures.csv"
    if checks.failed:
        write(failures,checks.failed)
    elif failures.exists():
        failures.unlink()
    write(out/"Execution.csv",status)
    print(json.dumps(dict(jobs=len(status),rows=len(values),checks=sum(x["n"] for x in checks.cases.values()),
          failures=len(checks.failed),unconverged=sum(not v["converged"] for v in values.values()))))


def derive(values,cases,out,checks):
    grouped=defaultdict(list)
    for ident,r in values.items():
        grouped[ident[:-1]].append(r)
    series=[]
    for ident,seq in sorted(grouped.items()):
        seq.sort(key=lambda r:r["year"])
        tail=seq[-1]
        aggregate=dict(zip(("case",*KEY[:-1]),ident,strict=True))
        aggregate.update(supply_years=sum(r["binding"]=="SUPPLY" for r in seq),
            demand_years=sum(r["binding"]=="DEMAND" for r in seq),
            cum_delta_gdp_b10=sum(r["delta_b10_"+GDP] for r in seq),
            cum_unmet=sum(r["unmet_demand_real_trn"] for r in seq),
            cum_formation=sum(r["formation"] for r in seq),cum_depreciation=sum(r["depreciation"] for r in seq),
            cum_net_formation=sum(r["net_formation"] for r in seq),
            mean_formation_gdp=sum(r["formation_gdp"] for r in seq[1:])/29,
            mean_depreciation_gdp=sum(r["depreciation_gdp"] for r in seq[1:])/29,
            mean_formation_cfc=sum(r["formation_cfc"] for r in seq[1:])/29,
            mean_demand_shift=sum(r["demand_shift"] for r in seq[1:])/29,
            cumulative_delta_central_interest=sum(r["delta_b10_central_interest_paid"] for r in seq))
        aggregate.update({"cum_delta_b10_"+n:sum(r["delta_b10_"+n] for r in seq) for n in (
            "nominal_gdp_trn","tax_revenue_trn","gg_pb","central_uncovered_need","household_real_resources",
            "supply_potential_real_trn","desired_real_trn")})
        aggregate.update({"cum_"+n:sum(r[n] for r in seq) for n in ("demand_shift",
            "desired_real_trn","ordinary_authorized","funding_to_formation_gap","supply_potential_real_trn")})
        aggregate.update({n+"_2055":v for n,v in tail.items() if n not in (*KEY,"case")})
        series.append(aggregate)
    write(out/"Series_Comparison.csv",series)
    decomp=[]; interaction=[]; crisis=[]
    for (c,f,p,risk,policy,t),r in sorted(values.items()):
        ident=(c,f,p,risk,policy,t)
        self_control=values.get((CONTROL,f,p,risk,policy,t))
        if self_control is not None:
            b=self_control
            d0,s0=b["desired_real_trn"],b["supply_potential_real_trn"]
            d1,s1=r["desired_real_trn"],r["supply_potential_real_trn"]
            demand=.5*((min(d1,s0)-min(d0,s0))+(min(d1,s1)-min(d0,s1)))
            supply=.5*((min(d0,s1)-min(d0,s0))+(min(d1,s1)-min(d1,s0)))
            dx=s1-s0
            logmean=dx/math.log(s1/s0) if abs(dx)>1e-10 else .5*(s0+s1)
            factors={name:logmean*math.log(r[name]/b[name]) for name in
                     ("capacity_capital_factor","capacity_labor_factor","technology","disruption")}
            checks.add("GDP_decomposition",r[GDP]-b[GDP],demand+supply,ident)
            checks.add("capacity_decomposition",dx,sum(factors.values()),ident)
            nominal_real_contribution=(r[GDP]-b[GDP])*(r[PRICE]+b[PRICE])/2
            nominal_price_contribution=(r[PRICE]-b[PRICE])*(r[GDP]+b[GDP])/2
            nominal_delta=r["nominal_gdp_trn"]-b["nominal_gdp_trn"]
            checks.add("nominal_delta_decomposition",nominal_delta,
                       nominal_real_contribution+nominal_price_contribution,ident)
            decomp.append(dict(zip(("case",*KEY),ident,strict=True))|dict(gdp_delta=r[GDP]-b[GDP],
                nominal_delta=nominal_delta,nominal_real_contribution=nominal_real_contribution,
                nominal_price_contribution=nominal_price_contribution,
                demand_contribution=demand,supply_contribution=supply,capacity_delta=dx,**factors))
        if c==NH and f=="C" and p=="NEGATIVE_M05" and risk=="BACKGROUND":
            block={n:values.get((n,f,p,risk,policy,t)) for n in (CONTROL,*SINGLE,
                         "nonhousing_2020_2024_envelope100","linked_envelope_at_nh_scale")}
            if all(v is not None for v in block.values()):
                for n in (GDP,"capital_close","net_formation","formation","supply_potential_real_trn",
                          "desired_real_trn","gg_pb","central_uncovered_need"):
                    baseline=block[CONTROL][n]
                    singles={s:block[s][n]-baseline for s in SINGLE}
                    total=r[n]-baseline
                    interaction.append(dict(policy=policy,year=t,metric=n,combined_delta=total,
                        **singles,sum_applicable_single_changes=sum(singles[s] for s in SINGLE[:3]),
                        interaction_residual=total-sum(singles[s] for s in SINGLE[:3]),
                        alt_100_minus_90=block["nonhousing_2020_2024_envelope100"][n]-r[n],
                        linked_minus_90=block["linked_envelope_at_nh_scale"][n]-r[n]))
        if risk=="COMPOUND":
            own=values.get((c,f,p,"BACKGROUND",policy,t))
            sq=values.get((c,f,p,"BACKGROUND","SQ",t))
            off=values.get((CONTROL,f,p,risk,policy,t))
            off_own=values.get((CONTROL,f,p,"BACKGROUND",policy,t))
            if all(v is not None for v in (own,sq,off,off_own)):
                gap=r[GDP]-own[GDP]
                basegap=off[GDP]-off_own[GDP]
                bg=own[GDP]-off_own[GDP]
                level=r[GDP]-off[GDP]
                checks.add("crisis_difference_split",level,bg+gap-basegap,ident)
                crisis.append(dict(case=c,policy=policy,year=t,gdp=r[GDP],own_peacetime=own[GDP],
                    same_case_sq_peacetime=sq[GDP],b10_absolute=off[GDP],own_gap=gap,
                    sq_gap=r[GDP]-sq[GDP],b10_absolute_delta=level,peacetime_level_delta=bg,
                    crisis_gap_change=gap-basegap,apparent_improvement=bg< -1e-7 and gap>basegap+1e-7 and level<=1e-7,
                    crisis_exceeds_own_peacetime=gap>1e-7,crisis_binding=r["binding"],
                    peacetime_binding=own["binding"],capital_gap=r["capital_close"]-own["capital_close"],
                    formation_gap=r["formation"]-own["formation"],backlog=r["backlog_real_trn"]))
    write(out/"GDP_Decomposition.csv",decomp)
    dec_groups=defaultdict(list)
    for r in decomp:
        dec_groups[(r["case"],r["condition"],r["path"],r["risk_case"],r["policy"])].append(r)
    parts=("gdp_delta","demand_contribution","supply_contribution","capacity_delta",
           "nominal_delta","nominal_real_contribution","nominal_price_contribution",
           "capacity_capital_factor","capacity_labor_factor","technology","disruption")
    write(out/"GDP_Decomposition_Summary.csv",[
          dict(zip(("case",*KEY[:-1]),k,strict=True)) |
          {n+"_sum":sum(r[n] for r in seq) for n in parts} |
          {n+"_2055":seq[-1][n] for n in parts} for k,seq in dec_groups.items()])
    write(out/"Interaction.csv",interaction)
    write(out/"Crisis_Comparison.csv",crisis)
    cr=defaultdict(list)
    for row in crisis:
        cr[row["case"],row["policy"]].append(row)
    write(out/"Crisis_Summary.csv",[dict(case=c,policy=p,years=len(seq),
           cumulative_own_gap=sum(x["own_gap"] for x in seq),cumulative_sq_gap=sum(x["sq_gap"] for x in seq),
           cumulative_b10_delta=sum(x["b10_absolute_delta"] for x in seq),
           apparent_years=sum(x["apparent_improvement"] for x in seq),
           above_own_years=sum(x["crisis_exceeds_own_peacetime"] for x in seq),
           **{n+"_2055":v for n,v in seq[-1].items() if n not in ("case","policy","year")})
           for (c,p),seq in cr.items()])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("work","cache","out"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.cache,a.out)
