"""Verify B7 native transmission and build the five-model comparisons."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

from Run import blob

B6 = "a05a0ef9d95704f1db24a722f8cca7f39eb9fcaf"
B6_DIR = "handoff/rp024-b6-capital-labor-capacity-20261215"
REQUEST = "b21100355035f62cf2e41fea59e7934f2d9bf52a"
KEY = ("condition","path","risk_case","policy","year")
GDP = "real_gdp_trn"
DEFLATOR = "implicit_gdp_deflator"
METRICS = (GDP,"nominal_gdp_trn",DEFLATOR,"consumption_real_trn","investment_real_trn",
    "household_resource_nominal_trn","nominal_wage_proxy_man","real_wage_proxy_man","desired_real_trn",
    "supply_potential_real_trn","unmet_demand_real_trn","tax_revenue_trn","social_contributions","gg_pb",
    "central_debt","central_uncovered_need","backlog_real_trn","public_reconstruction_nominal_trn",
    "reconstruction_net_demand_real_trn")
POLICIES=("SQ","F","N3")
ROUTES=(("NEGATIVE_M05","BACKGROUND"),("NEGATIVE_M05","COMPOUND"),("BASE_1PCT","BACKGROUND"))
YEARS=tuple(map(str,range(2026,2056)))
MODELS=("b3","b4","b5","b6","b7")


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


def percentage(a,b):
    return 100*(a/b-1.)


def verify_assets(row,prior,k):
    cap=lambda field:float(row["b5_b6_"+field])
    for name,flow in (("renewal","renewal_deferred"),("policy","policy_unfilled")):
        opening=cap(name+"_open")
        near(opening,float(prior["b5_b6_"+name+"_close"]) if prior else 0.,("capital lag",k,name))
        near(cap(name+"_close"),opening*(1.-cap("depreciation"))-cap(flow),("capital accumulation",k,name))
    near(cap("supply_correction"),cap("yield_rate")*(1.-cap("depreciation"))*
         (cap("renewal_open")+cap("policy_open")),("capital services",k))
    near(cap("policy_gross_delivered")+cap("policy_unfilled"),cap("policy_orders_eligible"),("equipment delivery",k))
    near(cap("renewal_realized")+cap("renewal_deferred"),cap("renewal_benchmark"),("renewal",k))
    near(float(row["public_reconstruction_real_trn"])+float(row["private_reconstruction_real_trn"]),
         float(row["imported_real_trn"])+float(row["displaced_real_trn"])+float(row["reconstruction_net_demand_real_trn"]),
         ("physical recovery funding",k))


def ledger(row,previous,k):
    t={f.removeprefix("b5_b7_"):num(row,f) for f in row if f.startswith("b5_b7_")
       and f!="b5_b7_stabilizer_active"}
    d=t["adjusted_deflator"]
    assert d>0. and t["base_deflator"]>0. and row["b5_b7_stabilizer_active"]=="False",k
    eq=lambda a,b,label:near(a,b,(k,label))
    eq(d,float(row[DEFLATOR]),"native deflator")
    eq(float(row["nominal_gdp_trn"]),float(row[GDP])*d,"nominal GDP")
    eq(t["signed_gap_current"],(float(row["desired_real_trn"])-float(row["supply_potential_real_trn"]))
       /t["price_core_output"],"signed gap")
    eq(t["signed_gap_lag"],previous["signed_gap_current"] if previous else 0.,"lagged demand")
    eq(t["cost_growth_lag"],previous["unit_cost_log_growth"] if previous else 0.,"lagged cost")
    eq(t["prior_log_wedge"],previous["log_wedge"] if previous else 0.,"lagged price state")
    eq(t["demand_log_inflation"],.10*t["signed_gap_lag"],"demand coefficient")
    eq(t["cost_log_inflation"],.15*t["cost_growth_lag"],"cost coefficient")
    eq(t["persistence_log_inflation"],-.25*t["prior_log_wedge"],"carry")
    eq(t["log_wedge"],math.log(d/t["base_deflator"]),"wedge")
    eq(t["wage_reset_factor"],math.exp(-.25*(t["log_wedge"]-t["prior_log_wedge"])),"wage repricing")
    eq(t["real_unit_labor_cost"],(float(row["b5_wage_bill"])+float(row["b5_employer_contribution"]))
       /(float(row[GDP])*d),"labor cost")
    eq(t["unit_cost_log_growth"],math.log(t["real_unit_labor_cost"]/previous["real_unit_labor_cost"])
       if previous else 0.,"cost growth")
    eq(t["log_inflation"],math.log(d/previous["adjusted_deflator"]) if previous else 0.,"deflator chain")
    eq(t["log_inflation"],sum(t[x+"_log_inflation"] for x in
                           ("base","inherited_crisis","demand","cost","persistence")),"price bridge")
    eq(t["legacy_current_markup"],0.,"excluded markup")
    eq(float(row["b5_wage_bill"])*float(row["b5_contribution_rate"]),
       float(row["b5_book_common_contribution"]),"contribution base")
    if k[3]=="SQ":
        eq(float(row["social_contributions"]),float(row["b5_book_common_contribution"]),"SQ contribution receipt")
    t.update(stabilizer_active=False, tax_price_inflation=None, measured_cpi=None,
        imported_input_prices=None, corporate_markup_model=None, monetary_policy_response=None,
        household_resource_in_gdp_prices=float(row["household_resource_nominal_trn"])/d,
        wage_real_in_gdp_prices=num(row,"b5_real_wage_proxy_man"),
        household_nominal_resource=float(row["household_resource_nominal_trn"]),
        wage_nominal=num(row,"b5_nominal_wage_proxy_man"), wage_bill=num(row,"b5_wage_bill"),
        employer_contribution=num(row,"b5_employer_contribution"),
        household_contribution=num(row,"b5_household_contribution"),
        pension_real_difference=num(row,"b5_pension_real_delta"),
        fiscal_social_contributions=num(row,"social_contributions"))
    return t


def assemble(args):
    off,on=native(args.off),native(args.on)
    demand,low=(native(p,ROUTES[:1]) for p in (args.demand,args.low))
    fixed={key(r):r for r in csv.DictReader(io.StringIO(blob(args.repo,B6,f"{B6_DIR}/Annual_Comparison.csv").decode()))}
    assert fixed.keys()==on.keys()
    prior=json.loads(blob(args.repo,B6,f"{B6_DIR}/Validation.json"))
    states,prices,annual,nonconverged,conditions,sensitivity,summary={},{},[],[],[],[],[]
    checks={}
    for k,row in sorted(on.items()):
        ref,control=fixed[k],off[k]
        t=ledger(row,states.get(k[:-1]),k)
        states[k[:-1]]=t
        prices[k]=dict(zip(KEY,k))|t
        result=dict(zip(KEY,k))
        for m in MODELS[:-1]:
            result[m+"_converged"]=ref[m+"_converged"]=="True"
        conv=row["resolution_converged"]=="True"
        assert (control["resolution_converged"]=="True")==result["b6_converged"]
        if not conv:
            nonconverged.append(dict(result,iterations=row["resolution_iterations"],
                                    funding_over=num(row,"funding_over_nominal_trn")))
        result.update(b7_converged=conv,b7_iterations=row["resolution_iterations"],
                      b7_funding_over=num(row,"funding_over_nominal_trn"))
        for field in METRICS:
            col="b5_"+field if field in ("nominal_wage_proxy_man","real_wage_proxy_man") else field
            a,b,c=num(ref,"b6_"+field),num(control,col),num(row,col)
            if a is not None:
                near(a,b,("B6 OFF",k,field))
                checks[field]=max(checks.get(field,0.),abs(a-b))
            if k[-1]=="2026" and b is not None:
                near(b,c,("2026",k,field))
            result.update({m+"_"+field:num(ref,m+"_"+field) for m in MODELS[:-1]})
            result.update({"b7_"+field:c,"b7_minus_b6_"+field:c-b if b is not None else None})
        for field in (GDP,"nominal_gdp_trn","consumption_real_trn","investment_real_trn",
                      "tax_revenue_trn","central_uncovered_need","backlog_real_trn"):
            assert float(row[field])>=-1e-8,(k,field)
        near(float(row[GDP]),min(float(row["desired_real_trn"]),float(row["supply_potential_real_trn"])),("native capacity",k))
        year=int(k[-1])
        pk=(*k[:-1],str(year-1))
        verify_assets(row,on.get(pk),k)
        bg=(*k[:2],"BACKGROUND",*k[3:])
        for m in MODELS:
            ix=result[m+"_"+DEFLATOR]
            gd=result[m+"_"+GDP]
            result[m+"_price_index"]=ix/(600/580)*100.
            result[m+"_inflation_pct"]=percentage(ix,num(fixed[pk],m+"_"+DEFLATOR)) if m!="b7" and pk in fixed else (
                percentage(ix,float(on[pk][DEFLATOR])) if m=="b7" and pk in on else None)
            result[m+"_crisis_delta"]=gd-(float(on[bg][GDP]) if m=="b7" else num(fixed[bg],m+"_"+GDP))
            result[m+"_crisis_price_pct"]=percentage(ix,float(on[bg][DEFLATOR]) if m=="b7" else num(fixed[bg],m+"_"+DEFLATOR))
            bg_prev=(*bg[:-1],str(year-1))
            if bg_prev in fixed:
                bg_inflation=(percentage(float(on[bg][DEFLATOR]),float(on[bg_prev][DEFLATOR])) if m=="b7" else
                              percentage(num(fixed[bg],m+"_"+DEFLATOR),num(fixed[bg_prev],m+"_"+DEFLATOR)))
                result[m+"_crisis_inflation_delta_pp"]=result[m+"_inflation_pct"]-bg_inflation
            else:
                result[m+"_crisis_inflation_delta_pp"]=None
        def log_growth(field):
            return math.log(float(row[field])/float(on[pk][field])) if pk in on else None
        real_growth, nominal_growth=log_growth(GDP),log_growth("nominal_gdp_trn")
        if real_growth is not None:
            near(nominal_growth,real_growth+t["log_inflation"],("nominal growth decomposition",k))
        result.update(b7_real_log_growth=real_growth,b7_nominal_log_growth=nominal_growth,
            b7_household_resource_in_gdp_prices=t["household_resource_in_gdp_prices"],
            b7_employer_contribution=t["employer_contribution"],
            b7_household_contribution=t["household_contribution"],
            b7_effective_labor=num(row,"b5_effective_labor"),
            b7_policy_adjusted_stock=num(row,"b5_b6_policy_adjusted_stock"),
            b7_renewal_difference_stock=num(row,"b5_b6_renewal_close"),
            b7_physical_recovery_stock=num(row,"capital_close_real_trn"),
            b7_actual_cpi=None)
        condition_fields=("vat_standard_rate","vat_basket_index","education_trigger","education_trigger_assessed_growth",
                          "gini_trigger","migration_trigger","circuit_halted")
        decisions=dict(zip(KEY,k))
        for f in condition_fields:
            p,q=num(control,"policy_"+f),num(row,"policy_"+f)
            decisions.update({"b6_"+f:p,"b7_"+f:q,"delta_"+f:q-p if p is not None and q is not None else None})
        if k[3]=="N3":
            near(decisions["b6_vat_standard_rate"],decisions["b7_vat_standard_rate"],("N3 VAT",k))
        conditions.append(decisions)
        annual.append(result)
    for k in sorted(demand):
        a,b,c,d=(float(s[k][GDP]) for s in (off,demand,on,low))
        near(num(demand[k],"b5_b7_cost_log_inflation"),0.,("demand stage cost off",k))
        near(num(low[k],"b5_b7_demand_log_inflation"),.05*num(low[k],"b5_b7_signed_gap_lag"),("lower slope",k))
        sensitivity.append(dict(zip(KEY,k),b6=a,demand_only=b,b7=c,lower_demand_slope=d,
            demand_step=b-a,cost_step=c-b,lower_slope_minus_on=d-c,
            b6_deflator=num(off[k],DEFLATOR),demand_deflator=num(demand[k],DEFLATOR),
            b7_deflator=num(on[k],DEFLATOR),lower_slope_deflator=num(low[k],DEFLATOR),
            demand_converged=demand[k]["resolution_converged"],lower_slope_converged=low[k]["resolution_converged"]))
    dynamics=[]
    for k in sorted({key(r)[:-1] for r in annual}):
        seq=[r for r in annual if key(r)[:-1]==k];end=seq[-1]
        summary.append(dict(zip(KEY[:-1],k),
            **{m+"_"+v+"_2055":end[m+"_"+v] for m in MODELS for v in (GDP,"nominal_gdp_trn","price_index","inflation_pct")},
            **{m+"_crisis_cumulative":sum(r[m+"_crisis_delta"] for r in seq) for m in MODELS},
            b7_crisis_price_pct_2055=end["b7_crisis_price_pct"],
            b7_crisis_inflation_delta_pp_2055=end["b7_crisis_inflation_delta_pp"],
            converged=end["b7_converged"],
            recovery_year=next((r["year"] for r in seq if k[2]=="COMPOUND" and r["year"]>="2031"
                                and r["b7_backlog_real_trn"]<1e-9),None)))
        infl=[r["b7_inflation_pct"] for r in seq if r["b7_inflation_pct"] is not None]
        jumps=[b-a for a,b in zip(infl,infl[1:])]
        signs=[1 if x>0 else -1 for x in jumps if abs(x)>.05]
        dynamics.append(dict(zip(KEY[:-1],k),min_inflation_pct=min(infl),max_inflation_pct=max(infl),
            largest_inflation_change_pp=max(map(abs,jumps)),inflation_change_sign_switches=sum(a!=b for a,b in zip(signs,signs[1:])),
            stabilizer_count=0,minimum_deflator=min(r["b7_"+DEFLATOR] for r in seq)))
    fiscal=read(args.on/"Fiscal_BASE.csv")
    assert len(fiscal)==len({(*key(r),r["scope"]) for r in fiscal})==1080
    for r in fiscal:
        near(float(r["pb"]),float(r["primary_revenue"])-float(r["primary_expenditure"]),("PB",key(r)))
        near(float(r["debt_close"]),float(r["debt_open"])+float(r["net_financing"]),("debt",key(r)))
    for name,d in (("Annual_Comparison",annual),("Price_Ledger",list(prices.values())),("Summary",summary),
                   ("Sensitivity",sensitivity),("Policy_Conditions",conditions),("Fiscal_B7",fiscal)):
        write(args.out/(name+".csv"),d)
    validation=dict(b7_rows=len(on),b6_off_rows=len(off),fiscal_rows=len(fiscal),demand_rows=len(demand),
        low_slope_rows=len(low),b6_off_max_abs=checks,nonconvergence=nonconverged,price_dynamics=dynamics,
        b3_preserved_nonconvergence=prior["b3_preserved_nonconvergence"],
        native_checks=json.loads((args.on/"Validation.json").read_text()))
    (args.out/"Validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    return annual


def ui(repo,out,records):
    html=blob(repo,B6,f"{B6_DIR}/Comparison.html").decode()
    data={m:[[ *key(r)[:4],int(r["year"]),r[m+"_converged"],r[m+"_"+GDP],r[m+"_nominal_gdp_trn"],
           r[m+"_price_index"],r[m+"_inflation_pct"],r[m+"_crisis_delta"]] for r in records] for m in MODELS}
    html=re.sub(r'^<script>const SPE_ROWS=.*?</script>$',
                lambda _:f'<script>const SPE_ROWS={json.dumps(data,allow_nan=False,separators=(",",":"))};</script>',
                html,flags=re.M)
    metadata=dict(metrics={GDP:["実質GDP","実質兆円"],"nominal_gdp_trn":["名目GDP","兆円"],
                            "price_index":["GDPデフレーター","2026年＝100"],"inflation_pct":["デフレーター前年比","%"],
                            "crisis_delta":["実質GDPの平時差","実質兆円"]},
                  version=REQUEST,policy_source="ed36668086af97f1b7cb43f86f694adab86c3b32",model_source=B6)
    html=re.sub(r"^const data=.*?;$",lambda _:f"const data={json.dumps(metadata,ensure_ascii=False)};",html,flags=re.M)
    html=html.replace("B3／B4／B5／B6 資本形成と有効労働の試験比較","B3〜B7 物価・実質GDP・名目GDPの試験比較")
    html=html.replace("B3・B4・B5・B6を重ねる","B3〜B7を重ねる").replace(
        '<option value="b6">B6 ON</option>','<option value="b6">B6 ON</option><option value="b7">B7 ON</option>')
    html=html.replace('["b3","b4","b5","b6"]','["b3","b4","b5","b6","b7"]')
    html=html.replace("B3・B4・B5は異なる破線、B6は実線。","B3〜B6は異なる破線、B7は実線。")
    html=html.replace("b6:[]","b6:[4,2,1,2],b7:[]")
    html=html.replace("B6は基準更新との差分資本と実現率を接続する試験です。設備配分と有効労働の反応は未較正です。",
        "B7は前年の需給と実質単位労働費用をGDPデフレーターにつなぐ未較正試験です。CPIの推計は対象外です。")
    (out/"Comparison.html").write_text(html)


def manifest(out):
    data=[]
    for path in sorted(out.iterdir()):
        if path.is_file() and path.name!="Manifest.csv":
            b=path.read_bytes();data.append(dict(path=path.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    write(out/"Manifest.csv",data)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","out","off","on","demand","low"):
        parser.add_argument("--"+name,required=True,type=Path)
    args=parser.parse_args()
    ui(args.repo,args.out,assemble(args))
    manifest(args.out)
