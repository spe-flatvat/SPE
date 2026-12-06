"""Integrate fiscal accounts, reconcile C5 and publish keyed annual comparisons."""
import csv
from dataclasses import replace
from html import escape
import io
import math
from pathlib import Path
import subprocess
import sys

from Run import C41, YEARS, git, read

KEY = ("condition","path","risk_case","mode","policy","year")
PARTS = ("supply_side_core","supply_absorbed","demand_C","demand_I","demand_other")
FOCUS = (2027,2031,2032,2036,2051,2055)


def finish(repo,out,cfg):
    import C4
    import C4_Fiscal as fixed

    annual, bridge, audits = {}, {}, {}
    result=out/"deliver"
    result.mkdir()
    standard = cfg["main"]
    rc,rp=cfg["representative"]

    def collect(repo,dest,rows,verification,comparison,config):
        for row in rows:
            row.update(risk_case=dest.name,mode="COMMON_05")
            k=tuple(row[n] for n in KEY)
            if k in annual:
                raise ValueError(("duplicate fiscal key",k))
            annual[k]=row
        audits[dest.name]=verification

    def tax_ratio(c,path,policy,year):
        taxkey=lambda case:(c,path,case,"COMMON_05",policy,year)
        bg=annual[taxkey("BACKGROUND")]["tax_revenue_trn"]
        endogenous=annual[taxkey("NANKAI")]["tax_revenue_trn"]
        target=(1-cfg["nankai"]["direct_tax_loss"])*bg
        return min(1.,target/endogenous)

    source=(out/"support/C4_Fiscal.py").read_text()
    source=source[source.index("def integrate("):source.index("def finish(")]
    source=C4.hook(source,'if mode == "OFF" else ("N3",)', 'if mode == "COMMON_05" else ("N3",)')
    source=C4.hook(source,'                    ns.update(read_macros=read_macros, apply_policy=apply_policy)', '''
                    def book_risk(rt, amounts, scope, year, c):
                        entries = apply_policy(rt, amounts, scope, year, c)
                        if out.name != "NANKAI_TAX" or c not in conds or year != tax_year:
                            return entries
                        ratio = tax_ratio(c,path,policy,year)
                        return rt.build_ledger(replace(e, amount=e.amount*ratio)
                            if e.category in TAXES and e.side=="in" and e.amount is not None else e
                            for e in entries)

                    ns.update(read_macros=read_macros, apply_policy=book_risk)''')
    ns=dict(vars(fixed),MODES=("COMMON_05",),finish=collect,replace=replace,
            tax_year=cfg["nankai"]["year"],tax_ratio=tax_ratio)
    exec(compile(source,"fixed_fiscal_driver","exec"),ns)
    for case in standard+cfg["sensitivity"]:
        dest=out/case
        conditions=cfg["conditions"] if case in standard else [rc]
        paths=cfg["paths"] if case in standard else [rp]
        ns["integrate"](repo,dest,dict(conditions=conditions,paths=paths,reference_path=None))
        c5cfg=read(out/"support/C5_Config.json")
        c5cfg.update(conditions=conditions,paths=paths)
        C4.dump(dest/"c5.json",c5cfg)
        subprocess.run([sys.executable,"-B",str(out/"support/C5.py"),"--config",str(dest/"c5.json"),
                       "--raw",str(dest/"traces/COMMON_05"),"--out",str(dest/"c5")],check=True)
        for row in fixed.read_csv(dest/"c5/C5_Annual.csv"):
            row.update(risk_case=case,mode="COMMON_05",year=int(row["year"]))
            k=tuple(row[n] for n in KEY)
            if k in bridge:
                raise ValueError(("duplicate C5 key",k))
            bridge[k]=row

    current_fields=("real_gdp_trn","nominal_gdp_trn","real_wage_proxy_man","gross_income",
                    "consumption_real_trn","investment_real_trn","tax_revenue_trn","pb",
                    "conditional_debt","conditional_net_interest","central_conditional_refunding")
    max_gap=0.
    for path in cfg["paths"]:
        origin=git(repo,"cat-file","blob",C41+":handoff/chatgpt-c4-1-calibration-20261205/Annual_"+path+".csv")
        for r in csv.DictReader(io.StringIO(origin.decode())):
            if r["mode"]!="COMMON_05":
                continue
            row=annual[r["condition"],path,"CURRENT","COMMON_05",r["policy"],int(r["year"])]
            for metric in current_fields:
                if r[metric]:
                    gap=abs(float(r[metric])-row[metric])
                    max_gap=max(max_gap,gap)
                    fixed.near(gap,0.,"C4.1 current replay "+metric,1e-8)

    drivers={}
    for k,row in annual.items():
        c,p,case,mode,policy,y=k
        refkey=lambda b:(c,p,b,mode,policy,y)
        d=bridge[k]
        bg=annual[refkey("BACKGROUND")]
        current=annual[refkey("CURRENT")]
        none=annual[refkey("NONE")]
        job=(c,p,case)
        if job not in drivers:
            drivers[job]=read(out/case/f"{c}_{p}.json")
        risk=drivers[job]
        idx=y-2026
        candidate=case!="CURRENT"
        row.update(source="C4.1 runtime + fixed C4 GFS",
                   implicit_gdp_deflator=row["nominal_gdp_trn"]/row["real_gdp_trn"],
                   real_gdp_loss_vs_background_ratio=1-row["real_gdp_trn"]/bg["real_gdp_trn"],
                   supply_potential_real_trn=float(d["potential"]),unmet_demand_real_trn=float(d["unmet"]),
                   binding=int(d["binding"]),
                   taiwan_loss_candidate=risk["tw"][idx] if candidate else None,
                   nankai_loss_candidate=risk["na"][idx] if candidate else None,
                   compound_loss_candidate=risk["combined"][idx] if candidate else None,
                   assumed_core_multiplier=risk["multipliers"][idx] if candidate else None,
                   taiwan_inflation_increment=risk["inflation"][idx] if candidate else None,
                   direct_tax_supplement_trn=annual[refkey("NANKAI")]["tax_revenue_trn"]-row["tax_revenue_trn"]
                       if case=="NANKAI_TAX" and y==2031 else 0.)
        for metric in ("real_gdp_trn","tax_revenue_trn","pb","conditional_debt"):
            row[metric+"_delta_vs_none"]=row[metric]-none[metric]
            row[metric+"_delta_vs_background"]=row[metric]-bg[metric]
            row[metric+"_delta_vs_current"]=row[metric]-current[metric]
            row[metric+"_interaction"]=row[metric]-annual[refkey("TAIWAN")][metric]-annual[refkey("NANKAI")][metric]+bg[metric] if case=="COMPOUND" else None
        if (case in ("TAIWAN","COMPOUND") or case.startswith("TW_")) and y<2027 or case.startswith("NANKAI") and y<2031:
            for metric in current_fields:
                if row[metric] is not None:
                    fixed.near(row[metric],bg[metric],"pre-event "+metric,1e-8)
        fixed.near(float(d["real_gdp_trn"]),row["real_gdp_trn"],"C5 to fiscal GDP",1e-9)
        own_background=bridge[refkey("BACKGROUND")]
        diff={f:float(d[f])-float(own_background[f]) for f in PARTS}
        sqkey=(c,p,case,mode,"SQ",y)
        bg_sqkey=(c,p,"BACKGROUND",mode,"SQ",y)
        sqmove=float(bridge[sqkey]["real_gdp_trn"])-float(bridge[bg_sqkey]["real_gdp_trn"])
        fixed.near(sum(diff.values())+sqmove,row["real_gdp_trn_delta_vs_background"],"C5 risk change",1e-8)
        d.update({"delta_vs_background_"+f:v for f,v in diff.items()})
        d.update(sq_delta_vs_background=sqmove,real_gdp_delta_vs_background=row["real_gdp_trn_delta_vs_background"])
        if case=="NANKAI_TAX" and y==2031:
            no_direct=annual[refkey("NANKAI")]["tax_revenue_trn"]
            fixed.near(row["tax_revenue_trn"],min(no_direct,.9*bg["tax_revenue_trn"]),"tax residual target",1e-8)
        if any(isinstance(v,float) and not math.isfinite(v) for v in row.values()):
            raise ValueError(("non-finite",k))

    expected=(len(standard)*8+len(cfg["sensitivity"]))*90
    if annual.keys()!=bridge.keys() or len(annual)!=expected:
        raise ValueError(("coverage",expected,len(annual),len(bridge)))
    for c in cfg["conditions"]:
        for p in cfg["paths"]:
            r=drivers[c,p,"COMPOUND"]
            for y,v in ((2027,.05),(2031,.109),(2032,.095),(2051,0.)):
                fixed.near(r["combined"][y-2026],v,"risk schedule",1e-12)
            for case in ("BACKGROUND","TAIWAN","NANKAI","COMPOUND"):
                src=out/case/"traces/COMMON_05"/f"{c}_{p}"/"common_n3.json"
                sq=read(src)[0]
                expected_pp=.05 if case in ("TAIWAN","COMPOUND") else 0.
                if c=="C":
                    fixed.near(sq[1]["coreD"]/sq[0]["coreD"]-1,.02+expected_pp,
                               "single P2 inflation event",1e-12)
                    fixed.near(sq[2]["coreD"]/sq[1]["coreD"]-1,.02,
                               "P2 after event",1e-12)
            for t,n,v in zip(r["tw"],r["na"],r["combined"]):
                fixed.near(v,t+n-t*n,"overlap",1e-12)
    columns=KEY
    for case in standard+cfg["sensitivity"]:
        for prefix,data in (("Annual",annual),("C5",bridge)):
            rows=[{**{f:r[f] for f in columns},**r} for r in data.values() if r["risk_case"]==case]
            if len(rows)<=90:
                fixed.write_csv(result/f"{prefix}_{case}.csv",rows)
            else:
                for c in cfg["conditions"]:
                    fixed.write_csv(result/f"{prefix}_{case}_{c}.csv",[r for r in rows if r["condition"]==c])

    summary=[]
    for k,r in annual.items():
        c,p,case,mode,policy,y=k
        if y!=2055:
            continue
        seq=[annual[c,p,case,mode,policy,i] for i in YEARS]
        summary.append(dict(condition=c,path=p,risk_case=case,mode=mode,policy=policy,first_year=2026,last_year=2055,
            **{"cumulative_"+f+"_delta_vs_"+b:sum(a[f+"_delta_vs_"+b] for a in seq)
                for f in ("real_gdp_trn","tax_revenue_trn","pb") for b in ("none","background","current")},
            cumulative_real_gdp_interaction=sum(a["real_gdp_trn_interaction"] for a in seq) if case=="COMPOUND" else None,
            cumulative_tax_interaction=sum(a["tax_revenue_trn_interaction"] for a in seq) if case=="COMPOUND" else None,
            terminal_conditional_debt_trn=r["conditional_debt"],
            terminal_conditional_debt_delta_vs_background=r["conditional_debt_delta_vs_background"]))
    fixed.write_csv(result/"Cumulative.csv",summary)
    fixed.write_csv(result/"Focus_Years.csv",[r for r in annual.values() if r["year"] in FOCUS])
    C4.dump(result/"Validation.json",dict(annual_rows=expected,c5_rows=expected,current_max_abs_delta=max_gap,
            pre_event="PASS",single_p2_inflation_event="PASS",recovery_schedule="PASS",overlap="PASS",c5_gdp="PASS",
            residual_tax="PASS",keys_and_finite="PASS",fiscal_checks=audits))
    fields=("risk_case","policy","year","real_gdp_trn_delta_vs_background","tax_revenue_trn_delta_vs_background","pb","conditional_debt","real_gdp_trn_interaction")
    focus=[r for r in annual.values() if r["condition"]==rc and r["path"]==rp and r["year"] in FOCUS]
    cell=lambda v: "" if v is None else f"{v:,.3f}" if isinstance(v,float) else escape(str(v))
    table="<tr>"+"".join(f"<th scope=col>{f}</th>" for f in fields)+"</tr>"
    table+="".join("<tr>"+"".join(f"<td>{cell(r[f])}</td>" for f in fields)+"</tr>" for r in focus)
    links=" ".join(f'<a href="{p.name}">{p.stem}</a>' for p in sorted(result.glob("*.csv")))
    (result/"Comparison.html").write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SPE 共通リスク比較</title>'
        '<style>body{font:16px system-ui;color:#213545;margin:2rem}table{border-collapse:collapse}th,td{padding:.5rem;border:1px solid #d5dde5;text-align:right}th{background:#ecf2f6}.table{overflow:auto}</style>'
        '<h1>SPE 共通リスク比較</h1><p>条件C・負成長経路。金額は兆円。差分基準は地域災害・気候の背景リスクを維持した対照。</p>'
        f'<div class="table"><table>{table}</table></div><h2>年次・累積CSV</h2><p>{links}</p>',encoding="utf-8")
