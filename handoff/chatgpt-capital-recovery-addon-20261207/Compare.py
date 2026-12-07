"""Validate capital accounts and compare the integrated run against fixed risk results."""
import csv
import html
import io
import json
import math
from pathlib import Path
import subprocess

PIN="e6419dff732f978af58eb4f2573fecd13c6c075b"
BASE="handoff/chatgpt-compound-risk-addon-20261206/"
CORE=("BACKGROUND","TAIWAN","NANKAI","COMPOUND")
METRICS=("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","pb","conditional_debt",
         "conditional_net_interest","central_conditional_refunding","supply_potential_real_trn")
KEY=("condition","path","risk_case","mode","policy","year")
FOCUS={"2027","2031","2032","2036","2051","2055"}


def key(row):
    return tuple(row[k] for k in KEY)


def near(a,b):
    if not math.isclose(a,b,rel_tol=1e-11,abs_tol=1e-8):
        raise ValueError(("account identity",a,b))


def write(path,rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def finish(repo, root, scope):
    out=root/"deliver"
    raw=lambda n:subprocess.check_output(["git","-C",str(repo),"cat-file","blob",PIN+":"+BASE+n]).decode()
    config=json.loads((root.parent/"fixed/Parameters.json").read_bytes())
    targets=(*CORE,*config["sensitivities"],"NANKAI_TAX")
    old={key(r):r for case in CORE for c in ("A","C") for r in csv.DictReader(io.StringIO(raw(f"Annual_{case}_{c}.csv")))}
    old_c5={key(r):r for case in CORE for c in ("A","C") for r in csv.DictReader(io.StringIO(raw(f"C5_{case}_{c}.csv")))}
    generated=set()
    rows={}
    ledger={}
    neutral=capital_rows=0
    for p in sorted(out.glob("Annual_*.csv")):
        original=list(csv.DictReader(p.open()))
        case=original[0]["risk_case"]
        if case not in targets:
            continue
        extra=[]
        for r in original:
            k=key(r)
            c,path,_,mode,policy,year=k
            if k in rows:
                raise ValueError(("duplicate annual",k))
            input_key=case,c,path
            if input_key not in ledger:
                ledger[input_key]=json.loads((root/case/f"{c}_{path}.json").read_bytes()).get("capital")
            idx=int(year)-2026
            series=ledger[input_key]
            if not series:
                from Capital import schedule
                series=schedule("BACKGROUND",config,{"tw":[0.],"na":[0.]})
                for q in series:
                    q.update(noncapital_loss=0.,legacy_loss=0.)
                ledger[input_key]=series
            s=series[idx]
            damage=s["damage_tw_real_trn"]+s["damage_na_real_trn"]
            near(s["capital_open_real_trn"]-s["depreciation_real_trn"]+s["normal_replacement_real_trn"]
                 +s["repairs_real_trn"]-damage,s["capital_close_real_trn"])
            near(s["backlog_open_real_trn"]+damage-s["repairs_real_trn"],s["backlog_real_trn"])
            near(s["repairs_tw_real_trn"]+s["repairs_na_real_trn"],s["repairs_real_trn"])
            near(s["capital_service_real_trn"],s["capital_open_real_trn"]-damage)
            if idx:
                near(series[idx-1]["capital_close_real_trn"],s["capital_open_real_trn"])
            if not (0<=s["work_units"]<=min(s["workforce_limit_real_trn"],s["material_limit_real_trn"])):
                raise ValueError(("repair ceiling",k))
            if min(s["capital_close_real_trn"],s["backlog_real_trn"])<0:
                raise ValueError(("negative capital balance",k))
            if not 0<=s["noncapital_loss"]<=s["legacy_loss"]+1e-14:
                raise ValueError(("noncapital replacement",k))
            if case in CORE and (case=="BACKGROUND" or (case=="NANKAI" and idx<5) or idx<1):
                for m in METRICS:
                    near(float(r[m]),float(old[k][m]))
                neutral+=1
            capital_rows+=bool(damage or s["backlog_real_trn"] or s["repairs_real_trn"])
            current=dict(r,capital_mode="NEW",source="Capital add-on + fixed C4.1/GFS",**{f:v for f,v in s.items() if f!="year"},
                government_purchase_nominal_trn=s["public_reconstruction_real_trn"]*float(r["implicit_gdp_deflator"]),
                government_transfer_nominal_trn=0., government_subsidy_nominal_trn=0.)
            current.update({"fixed_off_"+m:old[k][m] if k in old else "" for m in METRICS})
            current.update({"new_minus_fixed_"+m:float(r[m])-float(old[k][m]) if k in old else "" for m in METRICS})
            if any(isinstance(v,float) and not math.isfinite(v) for v in current.values()):
                raise ValueError(("non-finite",k))
            rows[k]=current
            extra.append(current)
        name="Capital_"+p.name
        write(out/name,extra)
        generated.add(name)

    bridge_count=0
    for p in sorted(out.glob("C5_*.csv")):
        original=list(csv.DictReader(p.open()))
        if original[0]["risk_case"] not in targets:
            continue
        for r in original:
            k=key(r)
            agree=rows[k]
            near(float(r["real_gdp_trn"]),float(agree["real_gdp_trn"]))
            near(sum(float(r[f]) for f in ("supply_side_core","supply_absorbed","demand_C","demand_I","demand_other")),
                 float(r["total_vs_SQ"]))
            r["capital_mode"]="NEW"
            r["reconstruction_net_demand_real_trn"]=agree["reconstruction_net_demand_real_trn"]
            r["fixed_off_total_vs_SQ"]=old_c5[k]["total_vs_SQ"] if k in old_c5 else ""
            for component in ("supply_side_core","supply_absorbed","demand_C","demand_I","demand_other"):
                r["delta_off_"+component]=float(r[component])-float(old_c5[k][component]) if k in old_c5 else ""
            bridge_count+=1
        name="Capital_"+p.name
        write(out/name,original)
        generated.add(name)

    summaries=[]
    focus=[]
    for k,r in rows.items():
        if k[-1] in FOCUS:
            focus.append({f:r[f] for f in (*KEY,"real_gdp_trn","fixed_off_real_gdp_trn","pb","fixed_off_pb",
                                                    "government_purchase_nominal_trn","backlog_real_trn",
                                                    "supply_potential_real_trn","fixed_off_supply_potential_real_trn")})
        if k[-1]!="2055":
            continue
        c,p,case,mode,policy,_=k
        seq=[rows[(*k[:-1],str(y))] for y in range(2026,2056)]
        bg=[rows[(c,p,"BACKGROUND",mode,policy,str(y))] for y in range(2026,2056)]
        off_delta=sum(float(a["fixed_off_real_gdp_trn"])-float(b["fixed_off_real_gdp_trn"])
                      for a,b in zip(seq,bg)) if case in CORE else None
        loss=sum(float(a["real_gdp_trn"])-float(b["real_gdp_trn"]) for a,b in zip(seq,bg))
        last_damage=max((int(a["year"]) for a in seq if a["damage_tw_real_trn"] or a["damage_na_real_trn"]),default=0)
        finish_year=next((a["year"] for a in seq if int(a["year"])>=last_damage and a["backlog_real_trn"]<1e-8),None) if last_damage else None
        interaction=sum(float(a["real_gdp_trn_interaction"]) for a in seq) if case=="COMPOUND" else None
        off_interaction=sum(float(old[key(a)]["real_gdp_trn_interaction"]) for a in seq) if case=="COMPOUND" else None
        summaries.append(dict(condition=c,path=p,risk_case=case,mode=mode,policy=policy,
            new_cumulative_real_gdp_delta_vs_background=loss,off_cumulative_real_gdp_delta_vs_background=off_delta,
            new_cumulative_real_gdp_interaction=interaction,off_cumulative_real_gdp_interaction=off_interaction,
            new_cumulative_tax_delta_vs_background=sum(float(a["tax_revenue_trn"])-float(b["tax_revenue_trn"]) for a,b in zip(seq,bg)),
            new_cumulative_pb_delta_vs_background=sum(float(a["pb"])-float(b["pb"]) for a,b in zip(seq,bg)),
            cumulative_public_purchase_nominal_trn=sum(a["government_purchase_nominal_trn"] for a in seq),
            cumulative_private_reconstruction_real_trn=sum(a["private_reconstruction_real_trn"] for a in seq),
            cumulative_public_reconstruction_real_trn=sum(a["public_reconstruction_real_trn"] for a in seq),
            terminal_conditional_debt_trn=r["conditional_debt"],fixed_off_terminal_conditional_debt_trn=r["fixed_off_conditional_debt"],
            recovery_year=finish_year,recovery_state="recovered" if finish_year else "right_censored_2055" if last_damage else "no_damage",
            remaining_damage_real_trn=r["backlog_real_trn"]))

    example=rows["C","NEGATIVE_M05","COMPOUND","COMMON_05","SQ","2031"]
    if float(example["supply_share"])>=0 or float(example["supply_potential_real_trn"])==float(example["fixed_off_supply_potential_real_trn"]):
        raise ValueError("No transmission to supply")
    compound_rows=[r for k,r in rows.items() if k[:3]==("C","NEGATIVE_M05","COMPOUND") and k[-2]=="SQ"]
    shared=[r["year"] for r in compound_rows if r["both_eligible"] and r["shared_limit_binding"]]
    if not shared:
        raise ValueError("No overlapping constraints")
    fiscal_year=shared[0]
    paid=rows["C","NEGATIVE_M05","COMPOUND","COMMON_05","SQ",str(fiscal_year)]
    if paid["government_purchase_nominal_trn"]<=0 or float(paid["pb"])==float(paid["fixed_off_pb"]):
        raise ValueError("No fiscal transmission")
    if bridge_count!=len(rows) or len(rows)!=(3510 if scope=="full" else 990):
        raise ValueError("C5 coverage mismatch")

    for name,data in (("Capital_Cumulative.csv",summaries),("Capital_Focus.csv",focus)):
        write(out/name,data)
        generated.add(name)
    validation=dict(scope=scope,paired_off_rows=sum(k in old for k in rows),annual=len(rows),c5=bridge_count,
                    neutral_and_pre_event_checks=neutral,capital_event_rows=capital_rows,shared_binding_years=shared,
                    sq_2031_compound_capacity=float(example["supply_potential_real_trn"]),
                    sq_2031_compound_fixed_capacity=float(example["fixed_off_supply_potential_real_trn"]),
                    fiscal_purchase_example=paid["government_purchase_nominal_trn"],
                    capital_stock_backlog_limits_c5="PASS",fixed_current_replay_file="Validation.json")
    (out/"Capital_Validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    generated.add("Capital_Validation.json")
    figures=[r for r in summaries if r["condition"]=="C" and r["path"]=="NEGATIVE_M05"]
    fields=tuple(figures[0])
    def show(value):
        return html.escape("" if value is None else f"{value:,.2f}" if isinstance(value,float) else str(value))
    table="<tr>"+"".join(f"<th>{html.escape(k)}</th>" for k in fields)+"</tr>"
    table+="".join("<tr>"+"".join(f"<td>{show(r[k])}</td>" for k in fields)+"</tr>" for r in figures)
    (out/"Capital_Comparison.html").write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SPE 資本毀損・復興</title><style>body{font:16px system-ui;padding:1rem;color:#182a33}div{overflow:auto}td,th{padding:.5rem;border:1px solid #ccd7db;text-align:right}th{background:#e8f0f2}</style><h1>資本毀損・復興比較</h1><p>条件C・−0.5%経路。金額は兆円。</p><div><table>'+table+'</table></div><p><a href="Capital_Cumulative.csv">全ケース累積</a> · <a href="Capital_Focus.csv">重点年</a></p></html>',encoding="utf-8")
    generated.add("Capital_Comparison.html")
    return generated
