"""Reconcile native recovery, four fiscal scopes and six fixed model layers."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

from Run import blob

B7="e8ed0305d93bd15107751a75e82eedd354930a4c"
B7_DIR="handoff/rp024-b7-price-nominal-real-gdp-20261215"
REQUEST="25a6ccbbd0a52e64084548b2d60087227f1fa33c"
KEY=("condition","path","risk_case","policy","year")
GDP="real_gdp_trn"
D="implicit_gdp_deflator"
METRICS=(GDP,"nominal_gdp_trn",D,"consumption_real_trn","investment_real_trn",
    "household_resource_nominal_trn","nominal_wage_proxy_man","real_wage_proxy_man","desired_real_trn",
    "supply_potential_real_trn","unmet_demand_real_trn","tax_revenue_trn","social_contributions","gg_pb",
    "central_debt","central_uncovered_need","backlog_real_trn","public_reconstruction_nominal_trn",
    "reconstruction_net_demand_real_trn")
POLICIES=("SQ","F","N3")
ROUTES=(("NEGATIVE_M05","BACKGROUND"),("NEGATIVE_M05","COMPOUND"),("BASE_1PCT","BACKGROUND"))
YEARS=tuple(map(str,range(2026,2056)))
MODELS=("b3","b4","b5","b6","b7","b8")
RECOVERY_FIELDS=("work_units","need_work","physical_limit","funding_limit_work","workforce_limit_b8",
    "materials_limit_b8","material_access","prior_supply_headroom_proxy","mobilization_pending_real_trn",
    "direct_core_multiplier","direct_price_shock_pp","damage_tw_real_trn","damage_na_real_trn",
    "backlog_open_real_trn","backlog_real_trn","repairs_real_trn","repairs_tw_real_trn","repairs_na_real_trn",
    "capital_open_real_trn","capital_close_real_trn","capital_service_real_trn","depreciation_real_trn",
    "normal_capital_formation","private_reconstruction_real_trn","public_reconstruction_real_trn",
    "public_reconstruction_nominal_trn","imported_real_trn","displaced_real_trn",
    "reconstruction_net_demand_real_trn","regime_prior_backlog","fixed_prior_backlog",
    "resource_room_nominal_trn","funding_over_nominal_trn")


def key(row):
    return tuple(row[k] for k in KEY)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path,data):
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def num(row,field):
    v=row.get(field)
    return None if v in ("",None,"N/A") else float(v)


def near(a,b,label,tol=1e-7):
    if not math.isclose(a,b,rel_tol=0.,abs_tol=tol):
        raise ValueError((label,a,b))


def native(directory,routes=ROUTES):
    data=read(directory/"Annual_BASE.csv")
    expected={("C",p,r,m,y) for p,r in routes for m in POLICIES for y in YEARS}
    if len(data)!=len(expected) or {key(r) for r in data}!=expected:
        raise ValueError(("native coverage",directory))
    return {key(r):r for r in data}


def fiscal(directory):
    data=read(directory/"Fiscal_BASE.csv")
    by_scope={(key(r),r["scope"]):r for r in data}
    assert len(data)==len(by_scope)==1080
    for r in data:
        near(float(r["pb"]),float(r["primary_revenue"])-float(r["primary_expenditure"]),("PB",key(r)))
        near(float(r["debt_close"]),float(r["debt_open"])+float(r["net_financing"]),("debt",key(r)))
    return data,by_scope


def headroom(row):
    return max(0.,float(row["supply_potential_real_trn"])-float(row["desired_real_trn"]))/float(row["supply_potential_real_trn"])


def recovery(row,prior,k,stock_based,share):
    state={f:num(row,f) for f in RECOVERY_FIELDS}
    if k[2]!="COMPOUND":
        state.update(physical_only_work=None,fiscal_only_work=None,binding_with_work=None,regime_switch_changed=None)
        return state
    work,eligible,material,labor,fund=(state[f] for f in ("work_units","need_work","materials_limit_b8",
                                                          "workforce_limit_b8","funding_limit_work"))
    assert work>=0 and min(eligible,material,labor,fund)>=0
    near(work,min(eligible,material,labor,fund),("work minimum",k))
    near(state["repairs_real_trn"],.85*work,("repair efficiency",k))
    near(state["repairs_real_trn"],state["repairs_tw_real_trn"]+state["repairs_na_real_trn"],("cohort allocation",k))
    damage=state["damage_tw_real_trn"]+state["damage_na_real_trn"]
    near(state["backlog_real_trn"],state["backlog_open_real_trn"]+damage-state["repairs_real_trn"],("backlog",k))
    near(state["capital_close_real_trn"],
         state["capital_open_real_trn"]-state["depreciation_real_trn"]+state["normal_capital_formation"]+
         state["repairs_real_trn"]-damage,("physical capital",k))
    near(state["backlog_open_real_trn"],float(prior["backlog_real_trn"]) if prior else 0.,("backlog lag",k))
    spend=state["public_reconstruction_real_trn"]+state["private_reconstruction_real_trn"]
    near(spend,1.2*work,("work cost",k))
    near(spend,state["reconstruction_net_demand_real_trn"]+state["displaced_real_trn"]+
         state["imported_real_trn"],("demand bridge",k))
    near(state["imported_real_trn"],.2*spend,("fixed imports",k))
    near(state["public_reconstruction_real_trn"],.5*spend,("public share",k))
    near(state["public_reconstruction_nominal_trn"],state["public_reconstruction_real_trn"]*float(row[D]),
         ("nominal public purchase",k))
    near(state["materials_limit_b8"],7.*state["material_access"],("materials capacity",k))
    near(state["workforce_limit_b8"],10.,("labor capacity",k))
    if row["resolution_converged"]=="True":
        assert state["public_reconstruction_nominal_trn"]<=state["resource_room_nominal_trn"]+1e-8,k
    if stock_based:
        near(state["regime_prior_backlog"],float(prior["backlog_real_trn"]) if prior else 0.,("actual regime",k))
        lag=headroom(prior or row)
        near(state["prior_supply_headroom_proxy"],lag,("lagged capacity",k),2e-7)
        # When no orders are left, convergence only requires stable realized work.
        if work>1e-9 and abs(work-material)<1e-8:
            near(state["material_access"],1.-share*(1.-min(1.,lag/.05)),("materials access",k),2e-7)
    else:
        near(state["regime_prior_backlog"],state["fixed_prior_backlog"],("fixed regime",k))
    limits=dict(eligible=eligible,materials=material,labor=labor,funding=fund)
    state.update(physical_only_work=min(eligible,labor,material),fiscal_only_work=min(eligible,fund),
                 binding_with_work="|".join(n for n,v in limits.items() if abs(v-work)<1e-8) if work>1e-9 else "",
                 regime_switch_changed=(state["regime_prior_backlog"]>1e-9)!=(state["fixed_prior_backlog"]>1e-9))
    return state


def persistent(seq,predicate,n=3):
    for i in range(len(seq)-n+1):
        if all(predicate(x) for x in seq[i:i+n]):
            return seq[i]["year"]
    return None


def recovery_summary(annual,ledgers):
    result=[]
    for policy in POLICIES:
        records=[r for r in annual if r["policy"]==policy and r["risk_case"]=="COMPOUND"]
        after=[r for r in records if int(r["year"])>=2032]
        ledger=[r for r in ledgers if r["policy"]==policy and r["risk_case"]=="COMPOUND"]
        for m in ("b7","b8"):
            physical=next((r["year"] for r in after if r[m+"_backlog_real_trn"]<1e-9),None)
            last=max((int(r["year"]) for r in ledger if abs(r[m+"_direct_core_multiplier"]-1.)>1e-10), default=0)
            flags=[r[m+"_binding_with_work"].split("|") for r in ledger if r[m+"_work_units"]>0]
            result.append(dict(policy=policy,model=m,physical_clear_year=physical,last_direct_loss_year=last,
                direct_loss_first_zero_year=last+1 if last and last<2055 else None,
                real_gdp_recovery_year=persistent(after,lambda r:r[m+"_real_gdp_ratio"]>=.99),
                household_recovery_year=persistent(after,lambda r:r[m+"_household_ratio"]>=.99),
                fiscal_flow_recovery_year=persistent(after,lambda r:r[m+"_uncovered_delta"]<=.01
                     and r[m+"_pb_gap_ratio"]>=-.01),
                cumulative_signed_gdp_gap=sum(r[m+"_crisis_delta"] for r in records),
                cumulative_gdp_losses_only=sum(max(0.,-r[m+"_crisis_delta"]) for r in records),
                cumulative_uncovered_nominal_difference=sum(r[m+"_uncovered_delta"] for r in records),
                central_debt_difference_2055=records[-1][m+"_debt_delta"],
                materials_binding_work_years=sum("materials" in x for x in flags),
                workforce_binding_work_years=sum("labor" in x for x in flags),
                funding_binding_work_years=sum("funding" in x for x in flags),
                remaining_eligible_only_work_years=sum(x==["eligible"] for x in flags),
                regime_switch_differences=sum(bool(r[m+"_regime_switch_changed"]) for r in ledger)))
    return result


def assemble(args):
    off,on=native(args.off),native(args.on)
    econ,half=(native(p,ROUTES[:2]) for p in (args.econ,args.half))
    fiscal_on,fc=fiscal(args.on)
    _,fc_off=fiscal(args.off)
    fixed={key(r):r for r in csv.DictReader(io.StringIO(blob(args.repo,B7,f"{B7_DIR}/Annual_Comparison.csv").decode()))}
    prior=json.loads(blob(args.repo,B7,f"{B7_DIR}/Validation.json"))
    assert fixed.keys()==on.keys()
    annual,ledgers,nonconverged,sensitivity=[],[],[],[]
    max_off={}
    for k,row in sorted(on.items()):
        ref,control=fixed[k],off[k]
        year=int(k[-1])
        previous=(*k[:-1],str(year-1))
        bg=(*k[:2],"BACKGROUND",*k[3:])
        assert (control["resolution_converged"]=="True")== (ref["b7_converged"]=="True")
        conv=row["resolution_converged"]=="True"
        if not conv:
            nonconverged.append(dict(zip(KEY,k),iterations=row["resolution_iterations"],
                                     funding_over=num(row,"funding_over_nominal_trn")))
        result=dict(zip(KEY,k),b8_converged=conv,b8_iterations=row["resolution_iterations"])
        for m in MODELS[:-1]:
            result[m+"_converged"]=ref[m+"_converged"]=="True"
        for f in METRICS:
            name="b5_"+f if f in ("nominal_wage_proxy_man","real_wage_proxy_man") else f
            a,b,c=num(ref,"b7_"+f),num(control,name),num(row,name)
            if a is not None:
                near(a,b,("B7 OFF",k,f))
                max_off[f]=max(max_off.get(f,0.),abs(a-b))
            if year==2026 and b is not None:
                near(b,c,("2026",k,f))
            result.update({m+"_"+f:num(ref,m+"_"+f) for m in MODELS[:-1]})
            result.update({"b8_"+f:c,"b8_minus_b7_"+f:c-b if b is not None else None})
        d=float(row[D])
        near(float(row["nominal_gdp_trn"]),float(row[GDP])*d,("nominal GDP",k))
        near(float(row[GDP]),min(float(row["desired_real_trn"]),float(row["supply_potential_real_trn"])),("GDP cap",k))
        near(float(row["b5_wage_bill"])*float(row["b5_contribution_rate"]),
             float(row["b5_book_common_contribution"]),("payroll contribution rate",k))
        if k[3]=="SQ":
            near(float(row["b5_book_common_contribution"]),float(row["social_contributions"]),("social account",k))
        for f in (GDP,"nominal_gdp_trn","consumption_real_trn","investment_real_trn","tax_revenue_trn",
                  "central_uncovered_need","backlog_real_trn"):
            assert float(row[f])>=-1e-8,(k,f)
        compare=dict(zip(KEY,k),household_liquid_assets=None,firm_liquid_assets=None,sector_construction_capacity=None,
                     independent_import_quota=None,household_discretionary_saving=None)
        for m,table,accounts,lag_flag in (("b7",off,fc_off,False),("b8",on,fc,True)):
            native_row=table[k]
            bg_row=table[bg]
            state=recovery(native_row,table.get(previous),k,lag_flag,.20 if lag_flag else 0.)
            d0=float(native_row[D])
            household=float(native_row["household_resource_nominal_trn"])/d0
            bg_household=float(bg_row["household_resource_nominal_trn"])/float(bg_row[D])
            state.update(household_real_resources=household,household_real_resources_bg=bg_household,
                consumption_real=num(native_row,"consumption_real_trn"),
                household_contribution=num(native_row,"b5_household_contribution"),
                employer_contribution=num(native_row,"b5_employer_contribution"),
                pension_real_delta=num(native_row,"b5_pension_real_delta"),care_real_delta=num(native_row,"b5_care_real_delta"),
                firm_policy_realized_investment=num(native_row,"b5_b6_policy_net_realized"),
                firm_policy_adjusted_capital=num(native_row,"b5_b6_policy_adjusted_stock"),
                firm_real_unit_labor_cost=num(native_row,"b5_b7_real_unit_labor_cost"),
                effective_labor=num(native_row,"b5_effective_labor"),economic_headroom=headroom(native_row))
            ca,ba=accounts[k,"CENTRAL"],accounts[bg,"CENTRAL"]
            state.update(central_frame_nominal=num(ca,"frame_cap_nominal"),central_need_background=num(ba,"need"),
                central_need_including_public_reconstruction=num(ca,"need"),
                central_nonrecovery_need=max(0.,num(ca,"need")-float(native_row["public_reconstruction_nominal_trn"])),
                central_primary_expenditure=num(ca,"primary_expenditure"),central_primary_revenue=num(ca,"primary_revenue"),
                central_interest_paid=num(ca,"interest_paid"),central_tax=num(ca,"tax"),
                central_net_issuance=num(ca,"net_issuance"),central_uncovered=num(ca,"uncovered_need"))
            compare.update({m+"_"+f:v for f,v in state.items()})
            result.update({m+"_real_gdp_ratio":float(native_row[GDP])/float(bg_row[GDP]),
                           m+"_household_ratio":household/bg_household,
                           m+"_household_real_resources":household,
                           m+"_uncovered_delta":float(native_row["central_uncovered_need"])-float(bg_row["central_uncovered_need"]),
                           m+"_debt_delta":float(native_row["central_debt"])-float(bg_row["central_debt"]),
                           m+"_pb_gap_ratio":(float(native_row["gg_pb"])-float(bg_row["gg_pb"]))/float(bg_row["nominal_gdp_trn"]),
                           m+"_resource_room":state["resource_room_nominal_trn"],
                           m+"_physical_only_work":state["physical_only_work"],m+"_fiscal_only_work":state["fiscal_only_work"]})
        for m in MODELS[:-1]:
            result[m+"_price_index"]=num(ref,m+"_price_index")
            result[m+"_inflation_pct"]=num(ref,m+"_inflation_pct")
            result[m+"_crisis_delta"]=num(ref,m+"_crisis_delta")
        for m in MODELS:
            result[m+"_headroom"]=result[m+"_supply_potential_real_trn"]-result[m+"_desired_real_trn"]
            if m not in ("b7","b8"):
                result[m+"_household_real_resources"]=result[m+"_household_resource_nominal_trn"]/result[m+"_"+D]
        result.update(b8_price_index=d/(600/580)*100.,
                      b8_inflation_pct=(d/float(on[previous][D])-1.)*100. if previous in on else None,
                      b8_crisis_delta=float(row[GDP])-float(on[bg][GDP]),
                      b8_crisis_gap_minus_b7=(float(row[GDP])-float(control[GDP]))-
                         (float(on[bg][GDP])-float(off[bg][GDP])),
                      background_gdp_change=float(on[bg][GDP])-float(off[bg][GDP]),
                      crisis_absolute_gdp_change=float(row[GDP])-float(control[GDP]))
        near(compare["b8_direct_core_multiplier"],compare["b7_direct_core_multiplier"],("fixed direct shocks",k))
        near(compare["b8_direct_price_shock_pp"],compare["b7_direct_price_shock_pp"],("fixed price shocks",k))
        ledgers.append(compare)
        annual.append(result)
    for k in sorted(econ):
        a,b,c,d=(float(s[k][GDP]) for s in (off,econ,on,half))
        sensitivity.append(dict(zip(KEY,k),b7=a,economic_only=b,b8=c,half_exposure=d,
             economic_step=b-a,fiscal_regime_step=c-b,half_minus_on=d-c,
             b7_backlog=num(off[k],"backlog_real_trn"),econ_backlog=num(econ[k],"backlog_real_trn"),
             b8_backlog=num(on[k],"backlog_real_trn"),half_backlog=num(half[k],"backlog_real_trn"),
             b7_room=num(off[k],"resource_room_nominal_trn"),econ_room=num(econ[k],"resource_room_nominal_trn"),
             b8_room=num(on[k],"resource_room_nominal_trn"),half_room=num(half[k],"resource_room_nominal_trn"),
             econ_converged=econ[k]["resolution_converged"],half_converged=half[k]["resolution_converged"]))
    summary=recovery_summary(annual,ledgers)
    for n,data in (("Annual_Comparison",annual),("Recovery_Ledger",ledgers),("Recovery_Summary",summary),
                   ("Sensitivity",sensitivity),("Fiscal_B8",fiscal_on)):
        write(args.out/(n+".csv"),data)
    validation=dict(b8_rows=len(on),b7_off_rows=len(off),fiscal_rows=len(fiscal_on),economic_stage_rows=len(econ),
         half_exposure_rows=len(half),b7_off_max_abs=max_off,nonconvergence=nonconverged,
         inherited_nonconvergence=prior["b3_preserved_nonconvergence"],
         native_checks=json.loads((args.on/"Validation.json").read_text()))
    (args.out/"Validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    return annual


def ui(repo,out,records):
    html=blob(repo,B7,f"{B7_DIR}/Comparison.html").decode()
    metrics={GDP:["実質GDP","実質兆円"],"nominal_gdp_trn":["名目GDP","兆円"],
             "price_index":["GDPデフレーター","2026年＝100"],"inflation_pct":["デフレーター前年比","%"],
             "backlog_real_trn":["復旧残高","実質兆円"],"crisis_delta":["実質GDPの平時差","実質兆円"],
             "headroom":["生産の需給差","実質兆円"],"household_real_resources":["家計の実質資源","実質兆円相当"],
             "resource_room":["名目復旧資金室","兆円"],"central_uncovered_need":["中央財政未充当","兆円"]}
    data={m:[[ *key(r)[:4],int(r["year"]),r[m+"_converged"],*[r.get(m+"_"+f) for f in metrics]]
                for r in records] for m in MODELS}
    html=re.sub(r'^<script>const SPE_ROWS=.*?</script>$',
                lambda _:f'<script>const SPE_ROWS={json.dumps(data,allow_nan=False,separators=(",",":"))};</script>',
                html,flags=re.M)
    metadata=dict(metrics=metrics,version=REQUEST,policy_source="ed36668086af97f1b7cb43f86f694adab86c3b32",model_source=B7)
    html=re.sub(r"^const data=.*?;$",lambda _:f"const data={json.dumps(metadata,ensure_ascii=False)};",html,flags=re.M)
    html=html.replace("B3〜B7 物価・実質GDP・名目GDPの試験比較","B3〜B8 経済・財政余力と危機回復の試験比較")
    html=html.replace("B3〜B7を重ねる","B3〜B8を重ねる").replace(
        '<option value="b7">B7 ON</option>','<option value="b7">B7 ON</option><option value="b8">B8 ON</option>')
    html=html.replace('["b3","b4","b5","b6","b7"]','["b3","b4","b5","b6","b7","b8"]')
    html=html.replace("B3〜B6は異なる破線、B7は実線。","B3〜B7は異なる破線、B8は実線。")
    html=html.replace("b7:[]","b7:[9,2,1,2],b8:[]")
    html=html.replace("B7は前年の需給と実質単位労働費用をGDPデフレーターにつなぐ未較正試験です。CPIの推計は対象外です。",
        "B8は前年の供給余力による資材アクセスと、復旧残高による資金室の切替を試験します。")
    (out/"Comparison.html").write_text(html)


def manifest(out):
    data=[]
    for path in sorted(out.iterdir()):
        if path.is_file() and path.name!="Manifest.csv":
            b=path.read_bytes()
            data.append(dict(path=path.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    write(out/"Manifest.csv",data)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","out","off","on","econ","half"):
        parser.add_argument("--"+name,required=True,type=Path)
    args=parser.parse_args()
    ui(args.repo,args.out,assemble(args))
    manifest(args.out)
