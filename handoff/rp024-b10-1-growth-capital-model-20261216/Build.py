"""Verify native B10-1 and OFF runs and build comparisons to fixed B9."""
import argparse
import csv
import hashlib
import io
import json
import math
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

from Growth import CAPITAL_ELASTICITY, DEPRECIATION, INITIAL_CAPITAL, INITIAL_OUTPUT, NORMAL_FINANCE_SHARE

PIN="9ce5e961a153a96f6ee30fc6cec694d63d44e377"
B9="handoff/rp024-b9-integrated-full-series-20261216"
KEY=("condition","path","risk_case","policy","year")
GDP="real_gdp_trn"
P="implicit_gdp_deflator"
COMPARE=(GDP,"nominal_gdp_trn",P,"desired_real_trn","supply_potential_real_trn","unmet_demand_real_trn",
         "investment_real_trn","household_real_resources","tax_revenue_trn","gg_pb","central_debt",
         "central_uncovered_need","backlog_real_trn","social_contributions")
CONTROLS=(*COMPARE,"consumption_real_trn","household_resource_nominal_trn","public_reconstruction_nominal_trn",
          "direct_price_shock_pp","direct_core_multiplier","capital_open_real_trn","capital_close_real_trn",
          "repairs_real_trn","damage_tw_real_trn","damage_na_real_trn")
FIELDS=("capital_open","formation","depreciation","damage","repair","capital_close","labor","labor_index",
        "technology","disruption","capacity","ordinary_finance","policy_net_orders","financed_orders",
        "available_orders","delivery_ratio","investment_unfilled","replacement","expansion","displaced",
        "reconstruction_imports","legacy_demand_core")
CASES=(("NEGATIVE_M05","BACKGROUND"),("NEGATIVE_M05","COMPOUND"),("BASE_1PCT","BACKGROUND"))


def key(row):
    return tuple(row[k] for k in KEY)


def index(rows, fields=KEY):
    table={tuple(r[k] for k in fields):r for r in rows}
    assert len(table)==len(rows)
    return table


def read(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def fixed(repo,name):
    return list(csv.DictReader(io.StringIO(subprocess.check_output(
        ["git","-C",str(repo),"cat-file","blob",f"{PIN}:{B9}/{name}"]).decode())))


def write(p,rows):
    with p.open("w",newline="") as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def num(row,name):
    value=row.get(name)
    return float(value) if value not in ("",None,"N/A") else None


def near(a,b,label,tol=1e-8):
    if not math.isclose(a,b,abs_tol=tol,rel_tol=0.):
        raise ValueError((label,a,b))


def verify_capital(row,k,prior):
    g=lambda name:num(row,"b5_b10_"+name)
    year=int(k[-1])
    near(g("capital_open"),num(prior,"b5_b10_capital_close") if prior else INITIAL_CAPITAL,(k,"opening"))
    near(g("ordinary_finance"),NORMAL_FINANCE_SHARE*num(prior,GDP) if prior else 0.,(k,"financing"))
    near(g("technology"),(num(prior,"b5_b10_technology")*(.995 if k[1]=="NEGATIVE_M05" else 1.01)
                          if prior else 1.),(k,"technology once"))
    near(g("depreciation"),DEPRECIATION*g("capital_open") if prior else 0.,(k,"depreciation"))
    near(g("damage"),num(row,"damage_tw_real_trn")+num(row,"damage_na_real_trn"),(k,"physical loss once"))
    near(g("repair"),num(row,"repairs_real_trn"),(k,"physical repair once"),tol=1e-6)
    near(g("formation"),g("available_orders")*g("delivery_ratio"),(k,"delivery"))
    near(g("delivery_ratio"),min(1.,num(row,GDP)/num(row,"desired_real_trn")),(k,"delivery ratio"))
    near(g("replacement")+g("expansion"),g("formation"),(k,"formation partition"))
    near(g("formation")+g("investment_unfilled"),g("available_orders"),(k,"rationing"))
    near(g("capital_close"),g("capital_open")-g("depreciation")-g("damage")+
         g("formation")+g("repair"),(k,"capital stock flow"))
    expected=INITIAL_OUTPUT*g("technology")*g("disruption")*((g("capital_open")-g("damage"))/
             INITIAL_CAPITAL)**CAPITAL_ELASTICITY*g("labor_index")**(1.-CAPITAL_ELASTICITY)
    near(expected,num(row,"supply_potential_real_trn"),(k,"Cobb-Douglas ceiling"))
    near(g("labor"),num(row,"b5_effective_labor"),(k,"common labor link"),tol=1e-6)
    near(num(row,GDP),min(num(row,"desired_real_trn"),expected),(k,"GDP clearing"))
    near(num(row,"nominal_gdp_trn"),num(row,GDP)*num(row,P),(k,"nominal GDP"))
    if year==2026:
        near(num(row,GDP),580.,(k,"real anchor"))
        near(num(row,"nominal_gdp_trn"),600.,(k,"nominal anchor"))
        near(g("formation")+g("damage")+g("repair"),0.,(k,"opening anchor flows"))
    assert 0.<=g("formation")<=g("available_orders")<=g("financed_orders"),k


def analysis(repo,on,off,out):
    expected={("C",path,risk,p,str(y)) for path,risk in CASES for p in ("SQ","F","N3")
              for y in range(2026,2056)}
    old=index([r for path in ("NEGATIVE_M05","BASE_1PCT")
        for r in fixed(repo,f"Annual_B9_C_{path}.csv") if key(r) in expected])
    current=index(read(on/"Annual_BASE.csv"))
    control=index(read(off/"Annual_BASE.csv"))
    assert old.keys()==control.keys()==current.keys()==expected
    fvat_keys={k for k in expected if k[3]=="F"}
    for root in (on,off):
        native=index([r for r in read(root/"VAT_Trace.csv") if r["scenario"]=="BASE"])
        b9=index([r for r in fixed(repo,"F_VAT_Trace.csv") if r["scenario"]=="BASE" and key(r) in fvat_keys])
        assert native.keys()==b9.keys()==fvat_keys
        for k,r in native.items():
            for f in ("standard_rate","food_rate","education_coverage","maximum_relief_rate",
                      "medical_coverage","land_asset_coverage","residential_rent_coverage"):
                near(num(r,f),num(b9[k],f),(k,f))
    fiscal=index(read(on/"Fiscal_BASE.csv"),(*KEY,"scope"))
    assert fiscal.keys()=={(*k,s) for k in expected for s in
                           ("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")}
    for k,r in fiscal.items():
        near(num(r,"primary_revenue")-num(r,"primary_expenditure"),num(r,"pb"),(k,"PB"))
        near(num(r,"debt_open")+num(r,"net_financing"),num(r,"debt_close"),(k,"debt"))
        near(num(r,"assets_open")+num(r,"asset_acquisition")-num(r,"asset_drawdown"),num(r,"assets_close"),(k,"assets"))
    for group in (current,control):
        for r in group.values():
            r["household_real_resources"]=num(r,"household_resource_nominal_trn")/num(r,P)
    comparisons=[]
    ledger=[]
    sensitivity=[]
    verified=defaultdict(float)
    series=defaultdict(list)
    raw_names=("resolution_iterations","convergence_work_residual","funding_over_nominal_trn",
               "convergence_iteration_limit","convergence_work_tolerance")
    budget=("resolution_converged",*raw_names)
    annual=[]
    for k in sorted(expected):
        r,b,t=current[k],old[k],control[k]
        identifier=dict(zip(KEY,k))
        y=int(k[-1])
        prior=current.get((*k[:-1],str(y-1)))
        verify_capital(r,k,prior)
        for f in CONTROLS:
            x,z=num(b,f),num(t,f)
            assert (x is None)==(z is None),(k,f)
            if x is not None:
                near(x,z,(k,"OFF",f))
                verified[f]=max(verified[f],abs(x-z))
        assert (t["resolution_converged"]=="True")==(b["converged"]=="True"),k
        near(num(r,"nominal_gdp_trn"),num(r,GDP)*num(r,P),(k,"price"))
        near(num(r,"gg_pb"),num(fiscal[(*k,"GENERAL_GOVERNMENT")],"pb"),(k,"GDP fiscal coupling"))
        near(num(r,"central_debt"),num(fiscal[(*k,"CENTRAL")],"debt_close"),(k,"central debt mapping"))
        near(num(r,"gg_pb"),sum(num(fiscal[(*k,s)],"pb") for s in
             ("CENTRAL","LOCAL","SOCIAL_SECURITY")),(k,"consolidated PB"))
        if k[2]=="COMPOUND":
            near(num(r,"direct_price_shock_pp"),num(b,"direct_price_shock_pp"),(k,"direct price shock"))
            if r["resolution_converged"]=="True":
                assert num(r,"convergence_work_residual")<num(r,"convergence_work_tolerance"),k
                assert num(r,"funding_over_nominal_trn")<=1e-9,k
        if k[3]=="N3":
            near(num(r,"policy_vat_standard_rate"),num(t,"policy_vat_standard_rate"),(k,"legacy VAT diagnostic"))
        capital={f:num(r,"b5_b10_"+f) for f in FIELDS}
        ledger.append(identifier|capital|{f:r[f] for f in budget}|{
            "b9_physical_pool_open":num(b,"capital_open_real_trn"),"b9_physical_pool_close":num(b,"capital_close_real_trn"),
            "b9_effective_labor":num(b,"effective_labor"),"b9_renewal_difference_stock":num(b,"renewal_difference_stock"),
            "b9_policy_adjusted_stock":num(b,"policy_adjusted_stock"),
            "nonproductive_formation":None,"ordinary_equipment_imports":None})
        near(num(r,"b5_b7_base_deflator"),num(t,"b5_b7_base_deflator"),(k,"fixed base deflator"))
        near(num(r,"b5_wage_bill")*num(r,"b5_contribution_rate"),
             num(r,"b5_book_common_contribution"),(k,"household and employer contribution base"))
        annual.append(identifier|{f:num(r,f) for f in COMPARE}|
                      {f:r[f] for f in budget}|{"productive_investment_real_trn":capital["formation"],
                       "productive_investment_unfilled_real_trn":capital["investment_unfilled"]})
        comp=identifier.copy()
        for f in COMPARE:
            x,z=num(b,f),num(r,f)
            comp.update({f"b9_{f}":x,f"b10_{f}":z,f"delta_{f}":z-x})
        for version,group in (("b9",old),("b10",current)):
            v=group[k]
            own=num(group[(*k[:2],"BACKGROUND",k[3],k[4])],GDP)
            sq=num(group[(*k[:2],"BACKGROUND","SQ",k[4])],GDP)
            own_gap=num(v,GDP)-own
            comp.update({f"{version}_own_background_gap":own_gap,
                         f"{version}_own_background_loss":max(0.,-own_gap),
                         f"{version}_policy_background_minus_sq":own-sq,
                         f"{version}_sq_background_gap":num(v,GDP)-sq})
            assert math.isclose(comp[f"{version}_sq_background_gap"],own_gap+own-sq,abs_tol=1e-10)
        comp.update(b9_converged=b["converged"],b10_converged=r["resolution_converged"],
                    **{"b10_"+f:r[f] for f in raw_names})
        comparisons.append(comp)
        series[k[:-1]].append(comp)
        if y>2026:
            formation=num(prior,"b5_b10_formation")
            productive_open=capital["capital_open"]-capital["damage"]
            no_prior_formation=capital["capacity"]*((productive_open-formation)/productive_open)**CAPITAL_ELASTICITY
            sensitivity.append(identifier|dict(prior_realized_formation=formation,
                production_ceiling=capital["capacity"],production_ceiling_without_prior_formation=no_prior_formation,
                direct_capacity_effect=capital["capacity"]-no_prior_formation,
                scope="ONE_YEAR_FIXED_OTHER_INPUTS"))
    summaries=[]
    for group,rows in series.items():
        last=rows[-1]
        s=dict(zip(KEY[:-1],group))
        for version in ("b9","b10"):
            for name in ("own_background_gap","own_background_loss","policy_background_minus_sq","sq_background_gap"):
                s[version+"_cumulative_"+name]=sum(r[version+"_"+name] for r in rows)
            s[version+"_gdp_2055"]=last[version+"_"+GDP]
            s[version+"_converged"]=last[version+"_converged"]
        summaries.append(s)
    write(out/"Annual_B10.csv",annual)
    write(out/"Annual_OFF_Control.csv",[
        dict(zip(KEY,k))|{f:num(control[k],f) for f in CONTROLS}|
        {"converged":control[k]["resolution_converged"]} for k in sorted(expected)])
    write(out/"Capital_Labor_Productivity.csv",ledger)
    write(out/"Comparison_B9_B10.csv",comparisons)
    write(out/"Series_Summary.csv",summaries)
    write(out/"Capital_Sensitivity.csv",sensitivity)
    shutil.copyfile(on/"Fiscal_BASE.csv",out/"Fiscal_B10.csv")
    shutil.copyfile(on/"VAT_Trace.csv",out/"VAT_Trace.csv")
    shutil.copyfile(on/"Dependencies.json",out/"Native_Dependencies.json")
    shutil.copyfile(on/"Schedule.json",out/"Native_Schedule.json")
    diagnostics=[r for r in annual if r["convergence_work_residual"]]
    result=dict(native_rows=len(current),control_rows=len(control),fiscal_rows=len(fiscal),
        control_max_absolute_error=verified,unconverged_keys=[list(k) for k in sorted(
            {key(r)[:-1] for r in annual if r["resolution_converged"]!="True"})],
        maximum_work_residual=max(float(r["convergence_work_residual"]) for r in diagnostics),
        maximum_iterations=max(int(r["resolution_iterations"]) for r in diagnostics),
        maximum_funding_over=max(float(r["funding_over_nominal_trn"]) for r in diagnostics),
        native_validations={folder.name:json.loads((folder/"Validation.json").read_text()) for folder in (on,off)})
    (out/"Validation.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))


def manifest(out):
    entries=[]
    sums=[]
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name not in ("Manifest.csv","SHA256SUMS.txt"):
            data=p.read_bytes()
            digest=hashlib.sha256(data).hexdigest()
            entries.append(dict(path=p.name,bytes=len(data),sha256=digest))
            sums.append(f"{digest}  {p.name}")
    write(out/"Manifest.csv",entries)
    sums.append(f"{hashlib.sha256((out/'Manifest.csv').read_bytes()).hexdigest()}  Manifest.csv")
    (out/"SHA256SUMS.txt").write_text("\n".join(sums)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for f in ("repo","on","off","out"):
        parser.add_argument("--"+f,type=Path,required=True)
    args=parser.parse_args()
    analysis(args.repo,args.on,args.off,args.out)
