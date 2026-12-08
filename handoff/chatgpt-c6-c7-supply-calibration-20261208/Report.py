"""Audit and aggregate C6/C7 scenario outputs without altering fixed C5."""
import csv
from html import escape
import io
import json
import math
import subprocess

from Supply import scenarios, risk_kind

KEY=("condition","path","risk_case","mode","policy","year")
PARTS=("supply_side_core","supply_absorbed","demand_C","demand_I","demand_other")
METRICS=("real_gdp_trn","nominal_gdp_trn","consumption_real_trn","investment_real_trn",
         "tax_revenue_trn","pb","conditional_debt","conditional_net_interest","central_conditional_refunding")


def write(path,rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def near(a,b,label):
    if not math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-11):
        raise ValueError((label,a,b))


def publish(repo,out,cfg,annual,bridge,audits):
    dest=out/"deliver"
    expected=(len(cfg["main"])*len(cfg["conditions"])*len(cfg["paths"])+len(cfg["sensitivity"]))*90
    if annual.keys()!=bridge.keys() or len(annual)!=expected:
        raise ValueError(("annual/C5 coverage",len(annual),len(bridge),expected))
    spec=scenarios()
    inputs=spec["main"]|spec["representative"]
    source_rows={}
    peak_h=dict(SQ=0.,F=0.,N3=0.)
    fixed_count=0
    fixed_max=0.
    history={}
    summary=[]
    slices={}
    bridges={}

    def compare_reference(k,row):
        c,p,case,mode,policy,y=k
        if case not in ("NONE","BACKGROUND","COMPOUND"):
            return
        cache=c,case
        if cache not in history:
            if case=="NONE":
                pin="e6419dff732f978af58eb4f2573fecd13c6c075b"
                folder="handoff/chatgpt-compound-risk-addon-20261206/"
                name=f"Annual_NONE_{c}.csv"
            else:
                pin="5fa8272deacc7adc14b9229e66a8e55cc3ec73d5"
                folder="handoff/chatgpt-capital-recovery-addon-20261207/"
                name=f"Capital_Annual_{case}_{c}.csv"
            data=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",pin+":"+folder+name]).decode()
            history[cache]={(r["path"],r["policy"],int(r["year"])):r for r in csv.DictReader(io.StringIO(data))}
        old=history[cache][p,policy,y]
        nonlocal fixed_count,fixed_max
        for field in (*METRICS,"supply_potential_real_trn","unmet_demand_real_trn"):
            a,b=float(row[field]),float(old[field])
            near(a,b,"fixed baseline "+field)
            fixed_max=max(fixed_max,abs(a-b))
        fixed_count+=1

    for k,row in annual.items():
        c,p,case,mode,policy,y=k
        d=bridge[k]
        par=spec["fixed"]|inputs[case]
        cache=c,p,case
        if cache not in source_rows:
            traces=out/case/"traces/COMMON_05"/f"{c}_{p}"
            def read(p):
                return json.loads(p.read_bytes())
            s,t,n=read(traces/"common_n3.json")
            f=read(traces/"f/F_Runtime_Trace.json")
            for field,v in par.items():
                near(float(f["parameters"][field]),v,"actual F parameter "+field)
            source_rows[cache]=(s,t,n,f["years"],read(out/case/f"{c}_{p}.json"))
        s,t,n,f,options=source_rows[cache]
        idx=y-2026
        sq,parity,n3,ft=s[idx],t[idx],n[idx],f[idx]
        core={"SQ":sq["coreY"],"F":ft["coreY"],"N3":parity["coreY"]}[policy]
        supply={"SQ":sq["supply"],"F":ft["supply"],"N3":n3["supply_real_trn"]}[policy]
        hs={"SQ":sq["macro_row"]["human_capital_previous_real"],"F":ft["Hprev"],
            "N3":parity["macro_row"]["human_capital_previous_real"]}[policy]
        peak_h[policy]=max(peak_h[policy],abs(hs))
        for srow in (sq,parity):
            for field in ("capital_yield","capacity_absorption"):
                near(float(srow["macro_row"]["parity_"+field]),par[field],"actual SQ/parity "+field)
        near(float(d["real_gdp_trn"]),row["real_gdp_trn"],"C5-to-fiscal GDP")
        near(min(float(d["potential"]),float(d["desired"])),row["real_gdp_trn"],"supply cap")
        near(max(0.,float(d["desired"])-float(d["potential"])),float(d["unmet"]),"unmet demand")
        near(sum(float(d[f]) for f in PARTS),float(d["total_vs_SQ"]),"C5")
        near(par["capacity_absorption"]*(supply-sq["supply"]),float(d["supply_absorbed"]),"C5 absorption")
        row.update(risk_case=risk_kind(case),scenario=case,**par,
                   core_supply_real_trn=core,extra_supply_real_trn=supply,
                   absorbed_supply_real_trn=supply*par["capacity_absorption"],
                   education_stock_h=hs,supply_potential_real_trn=float(d["potential"]),
                   desired_real_trn=float(d["desired"]),unmet_demand_real_trn=float(d["unmet"]),
                   binding=int(d["binding"]),implicit_gdp_deflator=row["nominal_gdp_trn"]/row["real_gdp_trn"],
                   reconstruction_public_nominal_trn=(options["capital"][idx]["public_reconstruction_real_trn"]
                       *row["nominal_gdp_trn"]/row["real_gdp_trn"]) if "capital" in options else 0.)
        compare_reference(k,row)
        if any(isinstance(v,float) and not math.isfinite(v) for v in row.values()):
            raise ValueError(("nonfinite annual",k))

    for k,row in annual.items():
        c,p,case,mode,policy,y=k
        d=bridge[k]
        base=risk_kind(case)
        ref=(c,p,base,mode,policy,y)
        sq_delta=annual[c,p,case,mode,"SQ",y]["real_gdp_trn"]-annual[c,p,base,mode,"SQ",y]["real_gdp_trn"]
        old=annual[ref]
        old_d=bridge[ref]
        for field in METRICS:
            row["delta_"+field]=row[field]-old[field]
        row["relative_delta_real_gdp"]=row["delta_real_gdp_trn"]/old["real_gdp_trn"]
        dd={f:float(d[f])-float(old_d[f]) for f in PARTS}
        policy_delta=float(d["total_vs_SQ"])-float(old_d["total_vs_SQ"])
        near(sum(dd.values()),policy_delta,"C5 differential")
        near(row["delta_real_gdp_trn"],policy_delta+sq_delta,"separate SQ and policy movement")
        d.update(risk_case=base,scenario=case,sq_gdp_change_real_trn=sq_delta,
                 policy_gap_change_real_trn=policy_delta,**{"delta_"+f:v for f,v in dd.items()})
        suffix=f"_{c}" if case in cfg["main"] and len(cfg["conditions"])*len(cfg["paths"])>1 else ""
        label=case+suffix
        slices.setdefault(label,[]).append(row)
        bridges.setdefault(label,[]).append(d)
        if y==2055:
            years=[annual[c,p,case,mode,policy,j] for j in range(2026,2056)]
            bound=[r["year"] for r in years if r["binding"]]
            summary.append(dict(condition=c,path=p,risk_case=base,scenario=case,mode=mode,policy=policy,
                binding_years=len(bound),first_binding_year=min(bound) if bound else None,
                binding_year_list=" ".join(map(str,bound)),
                unmet_cumulative_real_trn=sum(r["unmet_demand_real_trn"] for r in years),
                real_gdp_2055=row["real_gdp_trn"],d_gdp_2055=row["delta_real_gdp_trn"],
                relative_gdp_2055=row["relative_delta_real_gdp"],
                cumulative_d_gdp=sum(r["delta_real_gdp_trn"] for r in years),
                cumulative_d_tax=sum(r["delta_tax_revenue_trn"] for r in years),
                cumulative_d_pb=sum(r["delta_pb"] for r in years),
                conditional_debt_2055=row["conditional_debt"],d_conditional_debt_2055=row["delta_conditional_debt"],
                cumulative_d_policy_gap=sum(float(bridge[c,p,case,mode,policy,j]["total_vs_SQ"])-
                    float(bridge[c,p,base,mode,policy,j]["total_vs_SQ"]) for j in range(2026,2056))))
    for name,rows in slices.items():
        write(dest/f"Annual_{name}.csv",rows)
        write(dest/f"C5_{name}.csv",bridges[name])
    write(dest/"Cumulative.csv",summary)
    focus=[r for r in annual.values() if r["condition"]=="C" and r["path"]=="NEGATIVE_M05"
           and r["year"] in (2027,2031,2032,2036,2049,2055)]
    write(dest/"Focus_Years.csv",focus)
    (dest/"Validation.json").write_text(json.dumps(dict(annual_rows=expected,c5_rows=expected,
        fixed_rows_checked=fixed_count,fixed_max_abs_delta=fixed_max,h_absolute_max=peak_h,
        finite_keys_supply_C5="PASS",fiscal_checks=audits),ensure_ascii=False,indent=2)+"\n")
    focus=[s for s in summary if s["condition"]=="C" and s["path"]=="NEGATIVE_M05"]
    cols=("scenario","policy","binding_years","first_binding_year","real_gdp_2055","d_gdp_2055",
          "cumulative_d_gdp","cumulative_d_policy_gap","cumulative_d_pb","d_conditional_debt_2055")
    def cell(v):
        return escape("" if v is None else f"{v:,.3f}" if isinstance(v,float) else str(v))
    table="<tr>"+"".join(f"<th>{k}</th>" for k in cols)+"</tr>"
    table+="".join("<tr>"+"".join(f"<td>{cell(r[k])}</td>" for k in cols)+"</tr>" for r in focus)
    (dest/"Comparison.html").write_text(
        '<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>SPE C6・C7</title><style>body{font:16px system-ui;color:#1d3242;padding:1rem}div{overflow:auto}table{border-collapse:collapse}th,td{border:1px solid #cddbe3;padding:.5rem;text-align:right}th{background:#e8f1f6}</style>'
        '<h1>C6・C7 供給側感度比較</h1><p>条件C・−0.5%経路。金額は兆円。差は同一リスクの現行係数からの変化。</p>'
        f'<div><table>{table}</table></div><p><a href="Cumulative.csv">全経路の比較</a> · <a href="Focus_Years.csv">重点年</a></p>',encoding="utf-8")
