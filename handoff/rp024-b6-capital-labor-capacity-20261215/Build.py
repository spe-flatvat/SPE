"""Build and validate the native B6 capital, labor, fiscal and GDP comparisons."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

from Run import blob

B5 = "3882c496f26dd960acae2efb4d21e9fa03bc1b68"
B5_DIR = "handoff/rp024-b5-income-wage-contribution-20261215"
REQUEST = "d942cc41d71bda3a1d236b1822c9994c7026bd1f"
KEY = ("condition","path","risk_case","policy","year")
GDP = "real_gdp_trn"
METRICS = (GDP,"nominal_gdp_trn","implicit_gdp_deflator","consumption_real_trn","investment_real_trn",
    "household_resource_nominal_trn","nominal_wage_proxy_man","real_wage_proxy_man","desired_real_trn",
    "supply_potential_real_trn","unmet_demand_real_trn","tax_revenue_trn","social_contributions","gg_pb",
    "central_debt","central_uncovered_need","backlog_real_trn","public_reconstruction_nominal_trn",
    "reconstruction_net_demand_real_trn")
POLICIES=("SQ","F","N3")
ROUTES=(("NEGATIVE_M05","BACKGROUND"),("NEGATIVE_M05","COMPOUND"),("BASE_1PCT","BACKGROUND"))
YEARS=tuple(map(str,range(2026,2056)))


def key(row):
    return tuple(row[k] for k in KEY)


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(path,data):
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,list(data[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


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


def capital(row,previous,k):
    state={f.removeprefix("b5_b6_"):num(row,f) for f in row if f.startswith("b5_b6_")}
    req=lambda a,b,name:near(a,b,(k,name))
    for name,debit in (("renewal","renewal_deferred"),("policy","policy_unfilled")):
        opening=state[name+"_open"]
        req(state[name+"_close"],opening*(1.-state["depreciation"])-state[debit],name+" stock")
        req(opening,previous[name+"_close"] if previous else 0.,name+" lag")
        req(state[name+"_depreciation"],-opening*state["depreciation"],name+" depreciation")
        assert state[name+"_close"]<=1e-10,(k,name)
    req(state["policy_adjusted_stock"],state["policy_native_stock"]+state["policy_close"],"policy stock after rationing")
    req(state["policy_gross_delivered"]+state["policy_unfilled"],state["policy_orders_eligible"],"policy delivery")
    req(state["policy_net_realized"]+state["policy_unfilled"],state["policy_net_orders"],"policy net delivery")
    req(state["renewal_realized"]+state["renewal_deferred"],state["renewal_benchmark"],"renewal")
    req(state["renewal_unspent"],state["renewal_deferred"],"renewal funds")
    req(state["policy_unspent"],state["policy_unfilled"],"policy funds")
    req(state["lagged_shortfall_rate"],previous["current_shortfall_rate"] if previous else 0.,"labor lag")
    req(state["effective_labor_used"],state["effective_labor_native"]*state["labor_factor"],"effective labor")
    req(state["effective_labor_used"],float(row["b5_effective_labor"]),"B5 wage base labor")
    req(state["core_real"],state["unadjusted_core"]*state["labor_factor"]**.65,"labor to core")
    req(state["supply_correction"],state["yield_rate"]*(1.-state["depreciation"])*
        (state["renewal_open"]+state["policy_open"]),"capital service lag")
    req(state["output"],min(state["desired"],state["capacity"]),"capacity")
    req(state["output"],float(row[GDP]),"native GDP")
    assert .99-1e-10<=state["labor_factor"]<=1. and state["effective_labor_used"]>0.,k
    assert state["policy_gross_delivered"]>=-1e-9 and state["renewal_realized"]>=.99*state["renewal_benchmark"]-1e-9,k
    assert state["policy_unfilled"]<=float(row["unmet_demand_real_trn"])+1e-8,k
    req(float(row["b5_wage_bill"])*float(row["b5_contribution_rate"]),float(row["b5_book_common_contribution"]),"contribution rate")
    if k[3]=="SQ":
        req(float(row["b5_book_common_contribution"]),float(row["social_contributions"]),"SQ GFS")
    state.update({f:num(row,f) for f in ("capital_open_real_trn","capital_close_real_trn","capital_service_real_trn",
        "depreciation_real_trn","damage_na_real_trn","damage_tw_real_trn","repairs_real_trn",
        "private_reconstruction_real_trn","public_reconstruction_real_trn","public_reconstruction_nominal_trn",
        "imported_real_trn","displaced_real_trn","reconstruction_net_demand_real_trn","backlog_real_trn",
        "resource_room_nominal_trn","funding_over_nominal_trn")})
    req(state["private_reconstruction_real_trn"]+state["public_reconstruction_real_trn"],
        state["imported_real_trn"]+state["displaced_real_trn"]+state["reconstruction_net_demand_real_trn"],
        "recovery spending")
    state.update({field:num(row,"b6_f_"+field) for field in
                  ("education_effective_labor_added","skill_stock_worker_equivalents",
                   "matured_skill_worker_equivalents","education_facility_domestic_nominal_trn")})
    state.update(employment_persons=None,hours=None,participation_rate=None,ordinary_domestic_share=None,
                 policy_import_share=None,renewal_actual_financing_source=None,policy_actual_financing_source=None,
                 independent_total_capital_stock=None)
    return state


def assemble(args):
    off,on=native(args.off),native(args.on)
    cap,half=(native(p,ROUTES[:1]) for p in (args.capital,args.half))
    fixed={key(r):r for r in csv.DictReader(io.StringIO(
        blob(args.repo,B5,f"{B5_DIR}/Annual_Comparison.csv").decode()))}
    assert fixed.keys()==on.keys()
    prior= json.loads(blob(args.repo,B5,f"{B5_DIR}/Validation.json"))
    ledger,paired,summary,sensitivity,nonconverged=[],[],[],[],[]
    checks={}
    states={}
    for k,row in sorted(on.items()):
        ref,control=fixed[k],off[k]
        state=capital(row,states.get(k[:-1]),k)
        if k[3]=="F":
            assert state["education_effective_labor_added"] is not None and state["skill_stock_worker_equivalents"]>=0.,k
        states[k[:-1]]=state
        ledger.append(dict(zip(KEY,k))|state)
        conv=row["resolution_converged"]=="True"
        assert (control["resolution_converged"]=="True")== (ref["b5_converged"]=="True")
        if not conv:
            nonconverged.append(dict(zip(KEY,k))|dict(iterations=row["resolution_iterations"],
                                                   funding_over=num(row,"funding_over_nominal_trn")))
        result=dict(zip(KEY,k))
        for m in ("b3","b4","b5"):
            result[m+"_converged"]=ref[m+"_converged"]=="True"
        result.update(b6_converged=conv,b6_iterations=row["resolution_iterations"],
                      b6_funding_over=num(row,"funding_over_nominal_trn"),b6_utilization=state["utilization"])
        for field in METRICS:
            check_field="b5_"+field if field in ("nominal_wage_proxy_man","real_wage_proxy_man") else field
            a,b=num(ref,"b5_"+field),num(control,check_field)
            c=num(row,check_field)
            if a is not None:
                near(a,b,("B5 OFF",k,field))
                checks[field]=max(checks.get(field,0.),abs(a-b))
            if k[-1]=="2026" and b is not None:
                near(b,c,("2026 anchor",k,field))
            result.update({f"b3_{field}":num(ref,"b3_"+field),f"b4_{field}":num(ref,"b4_"+field),
                           f"b5_{field}":a,f"b6_{field}":c,f"b6_minus_b5_{field}":c-b if b is not None else None})
        for f in (GDP,"nominal_gdp_trn","consumption_real_trn","investment_real_trn","central_uncovered_need",
                  "tax_revenue_trn","social_contributions","backlog_real_trn"):
            assert float(row[f])>=-1e-8,(k,f)
        bg=(*k[:2],"BACKGROUND",*k[3:])
        result.update({m+"_crisis_delta":num(ref,m+"_crisis_delta") for m in ("b3","b4","b5")})
        result.update(b6_crisis_delta=float(row[GDP])-float(on[bg][GDP]),
                      b6_effective_labor=state["effective_labor_used"],
                      b6_productivity_index=num(row,"b5_productivity_index"),
                      b6_wage_bill=num(row,"b5_wage_bill"),
                      b6_household_contribution=num(row,"b5_household_contribution"),
                      b6_employer_contribution=num(row,"b5_employer_contribution"))
        paired.append(result)
    for k in sorted(cap):
        a,b,c,d=(float(x[k][GDP]) for x in (off,cap,on,half))
        near(num(cap[k],"b5_b6_labor_factor"),1.,("capital-only switch",k))
        h=half[k]
        expected=min(float(h["unmet_demand_real_trn"]),float(h["b5_b6_policy_orders_eligible"])*min(1.,
                      .5*float(h["unmet_demand_real_trn"])/float(h["desired_real_trn"])))
        near(num(h,"b5_b6_policy_unfilled"),expected,("half rationing switch",k))
        if k[-1]=="2026":
            for value in (b,c,d):
                near(a,value,("stage anchor",k))
        sensitivity.append(dict(zip(KEY,k),b5=a,capital=b,b6=c,half_rationing=d,
            capital_step=b-a,labor_step=c-b,half_minus_on=d-c,
            capital_converged=cap[k]["resolution_converged"],half_converged=half[k]["resolution_converged"]))
    for k in sorted({key(r)[:-1] for r in paired}):
        seq=[r for r in paired if key(r)[:-1]==k];end=seq[-1]
        summary.append(dict(zip(KEY[:-1],k),
            **{m+"_"+v+"_2055":end[m+"_"+v] for m in ("b3","b4","b5","b6") for v in (GDP,"nominal_gdp_trn")},
            **{m+"_crisis_cumulative":sum(r[m+"_crisis_delta"] for r in seq) for m in ("b3","b4","b5","b6")},
            converged=end["b6_converged"],
            recovery_year=next((r["year"] for r in seq if k[2]=="COMPOUND" and r["year"]>="2031"
                                and r["b6_backlog_real_trn"]<1e-9),None)))
    fiscal=read(args.on/"Fiscal_BASE.csv")
    assert len(fiscal)==len({(*key(r),r["scope"]) for r in fiscal})==1080
    for r in fiscal:
        near(float(r["pb"]),float(r["primary_revenue"])-float(r["primary_expenditure"]),("PB",key(r)))
        near(float(r["debt_close"]),float(r["debt_open"])+float(r["net_financing"]),("debt",key(r)))
    for name,d in (("Annual_Comparison",paired),("Capacity_Ledger",ledger),("Summary",summary),
                   ("Sensitivity",sensitivity),("Fiscal_B6",fiscal)):
        write(args.out/(name+".csv"),d)
    validation=dict(b6_rows=len(on),b5_off_rows=len(off),fiscal_rows=len(fiscal),capital_stage_rows=len(cap),
                    half_rationing_rows=len(half),b5_off_max_abs=checks,nonconvergence=nonconverged,
                    b3_preserved_nonconvergence=prior["b3_preserved_nonconvergence"],
                    native_checks=json.loads((args.on/"Validation.json").read_text()))
    (args.out/"Validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    return paired


def ui(repo,out,records):
    html=blob(repo,B5,f"{B5_DIR}/Comparison.html").decode()
    data={m:[[ *key(r)[:4],int(r["year"]),r[m+"_converged"],r[m+"_"+GDP],r[m+"_nominal_gdp_trn"],
               r[m+"_"+GDP]-r["b5_"+GDP],r[m+"_crisis_delta"]] for r in records] for m in ("b3","b4","b5","b6")}
    html=re.sub(r'^<script>const SPE_ROWS=.*?</script>$',
                lambda _:f'<script>const SPE_ROWS={json.dumps(data,allow_nan=False,separators=(",",":"))};</script>',
                html,flags=re.M)
    html=html.replace("B3／B4／B5 家計所得・賃金・社会保障の試験比較","B3／B4／B5／B6 資本形成と有効労働の試験比較")
    html=html.replace("B3・B4・B5を重ねる","B3・B4・B5・B6を重ねる").replace(
        '<option value="b5">B5 ON</option>','<option value="b5">B5 ON</option><option value="b6">B6 ON</option>')
    html=html.replace('["b3","b4","b5"]','["b3","b4","b5","b6"]').replace("B4基準の実質GDP差","B5基準の実質GDP差")
    html=html.replace("B3は短い破線、B4は長い破線、B5は実線。","B3・B4・B5は異なる破線、B6は実線。")
    html=html.replace("b5:[]","b5:[9,3,2,3],b6:[]")
    html=html.replace("B5は賃金総額と拠出を系列別に計算する試験です。2026年有効率を固定し、雇主負担の投資反応は未較正です。",
        "B6は基準更新との差分資本と実現率を接続する試験です。設備配分と有効労働の反応は未較正です。")
    html=html.replace("290d24f31db98d05bc12ff22f4b99a341afd5fdb",REQUEST)
    (out/"Comparison.html").write_text(html)


def manifest(out):
    data=[]
    for path in sorted(out.iterdir()):
        if path.is_file() and path.name!="Manifest.csv":
            b=path.read_bytes();data.append(dict(path=path.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    write(out/"Manifest.csv",data)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","out","off","on","capital","half"):
        parser.add_argument("--"+name,required=True,type=Path)
    args=parser.parse_args()
    ui(args.repo,args.out,assemble(args))
    manifest(args.out)
