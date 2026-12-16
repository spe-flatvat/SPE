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
    confirm(cap["ordinary_funding_cap"],min(cap["ordinary_finance"],max(0.,cap["preceding_operating_proxy"])),"fm cap")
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
        for v in ("b9","b101","b102"):
            for which in ("own_background","sq_background"):
                values=[r[f"{v}_{which}_gap"] for r in rows]
                out[f"{v}_{which}_cumulative_signed"]=sum(values)
                out[f"{v}_{which}_cumulative_losses"]=sum(max(0.,-x) for x in values)
            out[f"{v}_gdp_2055"]=rows[-1][f"{v}_{GDP}"]
            out[f"{v}_converged"]=rows[-1][f"{v}_converged"]
        yield out


def build(repo,folder,out):
    base=ix(pinned(repo,B101,DIR101+"/Annual_B10.csv"))
    base_cap=ix(pinned(repo,B101,DIR101+"/Capital_Labor_Productivity.csv"))
    keys=set(base)
    assert len(keys)==270 and len({k[:-1] for k in keys})==9
    old=ix([r for p in ("NEGATIVE_M05","BASE_1PCT")
            for r in pinned(repo,B9,f"{DIR9}/Annual_B9_C_{p}.csv")
            if tuple(r[f] for f in KEY) in keys])
    assert old.keys()==keys
    roots={m:folder/f"b102-native-{m}" for m in ("ON","OFF","NO_WEAKNESS","NO_EXPANSION")}
    sensitive={k for k in keys if k[1:3]==("NEGATIVE_M05","BACKGROUND")}
    native_rows={m:native(p,keys if m in ("ON","OFF") else sensitive) for m,p in roots.items()}
    assert len(sensitive)==90
    on,off=native_rows["ON"],native_rows["OFF"]
    maximum=0.
    for k,r in off.items():
        for n in (*METRICS,*SOLVER[1:]):
            a,b=f(r,n),f(base[k],n)
            close(a,b,(k,"OFF",n))
            if a is not None:
                maximum=max(maximum,abs(a-b))
        assert r["resolution_converged"]==base[k]["resolution_converged"],k
        for n in STOCK:
            a,b=f(r,"b5_b10_"+n),f(base_cap[k],n)
            close(a,b,(k,"OFF",n))
            maximum=max(maximum,abs(a-b))
    write(out/"Annual_OFF_Control.csv",(dict(zip(KEY,k))|{n:f(r,n) for n in METRICS+SOLVER[1:]}|
            {"converged":r["resolution_converged"]} for k,r in sorted(off.items())))
    vat=ix([r for r in pinned(repo,B101,DIR101+"/VAT_Trace.csv") if r["scenario"]=="BASE"])
    switch_rates=("standard_rate","food_rate","education_coverage","medical_coverage","land_asset_coverage",
                  "residential_rent_coverage","maximum_relief_rate")
    ledgers={}
    residuals={}
    core_rows=[]
    for mode,rows in native_rows.items():
        fiscal(roots[mode],rows.keys(),rows)
        ledger={}
        policy=ix([r for r in read(roots[mode]/"VAT_Trace.csv") if r["scenario"]=="BASE"])
        assert policy.keys()=={k for k in rows if k[3]=="F"}
        for k,r in policy.items():
            for n in switch_rates:
                close(f(r,n),f(vat[k],n),(mode,k,n))
        for k,r in sorted(rows.items()):
            convergence=r["resolution_converged"]=="True"
            if f(r,"convergence_work_residual") is not None and convergence:
                assert f(r,"convergence_work_residual")<f(r,"convergence_work_tolerance"),(mode,k)
                assert f(r,"funding_over_nominal_trn")<=1e-9,(mode,k)
            close(f(r,"b5_b7_base_deflator"),f(off[k],"b5_b7_base_deflator"),(mode,k,"unchanged reference price"))
            if k[3]=="N3":
                close(f(r,"policy_vat_standard_rate"),f(off[k],"policy_vat_standard_rate"),(mode,k,"fixed VAT diagnostic"))
            for fkey in ("direct_price_shock_pp","damage_tw_real_trn"):
                close(f(r,fkey),f(off[k],fkey),(mode,k,fkey))
            if mode!="OFF":
                ledger[k]=ledger_row(r,k,mode,rows)
        ledgers[mode]=ledger
        residuals[mode]=dict(rows=len(rows),series=len({k[:-1] for k in rows}),
            unconverged=[list(k) for k in sorted({k[:-1] for k,r in rows.items() if r["resolution_converged"]!="True"})],
            max_work_residual=max((f(r,"convergence_work_residual") or 0. for r in rows.values())),
            max_funding_over=max((f(r,"funding_over_nominal_trn") or 0. for r in rows.values())),
            max_iterations=max((f(r,"resolution_iterations") or 0. for r in rows.values())))
    comparisons=[]
    for k,r in sorted(on.items()):
        row=dict(zip(KEY,k))
        core_rows.append(row|{name:r[name] for name in (*METRICS,*SOLVER)}|{
                         "productive_formation":ledgers["ON"][k]["formation"],
                         "productive_unfilled":ledgers["ON"][k]["investment_unfilled"]})
        for v,table in (("b9",old),("b101",base),("b102",on)):
            values=table[k]
            for n in METRICS:
                row[f"{v}_{n}"]=f(values,n)
            for who,p in (("own",k[3]),("sq","SQ")):
                row[f"{v}_{who}_background_gap"]=f(values,GDP)-f(table[(*k[:2],"BACKGROUND",p,k[-1])],GDP)
            row[f"{v}_converged"]=values.get("resolution_converged",values.get("converged"))
        for n in METRICS:
            for v in ("b9","b101"):
                row[f"b102_minus_{v}_{n}"]=row["b102_"+n]-row[v+"_"+n]
        for n in ("capital_open","formation","depreciation","damage","repair","capital_close","labor",
                  "technology","policy_net_orders","investment_unfilled"):
            x,y=f(base_cap[k],n),ledgers["ON"][k][n]
            row.update({f"b101_{n}":x,f"b102_{n}":y,f"b102_minus_b101_{n}":y-x})
        comparisons.append(row)
    sens=[]
    for m in ("NO_WEAKNESS","NO_EXPANSION"):
        for k,r in sorted(ledgers[m].items()):
            base_row=ledgers["ON"][k]
            sens.append(r|{f"vs_on_{n}":r[n]-base_row[n] for n in
                           ("real_gdp_trn","capacity","formation","capital_close","labor","ordinary_authorized")})
    write(out/"Annual_B102.csv",core_rows)
    write(out/"Demand_Investment_Capital.csv",ledgers["ON"].values())
    write(out/"Comparison_B9_B101_B102.csv",comparisons)
    write(out/"Sensitivity.csv",sens)
    write(out/"Series_Summary.csv",summarize(comparisons))
    for a,b in (("Fiscal_BASE.csv","Fiscal_B102.csv"),("VAT_Trace.csv","VAT_Trace.csv"),
                ("Dependencies.json","Native_Dependencies.json"),("Schedule.json","Native_Schedule.json")):
        shutil.copyfile(roots["ON"]/a,out/b)
    validation=dict(max_off_absolute_error=maximum,off_metrics=len(METRICS)+len(SOLVER)-1+len(STOCK),
                    matrix=residuals)
    (out/"Validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    print(json.dumps(validation))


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


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","native","out"):
        ap.add_argument("--"+name,type=Path,required=True)
    args=ap.parse_args()
    build(args.repo,args.native,args.out)
