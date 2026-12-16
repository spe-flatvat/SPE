"""Reuse fixed representative and sensitivity outputs, plus native VAT-off checks."""
import argparse
import json
from pathlib import Path

from Build import GDP, KEY, METRICS, native, number, read, transform, write, key


def main(args):
    b104=args.b104
    current={m:{key(r):r for r in read(b104/name) if r["mode"]==m}
             for m,name in (("ON","Annual_B104.csv"),("OFF","Annual_Controls_Sensitivity.csv"))}
    raw={m:native(args.representative/m,"BASE") for m in current}
    originals={
        "B101": ("rp024-b10-1-growth-capital-model-20261216","Annual_B10.csv","productive_investment_real_trn"),
        "B102": ("rp024-b10-2-demand-supply-dynamics-20261216","Annual_B102.csv","productive_formation"),
        "B103": ("rp024-b10-3-price-nominal-real-dynamics-20261216","Annual_B103.csv","productive_formation"),
    }
    representatives=[]
    for mode,(a,f) in raw.items():
        for k,row in sorted(a.items()):
            representatives.append(transform(row,f[(*k,"CENTRAL")],"B104"+mode,"B104_FIXED"))
    for mode,(folder,filename,formation) in originals.items():
        records={key(r):r for r in read(args.older/folder/filename)}
        assert records.keys()==current["ON"].keys()
        for k,r in sorted(records.items()):
            row={n:r[n] for n in KEY}
            row.update({n:number(r,n) for n in METRICS})
            p=float(r["implicit_gdp_deflator"])
            prior=records.get((*k[:-1],str(int(k[-1])-1)))
            row.update(mode=mode,converged=r["resolution_converged"],price_index=p/(600/580)*100,
                       inflation_pct=100*(p/float(prior["implicit_gdp_deflator"])-1) if prior else 0.,
                       production_capital=number(r,"capital_close"),
                       production_investment=number(r,formation),
                       central_interest_paid=number(r,"central_interest_nominal"),
                       central_debt_real=float(r["central_debt"])/p,
                       central_debt_pct=100*float(r["central_debt"])/float(r["nominal_gdp_trn"]),
                       resource_room_nominal_trn=number(r,"restoration_funding_room_nominal"))
            representatives.append(row)
    for row in representatives:
        k=key(row)
        for mode,table in current.items():
            for metric in (GDP,"nominal_gdp_trn","household_real_resources","tax_revenue_trn","gg_pb","central_debt","backlog_real_trn"):
                observed,prior=number(table[k],metric),number(row,metric)
                if observed is not None and prior is not None:
                    row[f"b105_{mode.lower()}_minus_{metric}"]=observed-prior
    write(args.output/"Representative.csv",representatives)
    sensitivity=[]
    for r in read(b104/"Series_Summary.csv"):
        if r["risk_case"]=="COMPOUND" and r["path"]=="NEGATIVE_M05":
            sensitivity.append(dict(r,source="B104_FIXED"))
    for r in read(b104/"Price_Comparison.csv"):
        sensitivity.append(dict(r,source=r["mode"],condition="C",path="NEGATIVE_M05",risk_case="COMPOUND"))
    write(args.output/"Sensitivity.csv",sensitivity)
    vat_trace=[]
    for mode in ("OFF","ON"):
        sources=[args.representative/mode]
        sources.extend(args.runs/f"{route}_{mode}" for route in ("A_NEGATIVE_M05","C_NEGATIVE_M05","C_BASE_1PCT"))
        for work in sources:
            vat_trace.extend(dict(r,mode=mode) for r in read(work/"VAT_Trace.csv") if r["scenario"]=="BASE")
    vat_trace.extend(dict(r,mode="ON") for r in vat_trace.copy()
                     if r["mode"]=="OFF" and (r["condition"],r["risk_case"])==("A","BACKGROUND"))
    observed={(r["mode"],*key(r)):r for r in vat_trace}
    assert len(observed)==720
    for (_, *k),r in observed.items():
        off=observed[("OFF",*k)]
        for col in ("standard_rate","food_rate","statutory_fixed_basket_index_2026_100"):
            assert r[col]==off[col],(k,col,r[col],off[col])
    vat=[]
    for path in ("A_NEGATIVE_M05","C_NEGATIVE_M05","C_BASE_1PCT"):
        work=args.runs/f"{path}_VAT"
        if not (work/"Annual_BASE.csv").exists():
            continue
        a,f=native(work,"BASE")
        for r in read(work/"VAT_Trace.csv"):
            if r["scenario"]=="BASE" and r["risk_case"]=="BACKGROUND":
                off=observed[("OFF",*key(r))]
                for col in ("standard_rate","food_rate","statutory_fixed_basket_index_2026_100"):
                    assert r[col]==off[col],(key(r),col,r[col],off[col])
                vat_trace.append(dict(r,mode="VAT_OFF"))
        policy={key(r):r for r in read(args.output/f"Annual_{path}_OFF.csv")}
        for k,r in a.items():
            if k[3]!="F" or k[2]!="BACKGROUND":
                continue
            row=transform(r,f[(*k,"CENTRAL")],"VAT_OFF","B105_NATIVE")
            for n in (GDP,"nominal_gdp_trn","household_real_resources","tax_revenue_trn","gg_pb","central_debt"):
                row[n+"_vs_same_model_f"]=float(row[n])-float(policy[k][n])
            vat.append(row)
    if vat:
        write(args.output/"F_VAT_OFF.csv",vat)
    write(args.output/"Policy_VAT_Trace.csv",vat_trace)
    logs={}
    schedules={}
    dependencies={}
    for log in sorted(args.runs.glob("*.log")):
        (args.output/f"Execution_{log.name}").write_text("\n".join(
            line for line in log.read_text().splitlines() if not line.startswith("Updating files:"))+"\n")
        work=args.runs/log.stem
        logs[log.stem]=(work/"Annual_BASE.csv").exists()
        if logs[log.stem]:
            schedules[log.stem]=json.loads((work/"Schedule.json").read_text())
            dependencies[log.stem]=json.loads((work/"Dependencies.json").read_text())
    for name,data in (("Native_Dependencies",dependencies),("Execution_Schedules",schedules),("Execution_Status",logs)):
        (args.output/(name+".json")).write_text(json.dumps(data,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("runs","b104","representative","output","older"):
        p.add_argument("--"+name,type=Path,required=True)
    main(p.parse_args())
