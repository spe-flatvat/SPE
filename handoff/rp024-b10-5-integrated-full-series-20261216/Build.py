"""Assemble B10-5 native outputs with fixed B9/B10 representative controls."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path

KEY = ("condition","path","risk_case","policy","year")
ROUTES = ("A_NEGATIVE_M05","C_NEGATIVE_M05","C_BASE_1PCT")
RISKS = ("BACKGROUND","TAIWAN","NANKAI","COMPOUND")
POLICIES = ("SQ","F","N3")
SCOPES = ("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")
EVENT = {"TAIWAN":2027,"NANKAI":2031,"COMPOUND":2031}
GDP = "real_gdp_trn"
PRICE = "implicit_gdp_deflator"
METRICS = (GDP,"nominal_gdp_trn","price_index","inflation_pct","household_real_resources",
           "consumption_real_trn","investment_real_trn","desired_real_trn","supply_potential_real_trn",
           "unmet_demand_real_trn","production_capital","production_investment","effective_labor",
           "tax_revenue_trn","social_contributions","gg_pb","central_interest_paid","central_debt",
           "central_debt_real","central_debt_pct","central_uncovered_need","ordinary_issuance",
           "supplemental_issue","supplemental_interest","resource_room_nominal_trn",
           "public_reconstruction_nominal_trn","work_units","backlog_real_trn")
RECOVERY = """need_work physical_limit workforce_limit_b8 materials_limit_b8 funding_limit_work
ordinary_funding_limit_work ordinary_room_nominal ordinary_room_unfloored room_frame background_need crisis_drag
non_recovery_need recovery_request_nominal supplemental_cap supplemental_stock backlog_open_real_trn
damage_tw_real_trn damage_na_real_trn repairs_real_trn imported_real_trn displaced_real_trn
reconstruction_net_demand_real_trn direct_core_multiplier direct_price_shock_pp
resolution_iterations convergence_work_residual supplemental_issue_residual funding_over_nominal_trn""".split()
CAPITAL = """capital_open capital_close formation depreciation repair damage capacity desired
ordinary_funding_cap technology labor labor_index disruption
available_orders delivery_ratio legacy_demand_core""".split()
PRICE_FIELDS = """base_deflator adjusted_deflator external_reference external_log_inflation inertia_log_inflation
demand_log_inflation idle_log_inflation cost_log_inflation productivity_log_inflation shock_log_inflation
log_inflation wage_reset_factor finance_price_factor contract_price consumption_price investment_price recovery_price""".split()


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def verify_basis(folder,digest,names):
    manifest=folder/"Manifest.csv"
    assert hashlib.sha256(manifest.read_bytes()).hexdigest()==digest,manifest
    receipts={r["path"]:r for r in read(manifest)}
    for name in names:
        data=(folder/name).read_bytes()
        r=receipts[name]
        assert len(data)==int(r["bytes"]) and hashlib.sha256(data).hexdigest()==r["sha256"],name


def write(path, records):
    records = list(records)
    if not records:
        raise ValueError(f"Missing rows: {path}")
    columns = list(dict.fromkeys(n for r in records for n in r))
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,columns,lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def key(r):
    return tuple(r[n] for n in KEY)


def number(r,n):
    v=r.get(n)
    return float(v) if v not in (None,"","N/A") else None


def value(r,n):
    return number(r,n) or 0.


def close(a,b,label,tol=2e-7):
    if abs(a-b)>tol:
        raise ValueError((label,a,b))


def groups(records):
    out=defaultdict(list)
    for r in records:
        out[key(r)[:-1]].append(r)
    return {k:sorted(v,key=lambda r:r["year"]) for k,v in out.items()}


def native(root,scenario):
    a={key(r):r for r in read(root/f"Annual_{scenario}.csv") if r["scenario"]==scenario}
    f={(*key(r),r["scope"]):r for r in read(root/f"Fiscal_{scenario}.csv") if r["scenario"]==scenario}
    return a,f


def collect(args,route,mode):
    fixed, fixed_fiscal = native(args.representative/mode,"BASE")
    fresh, fresh_fiscal = native(args.runs/f"{route}_{mode}","BASE")
    family,path=route.split("_",1)
    fixed={k:r for k,r in fixed.items() if k[:2]==(family,path)}
    asc={**fixed,**fresh}
    fiscal={**fixed_fiscal,**fresh_fiscal}
    tags={k:("B104_REUSED" if k in fixed else "B105_NATIVE") for k in asc}
    if family=="A" and mode=="ON":
        fa,ff=native(args.runs/f"{route}_OFF","BASE")
        for k,r in fa.items():
            if k[2]=="BACKGROUND":
                asc[k]=r
                tags[k]="B105_OFF_BACKGROUND_REUSED"
                for scope in SCOPES:
                    fiscal[(*k,scope)]=ff[(*k,scope)]
    assert not (fixed.keys() & fresh.keys())
    expected={(family,path,r,p,str(y)) for r in RISKS for p in POLICIES for y in range(2026,2056)}
    if asc.keys()!=expected:
        raise ValueError((route,mode,len(asc),sorted(expected-asc.keys())[:5],sorted(asc.keys()-expected)[:5]))
    return asc,{k:r for k,r in fiscal.items() if k[:-1] in expected},tags


def transform(r,f,mode,source):
    row={k:r[k] for k in KEY}
    row.update({n:number(r,n) for n in METRICS})
    price=number(r,PRICE)
    row.update(mode=mode,source=source,**{PRICE:price},price_index=price/(600/580)*100,
               inflation_pct=math.expm1(value(r,"b5_b7_log_inflation"))*100 if r["year"]!="2026" else None,
               household_real_resources=value(r,"household_resource_nominal_trn")/price,
               production_capital=number(r,"b5_b10_capital_close"),
               production_investment=number(r,"b5_b10_formation"),
               effective_labor=number(r,"b5_effective_labor"),
               central_debt_real=value(r,"central_debt")/price,
               central_debt_pct=100*value(r,"central_debt")/value(r,"nominal_gdp_trn"),
               central_uncovered_real=value(r,"central_uncovered_need")/price,
               actual_debt=None, cpi=None,
               ordinary_issuance=number(f,"ordinary_issuance"),
               supplemental_issue=value(f,"supplemental_issue"),
               supplemental_interest=value(f,"supplemental_interest"),
               converged=r["resolution_converged"]=="True", vat_standard_rate=r.get("policy_vat_standard_rate"))
    return row


def validate(k,r,a,f,all_a,full_f,mode):
    g=lambda n:value(r,n)
    c=lambda n:value(f["CENTRAL"],n)
    q=lambda n:value(a,n)
    price=q(PRICE)
    check=lambda x,y,label:close(x,y,(mode,k,label))
    check(q(GDP)*price,q("nominal_gdp_trn"),"nominal")
    check(q(GDP),min(q("desired_real_trn"),q("supply_potential_real_trn")),"supply")
    if int(k[-1])==2026:
        check(q(GDP),580.,"anchor real")
        check(q("nominal_gdp_trn"),600.,"anchor nominal")
    else:
        previous=(*k[:-1],str(int(k[-1])-1))
        check(g("b5_b10_capital_open"),value(all_a[previous],"b5_b10_capital_close"),"productive capital lag")
        check(math.log(price/value(all_a[previous],PRICE)),g("b5_b7_log_inflation"),"price once")
        for scope in SCOPES:
            check(value(f[scope],"debt_open"),value(full_f[(*previous,scope)],"debt_close"),"debt lag")
    check(g("b5_b10_capital_close"),g("b5_b10_capital_open")-g("b5_b10_depreciation")-g("b5_b10_damage")
          -g("b5_b102_extra_disposal")+g("b5_b10_formation")+g("b5_b10_repair"),"productive capital")
    check(g("b5_b10_repair"),g("repairs_real_trn"),"repair once")
    check(g("b5_b10_capacity"),580*g("b5_b10_technology")*g("b5_b10_disruption")*
          ((g("b5_b10_capital_open")-g("b5_b10_damage"))/1740)**.35*g("b5_b10_labor_index")**.65,"capacity")
    check(g("b5_b7_log_inflation"),sum(g(f"b5_b7_{n}_log_inflation") for n in
          ("external","inertia","demand","idle","cost","productivity","shock")),"price decomposition")
    check(g("b5_b7_external_reference"),.02,"price reference")
    check(g("b5_b7_shock_pp")*100,g("direct_price_shock_pp"),"crisis price input")
    check(g("backlog_open_real_trn")+g("damage_tw_real_trn")+g("damage_na_real_trn")-g("repairs_real_trn"),
          g("backlog_real_trn"),"damage and repair")
    check(c("debt_close"),g("central_debt"),"central debt")
    check(c("supplemental_close"),c("supplemental_open")+c("supplemental_issue"),"extra principal")
    check(c("supplemental_open")*c("effective_interest_rate"),c("supplemental_interest"),"extra interest")
    check(c("ordinary_issuance")+c("supplemental_issue"),c("net_issuance"),"issue split")
    if c("ordinary_issuance")>c("frame_cap_nominal")+2e-7:
        raise ValueError((mode,k,"ordinary issuance cap"))
    for scope,item in f.items():
        v=lambda n:value(item,n)
        check(v("pb"),v("primary_revenue")-v("primary_expenditure"),scope+" PB")
        check(v("assets_close"),v("assets_open")+v("asset_acquisition")-v("asset_drawdown"),scope+" assets")
        check(v("debt_close"),v("debt_open")+v("net_financing"),scope+" debt")
        check(v("unallocated_cash"),v("balance")+v("net_financing")+v("asset_drawdown")-v("asset_acquisition"),scope+" cash")
    for col in ("balance","debt_close","net_issuance","interest_paid","supplemental_issue"):
        check(value(f[SCOPES[-1]],col),sum(value(f[s],col) for s in SCOPES[:3]),"government "+col)
    if k[2]!="BACKGROUND":
        check(g("work_units"),min(g("need_work"),g("physical_limit"),g("funding_limit_work")),"work ceiling")
        check(g("physical_limit"),min(g("workforce_limit_b8"),g("materials_limit_b8")),"material labor")
        check(g("repairs_real_trn"),.85*g("work_units"),"repair coefficient")
        check(g("public_reconstruction_nominal_trn"),.6*g("work_units")*price,"procurement price")

        if a["converged"]:
            check(c("supplemental_issue"),max(0.,g("public_reconstruction_nominal_trn")-g("ordinary_room_nominal")),"funding use")
            assert g("convergence_work_residual")<1e-9 and g("supplemental_issue_residual")<1e-9,(mode,k)
    if mode=="OFF" or k[2]=="BACKGROUND" or int(k[-1])<2028:
        check(c("supplemental_issue"),0.,"no issue")
    assert 0<=c("supplemental_issue")<=4+2e-7 and 0<=c("supplemental_close")<=40+2e-7,(mode,k)


def old_rows(args,route):
    old={}
    for r in read(args.b9/f"Annual_B9_{route}.csv"):
        b={n:r[n] for n in KEY}
        b.update({n:number(r,n) for n in METRICS})
        b.update(mode="B9",converged=r["converged"]=="True",
                 central_debt_real=value(r,"central_debt")/value(r,PRICE),
                 central_debt_pct=100*value(r,"central_debt")/value(r,"nominal_gdp_trn"),
                 ordinary_issuance=number(r,"central_net_issuance"))
        old[key(b)]=b
    return old


def first_three(rows,predicate):
    return next((r["year"] for i,r in enumerate(rows)
                 if len(rows[i:i+3])==3 and all(predicate(q) for q in rows[i:i+3])),None)


def compare(record,worlds):
    out=record.copy()
    k=key(record)
    mode=record["mode"]
    cur=worlds[mode]
    own=cur[(*k[:2],"BACKGROUND",k[3],k[4])]
    sq=cur[(*k[:2],"BACKGROUND","SQ",k[4])]
    old=worlds["B9"][k]
    off=worlds["OFF"][k]
    for n in METRICS:
        a=record[n]
        if a is None:
            continue
        for label,ref in (("own_bg",own),("sq_bg",sq),("b9",old),("off",off)):
            if ref.get(n) is not None:
                out[n+"_vs_"+label]=a-ref[n]
    out["gdp_bg_level_vs_sq"]=own[GDP]-sq[GDP]
    out["gdp_bg_level_vs_b9"]=own[GDP]-worlds["B9"][(*k[:2],"BACKGROUND",k[3],k[4])][GDP]
    out["gdp_crisis_gap_change_vs_b9"]=out[GDP+"_vs_b9"]-out["gdp_bg_level_vs_b9"]
    close(out[GDP+"_vs_sq_bg"],out[GDP+"_vs_own_bg"]+out["gdp_bg_level_vs_sq"],(mode,k,"benchmark split"))
    out["gdp_recovery_ratio"]=record[GDP]/own[GDP]
    out["hh_recovery_ratio"]=record["household_real_resources"]/own["household_real_resources"]
    out["fiscal_recovery_pb_ratio"]=(record["gg_pb"]-own["gg_pb"])/own["nominal_gdp_trn"]
    out["gap_improves_with_lower_background"] = bool(
        k[2] != "BACKGROUND" and out["gdp_crisis_gap_change_vs_b9"] > 0 and out["gdp_bg_level_vs_b9"] < 0)
    out["apparent_improvement"] = out["gap_improves_with_lower_background"] and out[GDP+"_vs_b9"] <= 0
    return out


def summary(mode,block):
    end=block[-1]
    risk=end["risk_case"]
    after=[r for r in block if risk in EVENT and int(r["year"])>EVENT[risk]]
    overall=lambda key:sum(value(r,key) for r in block)
    return dict({k:end[k] for k in KEY[:-1]},mode=mode,converged=all(r["converged"] for r in block),
        gdp2055=end[GDP],gdp2055_vs_b9=end[GDP+"_vs_b9"],gdp2055_vs_off=end[GDP+"_vs_off"],
        signed_own_bg=overall(GDP+"_vs_own_bg") if after else None,
        loss_only=sum(max(0,-r[GDP+"_vs_own_bg"]) for r in block) if after else None,
        signed_sq_bg=overall(GDP+"_vs_sq_bg"),
        signed_bg_level_vs_sq=overall("gdp_bg_level_vs_sq"),
        signed_level_vs_b9=overall(GDP+"_vs_b9"),
        signed_bg_level_vs_b9=overall("gdp_bg_level_vs_b9"),
        signed_crisis_gap_change_vs_b9=overall("gdp_crisis_gap_change_vs_b9"),
        cumulative_tax_vs_off=overall("tax_revenue_trn_vs_off"),
        cumulative_issuance=overall("supplemental_issue"),cumulative_interest=overall("supplemental_interest"),
        apparent_improvement_years=sum(r["apparent_improvement"] for r in block),
        gap_improves_with_lower_background_years=sum(r["gap_improves_with_lower_background"] for r in block),
        physical_clear_year=next((r["year"] for r in after if r["backlog_real_trn"]<1e-9),None),
        gdp_recovery_year=first_three(after,lambda r:r["gdp_recovery_ratio"]>=.99),
        household_recovery_year=first_three(after,lambda r:r["hh_recovery_ratio"]>=.99),
        fiscal_recovery_year=first_three(after,lambda r:r["central_uncovered_need_vs_own_bg"]<=.01
                                        and r["fiscal_recovery_pb_ratio"]>=-.01),
        backlog2055=end["backlog_real_trn"],uncovered2055=end["central_uncovered_need"],
        debt2055=end["central_debt"],debt_pct2055=end["central_debt_pct"])


def main(args):
    verify_basis(args.b9,"c7529c4a8bf70c4a589ab8dfc6a7bfe71c731f6a920a6fe640bc4762a8dd24df",
                 ["Comparison.html",*(f"Annual_B9_{route}.csv" for route in ROUTES)])
    verify_basis(args.b104,"ad136819e9f5aaaab14a60c32649cc8e62c87aaddaf830886db7653a98bc0bf9",
                 ["Annual_B104.csv","Annual_Controls_Sensitivity.csv","Series_Summary.csv","Price_Comparison.csv"])
    out=args.output
    out.mkdir(exist_ok=True,parents=True)
    summaries,convergence=[],[]
    counts=defaultdict(int)
    representative_delta=0.
    representative_cells=0
    compatibility=[]
    controls={m:{key(r):r for r in read(args.b104/n) if r["mode"]==m}
              for m,n in (("ON","Annual_B104.csv"),("OFF","Annual_Controls_Sensitivity.csv"))}
    for route in args.routes:
        old=old_rows(args,route)
        worlds={"B9":old}
        native_index={}
        for m in ("OFF","ON"):
            native_rows,fiscal,tags=collect(args,route,m)
            worlds[m]={}
            native_index[m]=native_rows
            ledger,capital,prices,funds=[],[],[],[]
            for k,r in sorted(native_rows.items()):
                f={scope:fiscal[(*k,scope)] for scope in SCOPES}
                a=transform(r,f["CENTRAL"],m,tags[k])
                worlds[m][k]=a
                validate(k,r,a,f,native_rows,fiscal,m)
                if k in controls[m]:
                    for n,v in a.items():
                        fixed=number(controls[m][k],n) if type(v) in (float,int) else None
                        if fixed is not None:
                            representative_cells+=1
                            representative_delta=max(representative_delta,abs(v-fixed))
                            close(v,fixed,(m,k,n,"representative"))
                counts[(m,tags[k])]+=1
                if k[0]=="A":
                    compatibility.append(dict({n:r[n] for n in KEY},mode=m,
                        inherited_real_core=number(r,"b5_b10_legacy_demand_core"),
                        new_supply_capacity=number(r,"b5_b10_capacity"),
                        inherited_core_price=number(r,"b5_b7_base_deflator"),
                        effective_price=number(r,PRICE),
                        technology=number(r,"b5_b10_technology"),
                        applied_direct_disruption=number(r,"b5_b10_disruption")))
                for n in ("direct_core_multiplier","direct_price_shock_pp"):
                    close(value(r,n),value_from_old(args,route,k,n),(m,k,n,"fixed shock"),1e-6)
                for scope in SCOPES:
                    ledger.append(dict({n:r[n] for n in KEY},mode=m,**{n:v for n,v in f[scope].items()
                                      if n not in (*KEY,"scenario")}))
                capital.append(dict({n:r[n] for n in KEY},mode=m,**{n:number(r,"b5_b10_"+n) for n in CAPITAL}))
                prices.append(dict({n:r[n] for n in KEY},mode=m,**{n:number(r,"b5_b7_"+n) for n in PRICE_FIELDS}))
                funds.append(dict({n:r[n] for n in KEY},mode=m,
                                  **{n:number(r,n) for n in RECOVERY},
                                  physical_public_budget_nominal=(min(value(r,"need_work"),value(r,"physical_limit"))*
                                                                  1.2*.5*value(r,PRICE)),
                                  **{n:a[n] for n in ("work_units","backlog_real_trn","supplemental_issue",
                                     "resource_room_nominal_trn","public_reconstruction_nominal_trn")}))
            write(out/f"Fiscal_{route}_{m}.csv",ledger)
            for name,data in (("Capital",capital),("Price",prices),("Recovery",funds)):
                write(out/f"{name}_{route}_{m}.csv",data)
        for k,a in worlds["OFF"].items():
            b=worlds["ON"][k]
            if k[2]=="BACKGROUND":
                for n in METRICS:
                    if a[n] is not None:
                        close(a[n],b[n],(k,n,"same background"))
            if k[3]=="N3":
                close(value(a,"vat_standard_rate"),value(b,"vat_standard_rate"),(k,"N3 rate"))
        assert len(old)==1080//3
        for mode in ("OFF","ON","B9"):
            rows=[compare(r,worlds) for r in worlds[mode].values()]
            write(out/f"Annual_{route}_{mode}.csv",rows)
            for k,block in groups(rows).items():
                summaries.append(summary(mode,block))
                fields=("resolution_iterations","convergence_work_residual","supplemental_issue_residual","funding_over_nominal_trn")
                samples=[native_index[mode][key(r)] for r in block] if mode in native_index else []
                convergence.append(dict(zip(KEY,k),mode=mode,converged=all(r["converged"] for r in block),
                    **{f"max_{n}":max((value(r,n) for r in samples),default=None) for n in fields}))
    if compatibility:
        write(out/"A_Compatibility.csv",compatibility)
    write(out/"Series_Summary.csv",summaries)
    write(out/"Convergence.csv",convergence)
    (out/"Validation.json").write_text(json.dumps(dict(
        row_provenance={f"{m}:{s}":n for (m,s),n in counts.items()},
        representative_cells=representative_cells,representative_max_absolute_difference=representative_delta,
        unconverged=[r for r in convergence if not r["converged"]]),ensure_ascii=False,indent=2)+"\n")


_OLD={}
def value_from_old(args,route,k,n):
    if route not in _OLD:
        _OLD[route]={key(r):r for r in read(args.b9/f"Annual_B9_{route}.csv")}
    return value(_OLD[route][k],n)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("runs","representative","b9","b104","output"):
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--routes",choices=ROUTES,nargs="+",default=ROUTES)
    main(parser.parse_args())
