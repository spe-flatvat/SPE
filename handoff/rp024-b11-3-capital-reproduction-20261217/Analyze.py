"""Validate limited execution and attribute annual GDP and capital differences."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path

from Fetch import fetch, pinned, ROUTES
from Run import OFF, IMPROVED, NH, B112_PIN, B112_DIR
from Allocation import allocate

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


def basis(cache, directory):
    path=fetch(cache,B112_PIN,B112_DIR+"/"+directory)
    manifest=fetch(cache,B112_PIN,B112_DIR+"/Manifest.csv")
    entry=next(r for r in read(manifest) if r["path"]==directory)
    raw=path.read_bytes()
    assert len(raw)==int(entry["bytes"]) and hashlib.sha256(raw).hexdigest()==entry["sha256"]
    return path


def run(work,cache,out):
    cases=json.loads((work/"Cases.json").read_text())
    assert cases[OFF]==cases[IMPROVED]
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
    combinations=[(OFF,"C_NEGATIVE_M05","BACKGROUND"),(IMPROVED,"C_NEGATIVE_M05","BACKGROUND"),
                  (IMPROVED,"C_NEGATIVE_M05","COMPOUND"),(IMPROVED,"C_BASE_1PCT","BACKGROUND")]
    prior={}
    for _,route,risk in combinations[1:]:
        for case in (NH, "nonhousing_2020_2024_envelope100") if (route,risk)==("C_NEGATIVE_M05","BACKGROUND") else (NH,):
            tag=f"{case}__{route}__{risk}.csv"
            for group in ("Annual","Fiscal","Investment"):
                for row in read(basis(cache,group+"/"+tag)):
                    k=key(row)
                    if group=="Fiscal":
                        k=(*k,row["scope"])
                    prior[case,group,k]=row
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
        annual,invest,recovery,fisc,allocation=[],[],[],[],[]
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
            transfer=a("allocation_transfer")
            y={**ordered,**cast,"native_consumption_proxy_before_allocation":g("consumption_real_trn"),
               "native_investment_proxy_before_allocation":g("investment_real_trn"),
               "consumption_real_trn":g("consumption_real_trn")-transfer,
               "investment_real_trn":g("investment_real_trn")+transfer,
               "allocation_transfer":transfer,"binding":bind,"converged":conv,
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
            b112=prior[NH,"Annual",k]
            b112_inv=prior[NH,"Investment",k]
            for n in (GDP,"nominal_gdp_trn","gg_pb","central_uncovered_need","central_debt",
                      "tax_revenue_trn","central_interest_paid","household_real_resources",
                      "consumption_real_trn","investment_real_trn","capital_close","formation",
                      "depreciation","desired_real_trn","supply_potential_real_trn","backlog_real_trn"):
                y["delta_b112_"+n]=y[n]-val(b112,n)
            other=prior.get(("nonhousing_2020_2024_envelope100","Annual",k))
            for n in (GDP,"nominal_gdp_trn","formation","depreciation","capital_close","formation_cfc",
                      "gg_pb","household_real_resources","central_uncovered_need"):
                y["case8_fixed_"+n]=num(other,n) if other else None
                y["case7_fixed_"+n]=num(b112,n)
            y["k_open_gdp"]=a("capital_open")/g(GDP)
            y["delta"]=q["delta"]
            s_cfc=.22114689402942458
            nominal=g("nominal_gdp_trn")
            y["depr_gdp_difference_sna"]=None if initial else a("depreciation")/g(GDP)-s_cfc
            y["depr_gdp_scale_stock_component"]=None if initial else q["delta"]*(a("capital_open")/580-q["k"])
            y["depr_gdp_current_denominator_component"]=None if initial else q["delta"]*a("capital_open")*(1/g(GDP)-1/580.)
            y["depr_gdp_k_delta_like_b112_reference"]=None if initial else q["delta"]*q["k"]
            y["initial_scope_ratio_component_vs_b10"]=.05*(q["k"]-3.)
            y["initial_delta_component_vs_b10"]=(q["delta"]-.05)*q["k"]
            y["depr_same_deflator_nominal_gdp"]=None if initial else a("depreciation")*g(PRICE)/nominal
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
            check("delivery",a("formation"),a("available_orders")*a("delivery_ratio")+transfer)
            if case==IMPROVED:
                deduct=a("allocation_consumption_debit")
                check("equal_donor_debit",deduct,transfer)
                check("allocation_rule",transfer,allocate(g(GDP),a("delivery_ratio"),a("available_orders"),
                     max(0.,a("ordinary_authorized")-a("displaced")) if not initial else 0.,
                     a("depreciation"),a("consumption_increment"),a("allocation_protected_work"))[0])
                bound("nonnegative_donor",0.,y["consumption_real_trn"])
                bound("nonnegative_allocation",0.,transfer)
                bound("ordered_formation_ceiling",a("formation"),a("available_orders"))
                bound("replacement_transfer_ceiling",transfer,max(0.,a("depreciation")-a("uniform_formation")))
                bound("resource_ceiling",a("formation")+a("allocation_donor")-transfer+
                      a("allocation_protected_work"),g(GDP))
                gross_recovery=g("private_reconstruction_real_trn")+g("public_reconstruction_real_trn")
                modeled_bundle=a("formation")+a("allocation_donor")-transfer+gross_recovery
                bound("gross_recovery_protected_resource_budget",modeled_bundle,g(GDP))
                ordinary_after=a("ordinary_preallocation_delivered")+transfer
                policy_after=a("uniform_formation")-a("ordinary_preallocation_delivered")
                check("ordinary_policy_formation_parts",ordinary_after+policy_after,a("formation"))
                bound("ordinary_delivered_nonnegative",0.,ordinary_after)
                bound("other_delivered_nonnegative",0.,policy_after)
                bound("ordinary_delivered_order_ceiling",ordinary_after,a("ordinary_identifiable_orders"))
                bound("other_delivered_order_ceiling",policy_after,a("available_orders")-a("ordinary_identifiable_orders"))
                bound("consumption_debit_donor_ceiling",transfer,a("allocation_donor"))
                allocation.append(dict(**ordered,resource_gdp=g(GDP),
                    mobilizable_consumption_before=a("allocation_donor"),
                    mobilizable_consumption_after=a("allocation_donor")-transfer,
                    ordinary_orders=a("ordinary_identifiable_orders"),ordinary_delivered=ordinary_after,
                    policy_and_other_orders=a("available_orders")-a("ordinary_identifiable_orders"),
                    policy_and_other_delivered=policy_after,
                    replacement_delivered=min(a("formation"),a("depreciation")),
                    expansion_delivered=max(0.,a("formation")-a("depreciation")),
                    unmet_ordinary=a("ordinary_identifiable_orders")-ordinary_after,
                    unmet_other=a("available_orders")-a("ordinary_identifiable_orders")-policy_after,
                    consumption_debit=transfer,protected_gross_recovery=gross_recovery,
                    remaining_unclassified_resources=g(GDP)-modeled_bundle))
                check("paired_resources",y["consumption_real_trn"]+y["investment_real_trn"],
                      g("consumption_real_trn")+g("investment_real_trn"))
            if not initial:
                check("depreciation_denominator_bridge",y["depr_gdp_difference_sna"],
                      (y["depr_gdp_k_delta_like_b112_reference"]-.22114689402942458)+
                      y["depr_gdp_scale_stock_component"]+y["depr_gdp_current_denominator_component"])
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
                if case==OFF:
                    for n in FISCAL:
                        if num(f,n) is not None and num(prior[NH,"Fiscal",(*k,scope)],n) is not None:
                            check("fixed_fiscal_control",v(n),val(prior[NH,"Fiscal",(*k,scope)],n))
            for n in ("balance","debt_close","net_issuance","interest_paid"):
                check("GG_sum",val(fiscal[(*k,SCOPES[-1])],n),sum(val(fiscal[(*k,s)],n) for s in SCOPES[:3]))
            if case==OFF:
                for n in (*MACRO,"household_real_resources","central_debt_gdp_pct"):
                    check("fixed_macro_control",y[n],val(b112,n))
                for n in CAPITAL:
                    check("fixed_capital_control",a(n),val(b112_inv,n))
                for n in INVEST:
                    if num(b112_inv,n) is not None:
                        check("fixed_investment_control",a(n),val(b112_inv,n))
                for n in RECOVERY:
                    if num(r,n) is not None and num(b112,n) is not None:
                        check("fixed_recovery_control",g(n),val(b112,n))
            invest.append({**ordered,**{n:opt(n) for n in (*CAPITAL,*INVEST,"uniform_formation","allocation_transfer","allocation_donor","ordinary_identifiable_orders","ordinary_preallocation_delivered","allocation_protected_work","allocation_consumption_debit","consumption_increment")},
                           "capacity_capital_factor":y["capacity_capital_factor"],
                           "capacity_labor_factor":y["capacity_labor_factor"],
                           "net_formation":y["net_formation"],"formation_cfc":y["formation_cfc"],
                           "formation_gdp":y["formation_gdp"],"formation_lag_gdp":y["formation_lag_gdp"],
                           "ordinary_envelope_minus_formation":y["funding_to_formation_gap"],
                           "nominal_contract_commitment":opt("nominal_investment_commitment"),
                           "funding_price_effect":opt("funding_price_effect"),
                           "nominal_realized_formation_at_output_price":a("formation")*g(PRICE),
                           "source_unidentified_real":a("formation"),
                           "source_unidentified_nominal_at_output_price":a("formation")*g(PRICE)})
            recovery.append({**ordered,**{n:num(r,n) for n in RECOVERY},
                "legacy_exposure_open":num(r,"capital_open_real_trn"),
                "legacy_exposure_depreciation":num(r,"depreciation_real_trn"),
                "b10_absolute_damage_na":val(fixed["recovery",k],"damage_na_real_trn"),
                "realized_damage_na_delta":g("damage_na_real_trn")-val(fixed["recovery",k],"damage_na_real_trn")})
        write(out/"Allocation"/f"{tag}.csv",allocation)
        write(out/"Annual"/f"{tag}.csv",annual)
        write(out/"Investment"/f"{tag}.csv",invest)
        write(out/"Fiscal"/f"{tag}.csv",fisc)
        if risk=="COMPOUND":
            write(out/"Recovery"/f"{tag}.csv",recovery)
        status.append(dict(job=tag,rows=len(arr),unconverged=sum(not x["converged"] for x in annual),status="EXECUTED"))
    derive(values,prior,out,checks)
    write(out/"Checks.csv",checks.cases.values())
    failures=out/"Check_Failures.csv"
    if checks.failed:
        write(failures,checks.failed)
    elif failures.exists():
        failures.unlink()
    write(out/"Execution.csv",status)
    print(json.dumps(dict(jobs=len(status),rows=len(values),checks=sum(x["n"] for x in checks.cases.values()),
          failures=len(checks.failed),unconverged=sum(not v["converged"] for v in values.values()))))


def derive(values,prior,out,checks):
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
            cumulative_delta_central_interest=sum(r["delta_b10_central_interest_paid"] for r in seq),
            cumulative_transfer=sum(r["allocation_transfer"] for r in seq),
            years_transfer_active=sum(r["allocation_transfer"]>1e-9 for r in seq),
            cumulative_delta_b112_gdp=sum(r["delta_b112_"+GDP] for r in seq))
        aggregate.update({"cum_delta_b10_"+n:sum(r["delta_b10_"+n] for r in seq) for n in (
            "nominal_gdp_trn","tax_revenue_trn","gg_pb","central_uncovered_need","household_real_resources",
            "supply_potential_real_trn","desired_real_trn")})
        aggregate.update({"cum_"+n:sum(r[n] for r in seq) for n in ("demand_shift",
            "desired_real_trn","ordinary_authorized","funding_to_formation_gap","supply_potential_real_trn")})
        aggregate.update({n+"_2055":v for n,v in tail.items() if n not in (*KEY,"case")})
        series.append(aggregate)
    write(out/"Series_Comparison.csv",series)
    crisis=[]
    decomposition=[]
    for (c,f,p,risk,policy,t),r in sorted(values.items()):
        k=(f,p,risk,policy,t)
        b=prior[NH,"Annual",k]
        d0,s0=val(b,"desired_real_trn"),val(b,"supply_potential_real_trn")
        d1,s1=r["desired_real_trn"],r["supply_potential_real_trn"]
        demand=.5*(min(d1,s0)-min(d0,s0)+min(d1,s1)-min(d0,s1))
        supply=.5*(min(d0,s1)-min(d0,s0)+min(d1,s1)-min(d1,s0))
        checks.add("GDP_min_decomposition",r[GDP]-val(b,GDP),demand+supply,(c,*k))
        decomposition.append(dict(case=c,**dict(zip(KEY,k,strict=True)),demand=demand,supply=supply,
            gdp_delta=r[GDP]-val(b,GDP),k_open_gdp=r["k_open_gdp"],delta=r["delta"],
            cfc_gdp_gap=r["depr_gdp_difference_sna"],stock_scale=r["depr_gdp_scale_stock_component"],
            growth_denominator=r["depr_gdp_current_denominator_component"],
            initial_scope_and_rate_level=r["depr_gdp_k_delta_like_b112_reference"],
            initial_scope_ratio_component_vs_b10=r["initial_scope_ratio_component_vs_b10"],
            initial_delta_component_vs_b10=r["initial_delta_component_vs_b10"],
            price_bridge_at_shared_deflator=r["depr_same_deflator_nominal_gdp"],
            allocation_transfer=r["allocation_transfer"]))
        if risk=="COMPOUND":
            own=values.get((c,f,p,"BACKGROUND",policy,t))
            sq=values.get((c,f,p,"BACKGROUND","SQ",t))
            if own and sq:
                old_bg=prior[NH,"Annual",(f,p,"BACKGROUND",policy,t)]
                gap=r[GDP]-own[GDP]
                g0=val(b,GDP)-val(old_bg,GDP)
                background_delta=own[GDP]-val(old_bg,GDP)
                abs_delta=r[GDP]-val(b,GDP)
                checks.add("crisis_absolute_split",abs_delta,background_delta+gap-g0,(c,*k))
                crisis.append(dict(case=c,policy=policy,year=t,own_gap=gap,common_sq_gap=r[GDP]-sq[GDP],
                    fixed_b112_own_gap=g0,fixed_b112_absolute_gdp=val(b,GDP),
                    delta_b112_absolute=abs_delta,delta_b10_absolute=r["delta_b10_"+GDP],
                    peacetime_level_delta=background_delta,crisis_gap_change=gap-g0,
                    apparent_improvement=background_delta < -1e-7 and gap>g0+1e-7 and abs_delta<=1e-7,
                    crisis_above_own=gap>1e-7,fixed_b112_above_own=g0>1e-7,
                    backlog=r["backlog_real_trn"]))
    write(out/"Decomposition.csv",decomposition)
    write(out/"Crisis_Comparison.csv",crisis)
    write(out/"Crisis_Summary.csv",[
        dict(policy=p,above_own=sum(r["crisis_above_own"] for r in a),
             fixed_b112_above_own=sum(r["fixed_b112_above_own"] for r in a),
             apparent_years=sum(r["apparent_improvement"] for r in a),
             cumulative_own_gap=sum(r["own_gap"] for r in a),
             cumulative_sq_gap=sum(r["common_sq_gap"] for r in a),
             cumulative_b112_absolute_delta=sum(r["delta_b112_absolute"] for r in a),
             **{k+"_2055":v for k,v in a[-1].items() if k not in ("year","case","policy")})
        for p in POLICIES if (a:=[r for r in crisis if r["policy"]==p])])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("work","cache","out"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.cache,a.out)
