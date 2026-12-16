"""Build and validate the B10-2 native output, controls and sensitivity results."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
from collections import defaultdict

from Growth import RESERVE_SHARE, MAX_SLOWDOWN, SKILL_RESPONSE, SKILL_LOSS_CAP

B102="d3bf12ba23c51f0e5da55966b3f31060e776f018"
DIR102="handoff/rp024-b10-2-demand-supply-dynamics-20261216"
B101="64b57d0b6da07fcd6214ba444a79113ff0b46e9d"
DIR101="handoff/rp024-b10-1-growth-capital-model-20261216"
B9="9ce5e961a153a96f6ee30fc6cec694d63d44e377"
DIR9="handoff/rp024-b9-integrated-full-series-20261216"
KEY=("condition","path","risk_case","policy","year")
SCOPES=("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")
GDP="real_gdp_trn"
PRICE="implicit_gdp_deflator"
METRICS=(GDP,"nominal_gdp_trn",PRICE,"desired_real_trn","supply_potential_real_trn","unmet_demand_real_trn",
         "household_real_resources","tax_revenue_trn","gg_pb","central_debt","central_uncovered_need",
         "backlog_real_trn","social_contributions","investment_real_trn")
SOLVER=("resolution_converged","resolution_iterations","convergence_work_residual","funding_over_nominal_trn",
        "convergence_iteration_limit","convergence_work_tolerance")
STOCK=("capital_open","capital_close","formation","depreciation","damage","repair","labor","labor_index",
       "technology","disruption","ordinary_finance","policy_net_orders","financed_orders","available_orders",
       "delivery_ratio","investment_unfilled","replacement","expansion","displaced","reconstruction_imports",
       "legacy_demand_core","capacity")
DECISION=("skill_factor","prevailing_weakness","prevailing_expansion","preceding_weak_streak",
          "preceding_operating_proxy","ordinary_funding_cap","ordinary_wanted","ordinary_authorized",
          "funding_reserve","ordinary_unfunded","demand_shift")
OUTCOME=("utilization","sales_growth","order_growth","current_weakness","current_expansion","weak_streak",
         "real_wage_cost","real_employer_cost","operating_proxy","replacement_shortfall","extra_disposal")


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def pinned(repo,pin,path):
    data=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{path}"])
    return list(csv.DictReader(io.StringIO(data.decode())))


def ix(rows,keys=KEY):
    result={}
    for r in rows:
        k=tuple(r[f] for f in keys)
        assert k not in result,k
        result[k]=r
    return result


def f(r,name):
    value=r.get(name)
    return None if value in (None,"","N/A") else float(value)


def close(a,b,context,tol=1e-8):
    if a is None or b is None:
        assert a is b,(context,a,b)
    elif not math.isclose(a,b,rel_tol=0.,abs_tol=tol):
        raise ValueError((context,a,b))


def write(path,rows):
    rows=list(rows)
    columns=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,columns,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def native(root,keys):
    rows=ix(read(root/"Annual_BASE.csv"))
    assert rows.keys()==keys,(root,rows.keys()-keys,keys-rows.keys())
    for r in rows.values():
        r["household_real_resources"]=f(r,"household_resource_nominal_trn")/f(r,PRICE)
    return rows


def ledger_row(row,k,mode,table):
    prior=table.get((*k[:-1],str(int(k[-1])-1)))
    prior2=table.get((*k[:-1],str(int(k[-1])-2)))
    cap={s:f(row,"b5_b10_"+s) for s in (*STOCK,*DECISION)}
    cap.update({s:f(row,"b5_b102_"+s) for s in OUTCOME})
    q=f(row,GDP)
    desired=f(row,"desired_real_trn")
    ceiling=f(row,"supply_potential_real_trn")
    confirm=lambda a,b,label,tol=1e-8: close(a,b,(mode,k,label),tol)
    confirm(q,min(desired,ceiling),"GDP")
    confirm(f(row,"nominal_gdp_trn"),q*f(row,PRICE),"price identity")
    confirm(cap["capital_open"],f(prior,"b5_b10_capital_close") if prior else 1740.,"capital timing")
    confirm(cap["depreciation"],.05*cap["capital_open"] if prior else 0.,"depreciation")
    confirm(cap["ordinary_finance"],.15*f(prior,GDP) if prior else 0.,"funding ceiling")
    confirm(cap["capital_close"],cap["capital_open"]-cap["depreciation"]-cap["damage"]-
            cap["extra_disposal"]+cap["repair"]+cap["formation"],"capital identity")
    confirm(cap["damage"],f(row,"damage_tw_real_trn")+f(row,"damage_na_real_trn"),"damage once")
    confirm(cap["repair"],f(row,"repairs_real_trn"),"repair once",1e-6)
    confirm(cap["labor"],f(row,"b5_effective_labor"),"effective labor once",1e-6)
    confirm(cap["capacity"],580.*cap["technology"]*cap["disruption"]*
            ((cap["capital_open"]-cap["damage"])/1740.)**.35*cap["labor_index"]**.65,"unchanged production function")
    confirm(cap["capacity"],ceiling,"used production function")
    confirm(cap["utilization"],q/ceiling,"utilization")
    confirm(cap["delivery_ratio"],q/desired,"resource allocation")
    confirm(cap["financed_orders"],max(0.,cap["ordinary_authorized"]+cap["policy_net_orders"]) if prior else 0.,
            "policy orders booked once")
    confirm(cap["available_orders"],max(0.,cap["financed_orders"]-cap["displaced"]),"repair displacement")
    confirm(cap["formation"],cap["available_orders"]*cap["delivery_ratio"],"production assets delivered")
    confirm(cap["investment_unfilled"],cap["available_orders"]-cap["formation"],"unfilled")
    confirm(cap["replacement_shortfall"],max(0.,cap["depreciation"]-cap["formation"]),"replacement deficit")
    confirm(cap["replacement"]+cap["expansion"],cap["formation"],"use of investment")
    assert 0.<=cap["formation"]<=cap["available_orders"]<=cap["financed_orders"]
    assert 0.<=cap["ordinary_authorized"]<=cap["ordinary_funding_cap"]<=cap["ordinary_finance"]
    confirm(cap["operating_proxy"],q-cap["real_wage_cost"]-cap["real_employer_cost"],"operating proxy")
    old_cap=min(cap["ordinary_finance"],max(0.,cap["preceding_operating_proxy"]))
    confirm(f(row,"b5_b10_before_price_funding_cap"),old_cap,"unpriced funding cap")
    confirm(cap["ordinary_funding_cap"],min(old_cap,old_cap*f(row,"b5_b7_finance_price_factor")),"priced funding cap")
    if prior:
        confirm(cap["preceding_operating_proxy"],f(prior,"b5_b102_operating_proxy"),"margin lag")
    for suffix,disabled in (("weakness","NO_WEAKNESS"),("expansion","NO_EXPANSION")):
        expected=min(f(prior,"b5_b102_current_"+suffix),f(prior2,"b5_b102_current_"+suffix)) if prior2 and mode!=disabled else 0.
        confirm(cap["prevailing_"+suffix],expected,"persistence "+suffix)
    confirm(cap["skill_factor"],1.-min(SKILL_LOSS_CAP,SKILL_RESPONSE*cap["prevailing_weakness"]),"skill transmission")
    confirm(cap["ordinary_wanted"],cap["ordinary_finance"]*(1.-RESERVE_SHARE-
            min(MAX_SLOWDOWN,2.*cap["prevailing_weakness"]) +
            min(RESERVE_SHARE,2.*cap["prevailing_expansion"])),"desired investment")
    confirm(cap["ordinary_authorized"],min(cap["ordinary_funding_cap"],cap["ordinary_wanted"]),"authorized")
    confirm(cap["funding_reserve"],cap["ordinary_funding_cap"]-cap["ordinary_authorized"],"reserve")
    confirm(cap["ordinary_unfunded"],cap["ordinary_wanted"]-cap["ordinary_authorized"],"unfunded")
    confirm(cap["demand_shift"],cap["ordinary_authorized"]-cap["ordinary_finance"],"net budget allocation in demand")
    confirm(cap["technology"],f(prior,"b5_b10_technology")*(.995 if k[1]=="NEGATIVE_M05" else 1.01) if prior else 1.,"technology")
    if not prior:
        confirm(q,580.,"initial real")
        confirm(f(row,"nominal_gdp_trn"),600.,"initial nominal")
    return dict(zip(KEY,k),mode=mode)|cap|{n:row.get(n) for n in SOLVER}|{
        "real_gdp_trn":q,"desired_real_trn":desired,"unmet_demand_real_trn":f(row,"unmet_demand_real_trn"),
        "corporate_income_tax":None,"intermediate_inputs":None,"ordinary_imports":None,"observed_profit":None}


def fiscal(root,keys,rows):
    records=ix(read(root/"Fiscal_BASE.csv"),(*KEY,"scope"))
    assert records.keys()=={(*k,s) for k in keys for s in SCOPES}
    for k,r in records.items():
        close(f(r,"primary_revenue")-f(r,"primary_expenditure"),f(r,"pb"),(k,"PB"))
        close(f(r,"debt_open")+f(r,"net_financing"),f(r,"debt_close"),(k,"debt"))
        close(f(r,"assets_open")+f(r,"asset_acquisition")-f(r,"asset_drawdown"),f(r,"assets_close"),(k,"assets"))
    for k,r in rows.items():
        close(sum(f(records[(*k,s)],"pb") for s in SCOPES[:3]),f(r,"gg_pb"),(k,"consolidation"))
        close(f(records[(*k,"CENTRAL")],"debt_close"),f(r,"central_debt"),(k,"central alignment"))
    return records


def summarize(comp):
    groups=defaultdict(list)
    for r in comp:
        groups[tuple(r[k] for k in KEY[:-1])].append(r)
    for k,rows in groups.items():
        out=dict(zip(KEY[:-1],k))
        for v in ("b9","b101","b102","b103"):
            for which in ("own_background","sq_background"):
                values=[r[f"{v}_{which}_gap"] for r in rows]
                out[f"{v}_{which}_cumulative_signed"]=sum(values)
                out[f"{v}_{which}_cumulative_losses"]=sum(max(0.,-x) for x in values)
            out[f"{v}_gdp_2055"]=rows[-1][f"{v}_{GDP}"]
            out[f"{v}_converged"]=rows[-1][f"{v}_converged"]
        yield out


def manifest(out):
    entries=[]
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name not in ("Manifest.csv","SHA256SUMS.txt"):
            data=p.read_bytes()
            entries.append(dict(path=p.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    write(out/"Manifest.csv",entries)
    lines=[r["sha256"]+"  "+r["path"] for r in entries]
    lines.append(hashlib.sha256((out/"Manifest.csv").read_bytes()).hexdigest()+"  Manifest.csv")
    (out/"SHA256SUMS.txt").write_text("\n".join(lines)+"\n")


RATES={"ON":.02,"P0":0.,"P1":.01,"P3":.03,"NOREAL":.02}
PRICE_TERMS=("external_log_inflation","inertia_log_inflation","demand_log_inflation",
             "idle_log_inflation","cost_log_inflation","productivity_log_inflation","shock_log_inflation")
PRICE_TRACE=(*PRICE_TERMS,"domestic_log_inflation","log_inflation","shock_pp","previous_deflator",
             "signed_gap_lag","utilization_lag","cost_growth_lag","productivity_growth_lag",
             "real_unit_labor_cost","unit_cost_log_growth","productivity","productivity_growth",
             "utilization","base_deflator","adjusted_deflator","consumption_price","investment_price",
             "recovery_price","contract_price","wage_reset_factor","finance_price_factor",
             "counterfactual_indexed_wage_bill","real_wage_contract_effect")


def validate_price(k,row,prior,ref,mode,old):
    value=lambda n:f(row,"b5_b7_"+n)
    check=lambda a,b,label:close(a,b,(mode,k,label))
    p=f(row,PRICE)
    anchor=600./580.
    prior_p=f(prior,PRICE) if prior else anchor
    log_rate=math.log(p/prior_p)
    shock=(f(old,"direct_price_shock_pp") or 0.)/100.
    check(value("external_reference"),ref,"external reference used")
    check(value("external_log_inflation"),.5*math.log1p(ref) if prior else 0.,"reference pass")
    check(value("inertia_log_inflation"),.25*(f(prior,"b5_b7_log_inflation") if prior else 0.),"inertia")
    check(value("demand_log_inflation"),.04*min(.2,max(0.,value("signed_gap_lag"))) if prior else 0.,"demand")
    check(value("idle_log_inflation"),-.03*min(.2,1.-value("utilization_lag")) if prior else 0.,"idle")
    check(value("cost_log_inflation"),.15*max(-.08,min(.08,value("cost_growth_lag"))) if prior else 0.,"cost")
    check(value("productivity_log_inflation"),-.05*max(-.08,min(.08,value("productivity_growth_lag"))) if prior else 0.,"productivity")
    check(value("shock_pp"),shock,"unchanged direct price shock")
    check(math.expm1(log_rate)-math.expm1(value("domestic_log_inflation")),shock,"direct shock only once")
    check(log_rate,sum(value(n) for n in PRICE_TERMS),"price component closure")
    check(log_rate,value("log_inflation"),"price identity")
    check(p,value("adjusted_deflator"),"used price")
    check(value("previous_deflator"),prior_p,"price period")
    if prior:
        for n,previous in (("signed_gap_lag","signed_gap_current"),("utilization_lag","utilization"),
                           ("cost_growth_lag","unit_cost_log_growth"),("productivity_growth_lag","productivity_growth")):
            check(value(n),f(prior,"b5_b7_"+previous),"lag "+n)
    for label in ("consumption_price","investment_price","recovery_price"):
        check(value(label),p,label+" common proxy")
    contract=prior_p*(1.+ref) if prior else anchor
    check(value("contract_price"),contract,"predetermined price")
    check(value("wage_reset_factor"),(contract/p)**.5 if mode!="NOREAL" else 1.,"wage contract")
    check(value("finance_price_factor"),.5*(1.+contract/p) if mode!="NOREAL" else 1.,"nominal commitment")
    check(value("real_wage_contract_effect"),
          (f(row,"b5_wage_bill_before_gap")-value("counterfactual_indexed_wage_bill"))/p,"purchasing power transmission")
    check(f(row,"b5_book_common_contribution"),f(row,"b5_wage_bill")*f(row,"b5_contribution_rate"),"B5 contributions once")
    return {n:value(n) for n in PRICE_TRACE if n!="shock_pp"}|dict(external_reference=ref,
        realized_inflation=math.expm1(log_rate),direct_shock_percentage_points=100.*value("shock_pp"))


def build(repo,folder,out):
    b102=ix(pinned(repo,B102,DIR102+"/Annual_B102.csv"))
    b102_cap=ix(pinned(repo,B102,DIR102+"/Demand_Investment_Capital.csv"))
    b101=ix(pinned(repo,B101,DIR101+"/Annual_B10.csv"))
    keys=set(b102)
    assert len(keys)==270 and len({k[:-1] for k in keys})==9 and b101.keys()==keys
    old=ix([r for path in ("NEGATIVE_M05","BASE_1PCT")
            for r in pinned(repo,B9,f"{DIR9}/Annual_B9_C_{path}.csv")
            if tuple(r[f] for f in KEY) in keys])
    assert old.keys()==keys
    roots={m:folder/f"b103-native-{m}" for m in ("OFF",*RATES)}
    target={m:(keys if m in ("ON","OFF") else {k for k in keys if k[1]=="NEGATIVE_M05"
             and (m!="NOREAL" or k[2]=="BACKGROUND")}) for m in roots}
    rows={m:native(p,target[m]) for m,p in roots.items()}
    assert [len(rows[m]) for m in ("ON","OFF","P0","P1","P3","NOREAL")]==[270,270,180,180,180,90]
    on=rows["ON"]
    maximum=0.
    for k,r in rows["OFF"].items():
        for name in (*METRICS,"productive_formation","productive_unfilled",*SOLVER[1:]):
            if name.startswith("productive_"):
                alias={"productive_formation":"formation","productive_unfilled":"investment_unfilled"}[name]
                a=f(r,"b5_b10_"+alias)
            else:
                a=f(r,name)
            b=f(b102[k],name)
            close(a,b,(k,"OFF",name))
            if a is not None: maximum=max(maximum,abs(a-b))
        assert r["resolution_converged"]==b102[k]["resolution_converged"]
        for n in (*STOCK,*DECISION,*OUTCOME):
            a=f(r,("b5_b102_" if n in OUTCOME else "b5_b10_")+n)
            b=f(b102_cap[k],n)
            close(a,b,(k,"OFF",n))
            maximum=max(maximum,abs(a-b))
    write(out/"Annual_OFF_Control.csv",(dict(zip(KEY,k))|{n:r.get(n) for n in (*METRICS,*SOLVER)}|
          {n:r["b5_b10_"+n] for n in STOCK} for k,r in sorted(rows["OFF"].items())))
    vat=ix([r for r in pinned(repo,B102,DIR102+"/VAT_Trace.csv") if r["scenario"]=="BASE"])
    vat_fields=("standard_rate","food_rate","education_coverage","medical_coverage","land_asset_coverage",
                "residential_rent_coverage","maximum_relief_rate")
    ledgers={}
    annual=[]
    matrix={}
    for mode,table in rows.items():
        fiscal(roots[mode],table.keys(),table)
        collected=[]
        fiscal_rows=ix(read(roots[mode]/"Fiscal_BASE.csv"),(*KEY,"scope"))
        tax=ix([r for r in read(roots[mode]/"VAT_Trace.csv") if r["scenario"]=="BASE"])
        assert tax.keys()=={k for k in table if k[3]=="F"}
        for k,r in tax.items():
            for name in vat_fields: close(f(r,name),f(vat[k],name),(mode,k,name))
        for k,r in sorted(table.items()):
            refold=rows["OFF"][k]
            if k[3]=="N3":
                close(f(r,"policy_vat_standard_rate"),f(refold,"policy_vat_standard_rate"),(mode,k,"fixed VAT diagnostic"))
            close(f(r,"damage_tw_real_trn"),f(refold,"damage_tw_real_trn"),(mode,k,"fixed TW physical damage"))
            if r["resolution_converged"]=="True" and f(r,"convergence_work_residual") is not None:
                assert f(r,"convergence_work_residual")<f(r,"convergence_work_tolerance"),(mode,k)
                assert f(r,"funding_over_nominal_trn")<=1e-9,(mode,k)
            if mode=="OFF": continue
            prior=table.get((*k[:-1],str(int(k[-1])-1)))
            value=validate_price(k,r,prior,RATES[mode],mode,old[k])
            cap=ledger_row(r,k,mode,table)
            p=f(r,PRICE)
            output=f(r,GDP)
            nominal=f(r,"nominal_gdp_trn")
            debt=f(r,"central_debt")
            debt_real=debt/p
            central=fiscal_rows[(*k,"CENTRAL")]
            budget=f(r,"central_uncovered_need")
            resource=f(r,"household_resource_nominal_trn")
            close(output,nominal/p,(mode,k,"GDP ratio"))
            close(f(r,"household_real_resources"),resource/p,(mode,k,"household conversion"))
            close(debt_real/output,debt/nominal,(mode,k,"debt ratio"))
            fcap=f(r,"b5_b10_before_price_funding_cap")
            data=dict(zip(KEY,k),mode=mode)|{n:r.get(n) for n in (*METRICS,*SOLVER)}|value|dict(
                 wage_bill_nominal=f(r,"b5_wage_bill"),wage_bill_real=f(r,"b5_wage_bill")/p,
                 wage_proxy_nominal=f(r,"b5_nominal_wage_proxy_man"),wage_proxy_real=f(r,"b5_nominal_wage_proxy_man")/p,
                 household_resource_nominal=resource,consumption_real=f(r,"consumption_real_trn"),
                 consumption_nominal_proxy=f(r,"consumption_real_trn")*p,central_interest_nominal=f(central,"interest_paid"),
                 central_open_debt_nominal=f(central,"debt_open"),central_uncovered_real=budget/p,
                 central_debt_real=debt_real,central_debt_to_gdp=debt/nominal,
                 restoration_price=p,restoration_funding_room_nominal=f(r,"resource_room_nominal_trn"),
                 restoration_funding_room_real=(f(r,"resource_room_nominal_trn")/p if f(r,"resource_room_nominal_trn") is not None else None),
                 repair_real=f(r,"repairs_real_trn"),damage_tw=f(r,"damage_tw_real_trn"),damage_na=f(r,"damage_na_real_trn"),
                 public_reconstruction_real=f(r,"public_reconstruction_real_trn"),
                 private_reconstruction_real=f(r,"private_reconstruction_real_trn"),
                 origin_funding_binding=f(r,"funding_binding"),
                 restoration_workforce_limit=f(r,"workforce_limit_b8"),restoration_material_limit=f(r,"materials_limit_b8"),
                 restoration_funding_limit=f(r,"funding_limit_work"),restoration_work=f(r,"work_units"),
                 restoration_backlog_open=f(r,"backlog_open_real_trn"),
                 ordinary_funding_before_prices=fcap,ordinary_funding_price_effect=f(r,"b5_b10_funding_price_effect"),
                 nominal_prior_contract_half=.5*fcap*value["contract_price"] if mode!="NOREAL" else None,
                 nominal_current_indexed_half=(.5 if mode!="NOREAL" else 1.)*fcap*p,
                 productive_formation=cap["formation"],capital_close=cap["capital_close"],
                 ordinary_funding_cap=cap["ordinary_funding_cap"],ordinary_authorized=cap["ordinary_authorized"],
                 operating_proxy=cap["operating_proxy"],productive_unfilled=cap["investment_unfilled"])
            collected.append((data,cap))
        ledgers[mode]=collected
        matrix[mode]=dict(rows=len(table),series=len({k[:-1] for k in table}),
             unconverged=[list(k) for k in sorted({k[:-1] for k,r in table.items() if r["resolution_converged"]!="True"})],
             max_work_residual=max((f(r,"convergence_work_residual") or 0.) for r in table.values()),
             max_funding_over=max((f(r,"funding_over_nominal_trn") or 0.) for r in table.values()),
             max_iterations=max(int(r["resolution_iterations"]) for r in table.values()))
    primary=ix([a for a,_ in ledgers["ON"]])
    price_max={}
    for m in ("P0","P1","P3"):
        price_max[m]=max(abs(f(r,PRICE)-f(on[k],PRICE)) for k,r in rows[m].items() if int(k[-1])>2026)
        assert price_max[m]>1e-4,m
    comparisons=[]
    for k,r in sorted(on.items()):
        record=dict(zip(KEY,k))
        for v,table in (("b9",old),("b101",b101),("b102",b102),("b103",on)):
            vals=table[k]
            for name in METRICS: record[v+"_"+name]=f(vals,name)
            for who,p in (("own",k[3]),("sq","SQ")):
                record[f"{v}_{who}_background_gap"]=f(vals,GDP)-f(table[(*k[:2],"BACKGROUND",p,k[-1])],GDP)
            record[v+"_converged"]=vals.get("resolution_converged",vals.get("converged"))
        for name in METRICS:
            for v in ("b9","b101","b102"):
                record[f"b103_minus_{v}_{name}"]=record["b103_"+name]-record[v+"_"+name]
        comparisons.append(record)
    write(out/"Annual_B103.csv",primary.values())
    write(out/"Capital_Investment_Income.csv",(cap for _,cap in ledgers["ON"]))
    write(out/"Comparison_Annual.csv",comparisons)
    write(out/"Series_Summary.csv",summarize(comparisons))
    for m in ("P0","P1","P3","NOREAL"):
        write(out/f"Sensitivity_{m}.csv",(r|{f"vs_on_{n}":f(r,n)-f(primary[tuple(r[x] for x in KEY)],n)
              for n in (GDP,PRICE,"productive_formation","capital_close","central_debt","backlog_real_trn")}
              for r,_ in ledgers[m]))
    for a,b in (("Fiscal_BASE.csv","Fiscal_B103.csv"),("VAT_Trace.csv","VAT_Trace.csv"),
                ("Dependencies.json","Native_Dependencies.json"),("Schedule.json","Native_Schedule.json")):
        shutil.copyfile(roots["ON"]/a,out/b)
    verify=dict(max_off_absolute_error=maximum,off_column_count=len(METRICS)+2+len(SOLVER)-1+
                len(STOCK)+len(DECISION)+len(OUTCOME),matrix=matrix,max_sensitivity_price_change=price_max)
    (out/"Validation.json").write_text(json.dumps(verify,indent=2)+"\n")
    print(json.dumps(verify))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","native","out"):
        ap.add_argument("--"+name,type=Path,required=True)
    args=ap.parse_args()
    build(args.repo,args.native,args.out)
