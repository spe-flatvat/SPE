"""Verify B5 native output and produce the three-model comparison."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re

from Run import blob
from Income import CONTRIBUTIONS_2026, DEFLATOR_2026

B4 = "b9c91d3b354b12be2add6edb8fc0ccda21839a04"
B4_DIR = "handoff/rp024-b4-social-security-transmission-20261215"
REQUEST = "290d24f31db98d05bc12ff22f4b99a341afd5fdb"
KEY = ("condition","path","risk_case","policy","year")
GDP = "real_gdp_trn"
METRICS = (
    GDP,"nominal_gdp_trn","implicit_gdp_deflator","consumption_real_trn","investment_real_trn",
    "household_resource_nominal_trn","nominal_wage_proxy_man","real_wage_proxy_man",
    "desired_real_trn","supply_potential_real_trn","unmet_demand_real_trn",
    "tax_revenue_trn","social_contributions","gg_pb","central_debt","central_uncovered_need",
    "backlog_real_trn","public_reconstruction_nominal_trn","reconstruction_net_demand_real_trn",
)
ROUTES = (("NEGATIVE_M05","BACKGROUND"),("NEGATIVE_M05","COMPOUND"),("BASE_1PCT","BACKGROUND"))
POLICIES = ("SQ","F","N3")
YEARS = tuple(map(str, range(2026,2056)))


def key(r):
    return tuple(r[k] for k in KEY)


def csv_read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, records):
    with path.open("w",newline="") as stream:
        w=csv.DictWriter(stream,list(records[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def number(row, field):
    value=row.get(field)
    return None if value in ("","N/A",None) else float(value)


def near(left, right, reason, tolerance=1e-7):
    if not math.isclose(left,right,rel_tol=0.,abs_tol=tolerance):
        raise ValueError((reason,left,right))


def native(root, routes=ROUTES):
    rows=csv_read(root/"Annual_BASE.csv")
    expected={("C",path,risk,policy,y) for path,risk in routes for policy in POLICIES for y in YEARS}
    if len(rows)!=len(expected) or {key(r) for r in rows}!=expected:
        raise ValueError(("native series coverage",root))
    return {key(r):r for r in rows}


def quintiles(root):
    sums=defaultdict(lambda:[0.,0.])
    for file in sorted(root.glob("Cells_BASE_*.csv")):
        for r in csv_read(file):
            pair=sums[key(r),int(r["quintile"])]
            pair[0]+=float(r["disposable_cash_proxy_trn"])
            pair[1]+=float(r["households"])
    assert len(sums)==270*5
    return {k:amount*1e12/count for k,(amount,count) in sums.items()}


def manifest(out):
    records=[]
    for path in sorted(out.iterdir()):
        if path.is_file() and path.name!="Manifest.csv":
            data=path.read_bytes()
            records.append(dict(path=path.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    write(out/"Manifest.csv",records)


def assemble(args):
    control=native(args.off)
    on=native(args.on)
    q_on=quintiles(args.on)
    q_off=quintiles(args.off)
    b4_data=blob(args.repo,B4,f"{B4_DIR}/Annual_Comparison.csv").decode()
    b4={key(r):r for r in csv.DictReader(b4_data.splitlines())}
    assert on.keys()==b4.keys()
    prior_validation=json.loads(blob(args.repo,B4,f"{B4_DIR}/Validation.json"))
    fiscal=csv_read(args.on/"Fiscal_BASE.csv")
    assert len(fiscal)==len({(*key(r),r["scope"]) for r in fiscal})==1080
    for r in fiscal:
        near(float(r["pb"]),float(r["primary_revenue"])-float(r["primary_expenditure"]),("PB",key(r)))
        near(float(r["debt_close"]),float(r["debt_open"])+float(r["net_financing"]),("debt",key(r)))
    checks={}
    annual,ledger,nonconvergence=[],[],[]
    for k,row in sorted(on.items()):
        prior,off=b4[k],control[k]
        ref=dict(zip(KEY,k))
        converged=row["resolution_converged"]=="True"
        if not converged:
            nonconvergence.append(dict(ref,iterations=row["resolution_iterations"],funding_over=row["funding_over_nominal_trn"]))
        assert off["resolution_converged"]==prior["b4_converged"]
        result=dict(ref,b3_converged=prior["b3_converged"]=="True",b4_converged=prior["b4_converged"]=="True",
                    b5_converged=converged,b5_iterations=row["resolution_iterations"],
                    b5_funding_over=row["funding_over_nominal_trn"])
        for field in METRICS:
            a,c=number(prior,"b4_"+field),number(off,field)
            if a is not None:
                near(a,c,("B4 OFF replay",k,field))
                checks[field]=max(checks.get(field,0.),abs(a-c))
            value=number(row,("b5_" if field in ("nominal_wage_proxy_man","real_wage_proxy_man") else "")+field)
            if k[-1]=="2026" and c is not None and value is not None:
                near(c,value,("2026 anchor",k,field))
            result.update({f"b3_{field}":number(prior,"b3_"+field),f"b4_{field}":c,f"b5_{field}":value,
                           f"delta_{field}":value-c if value is not None and c is not None else None})
        bg=(*k[:2],"BACKGROUND",*k[3:])
        result.update(b3_crisis_delta=float(prior["b3_crisis_delta"]),
                      b4_crisis_delta=float(prior["b4_crisis_delta"]),
                      b5_crisis_delta=float(row[GDP])-float(on[bg][GDP]))
        for q in range(1,6):
            field=f"b4_q{q}_cash_proxy"
            near(number(prior,field),q_off[k,q],("B4 quintile replay",k,q),1e-4)
            result.update({field:q_off[k,q],f"b5_q{q}_cash_proxy":q_on[k,q]})
        result.update(b5_effective_labor=number(row,"b5_effective_labor"),
                      b5_wage_bill=number(row,"b5_wage_bill"),
                      b5_household_contribution=number(row,"b5_household_contribution"),
                      b5_employer_contribution=number(row,"b5_employer_contribution"))
        result.update(employment_persons=None, direct_employment_effect=None, quintile_direct_consumption=None)
        cap,desired=(float(row[x]) for x in ("supply_potential_real_trn","desired_real_trn"))
        near(float(row[GDP]),min(cap,desired),("supply cap",k))
        near(float(row["unmet_demand_real_trn"]),max(0.,desired-cap),("unmet",k))
        for field in (GDP,"nominal_gdp_trn","consumption_real_trn","investment_real_trn",
                      "social_contributions","central_uncovered_need","backlog_real_trn"):
            assert float(row[field])>=-1e-8,(k,field)
        state={name[3:]:number(row,name) for name in row if name.startswith("b5_") and name!="b5_dynamic_contributions"}
        state.update(gfs_social_contributions=float(row["social_contributions"]),
                     household_disposable_resource=float(row["household_resource_nominal_trn"]),
                     employment_persons=None, household_contribution_per_employee=None,
                     employer_contribution_per_employee=None, quintile_contribution_rate=None)
        gross=state["book_common_contribution"]
        households=state["household_contribution"]
        employers=state["employer_contribution"]
        state.update(household_rate=households/state["gross_resource"],employer_rate=employers/state["wage_bill"],
                     household_per_effective_unit=households*1e12/state["effective_labor"],
                     employer_per_effective_unit=employers*1e12/state["effective_labor"],
                     booked_policy_contribution_delta=state["gfs_social_contributions"]-gross)
        near(households+employers+state["imputed_contribution"],gross,("contribution split",k))
        near(gross,state["contribution_rate"]*state["wage_bill"],("contribution base",k))
        near(state["cash_adjustment"],(state["pension_real_delta"]-state["household_contribution_real_delta"])
             *state["native_core_deflator"],("disposable resource counterpart",k))
        near(state["care_services"],.8*state["care_real_delta"]*state["native_core_deflator"],("care",k))
        near(state["employer_orders"],-.1*state["employer_contribution_real_delta"]*state["native_core_deflator"],("employer",k))
        if k[-1]=="2026":
            near(gross,CONTRIBUTIONS_2026,("2026 contribution",k))
            near(state["wage_resource_adjustment"],0.,("2026 wage",k))
        if k[3]=="SQ":
            near(state["gfs_social_contributions"],gross,("SQ fiscal receipt counterpart",k))
        ledger.append(dict(ref,**state))
        annual.append(result)
    groups=[]
    for group in sorted({key(r)[:-1] for r in annual}):
        selected=[r for r in annual if key(r)[:-1]==group]
        end=selected[-1]
        groups.append({**dict(zip(KEY[:-1],group)),
            **{f"{m}_{f}_2055":end[f"{m}_{f}"] for m in ("b3","b4","b5") for f in (GDP,"nominal_gdp_trn")},
            **{f"{m}_crisis_cumulative":sum(r[f"{m}_crisis_delta"] for r in selected) for m in ("b3","b4","b5")},
            "b5_converged":end["b5_converged"],
            "b5_recovery_year":next((r["year"] for r in selected if group[2]=="COMPOUND" and r["year"]>="2031"
                                    and r["b5_backlog_real_trn"]<1e-9),None)})
    stages=[]
    wage,alpha=(native(p,ROUTES[:1]) for p in (args.wage,args.alpha))
    for k in sorted(wage):
        a,b,c,d=(float(r[k][GDP]) for r in (control,wage,on,alpha))
        if k[-1]=="2026":
            for x in (b,c,d):
                near(a,x,("stage 2026",k))
        stages.append(dict(zip(KEY,k),b4=a,b5_wage=b,b5_on=c,b5_alpha1=d,
                           b5_on_wage_bill=number(on[k],"b5_wage_bill"),
                           b5_alpha1_wage_bill=number(alpha[k],"b5_wage_bill"),
                           b5_on_gfs_contributions=number(on[k],"social_contributions"),
                           b5_alpha1_gfs_contributions=number(alpha[k],"social_contributions"),
                           wage_step=b-a,contribution_step=c-b,alpha1_minus_alpha05=d-c,
                           b5_wage_converged=wage[k]["resolution_converged"],
                           b5_alpha1_converged=alpha[k]["resolution_converged"]))
    for name,d in (("Annual_Comparison",annual),("Income_Ledger",ledger),("Summary",groups),
                   ("Sensitivity",stages),("Fiscal_B5",fiscal)):
        write(args.out/(name+".csv"),d)
    validation=dict(native_on_rows=len(on),native_off_rows=len(control),fiscal_rows=len(fiscal),
                    wage_stage_rows=len(wage),alpha1_rows=len(alpha),b4_off_max_abs=checks,nonconvergence=nonconvergence,
                    b3_preserved_nonconvergence=prior_validation["b3_preserved_nonconverged_series"],
                    native_checks=json.loads((args.on/"Validation.json").read_text()))
    (args.out/"Validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    return annual


def ui(repo,out,records):
    html=blob(repo,B4,f"{B4_DIR}/Comparison.html").decode()
    data={m:[[ *key(r)[:4],int(r["year"]),r[m+"_converged"],r[m+"_"+GDP],r[m+"_nominal_gdp_trn"],
               r[m+"_"+GDP]-r["b4_"+GDP],r[m+"_crisis_delta"]] for r in records] for m in ("b3","b4","b5")}
    html=re.sub(r'^<script>const SPE_ROWS=.*?</script>$',
                lambda _:f'<script>const SPE_ROWS={json.dumps(data,allow_nan=False,separators=(",",":"))};</script>',
                html,flags=re.M)
    html=html.replace('B3／B4 社会保障接続の試験比較','B3／B4／B5 家計所得・賃金・社会保障の試験比較')
    html=html.replace('B3とB4を重ねる','B3・B4・B5を重ねる').replace(
        '<option value="b4">B4 ON</option>','<option value="b4">B4 ON</option><option value="b5">B5 ON</option>')
    html=html.replace('["b3","b4"]','["b3","b4","b5"]').replace('B4−B3 実質GDP','B4基準の実質GDP差')
    html=html.replace('B3は破線、B4は実線。','B3は短い破線、B4は長い破線、B5は実線。')
    html=html.replace('dashes[id]=v==="b3"?[5,4]:[];','dashes[id]={b3:[3,4],b4:[10,5],b5:[]}[v];')
    html=html.replace('span.className=p.endsWith("-b3")?"b3":"b4";','span.className=p.split("-")[1];')
    html=html.replace('.legend .b4::before{border-top-style:solid}', '.legend .b4::before{border-top-style:dashed}')
    html=html.replace('B4は2026年からの実質変化を接続した試験です。雇主負担の投資反応は未較正です。',
        'B5は賃金総額と拠出を系列別に計算する試験です。2026年有効率を固定し、雇主負担の投資反応は未較正です。')
    html=html.replace('a647d1b06fbdbed5b6b119ed6a096f0f6c5db4d1',REQUEST)
    (out/"Comparison.html").write_text(html)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for p in ("repo","out","off","on","wage","alpha"):
        parser.add_argument("--"+p,required=True,type=Path)
    args=parser.parse_args()
    annual=assemble(args)
    ui(args.repo,args.out,annual)
    manifest(args.out)
