"""Validate the native replay, compare with the reduced-form branch, and assemble the candidate."""
import argparse
import collections
import json
from pathlib import Path
import subprocess

from Run import DIR, GDP, PIN, indexed, key, number, save, table, close

FIELDS=(GDP,"nominal_gdp_trn","tax_revenue_trn","consumption_tax","gg_pb","central_debt",
        "central_interest_paid","central_uncovered_need","household_resource_nominal_trn",
        "consumption_real_trn","investment_real_trn","backlog_real_trn","repairs_real_trn",
        "funding_over_nominal_trn","public_reconstruction_nominal_trn")

def run(repo,native,out,assemble=False):
    source=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{PIN}:{DIR}Annual.csv"])
    fixed=indexed([r for r in table(source) if r["scenario"]=="candidate"])
    reduced=indexed(table((out/"Annual.csv").read_bytes()))
    central=indexed(table(subprocess.check_output(["git","-C",str(repo),"cat-file","blob",
        f"{PIN}:{DIR}Fiscal_candidate_CENTRAL.csv"])))
    results=[]
    count=0
    native_index=indexed(table((native/"Annual_NATIVE_N3.csv").read_bytes()))
    for row in native_index.values():
        k=key(row); count+=1
        d={}
        for metric in FIELDS:
            ctrl=number(central[k],"interest_paid") if metric=="central_interest_paid" else number(fixed[k],metric)
            value=number(row,metric)
            d["native_"+metric]=value
            d["d_native_"+metric]=value-ctrl
            if metric in reduced[k]:
                d["d_downstream_"+metric]=number(reduced[k],metric)-ctrl
            if k[3] in ("SQ","F") or k[-1]==2026:
                close(value,ctrl)
        if k[3]=="N3":
            assert number(row,"funding_over_nominal_trn")<=1e-9 or row["resolution_converged"]=="False"
            results.append(dict(condition=k[0],path=k[1],risk_case=k[2],policy=k[3],year=k[4],
                iterations=row["resolution_iterations"],converged=row["resolution_converged"],
                trial_standard_rate=reduced[k]["n3_trial_rate"],**d))
    assert (count,len(results)) in {(180,60),(1080,360)}
    assert any(abs(r["d_native_consumption_tax"])>1e-5 for r in results)
    fiscal=table((native/"Fiscal_NATIVE_N3.csv").read_bytes())
    assert len(fiscal)==count*4
    for r in fiscal:
        close(number(r,"debt_close"),number(r,"debt_open")+number(r,"net_financing"))
        close(number(r,"assets_close"),number(r,"assets_open")+number(r,"asset_acquisition")-number(r,"asset_drawdown"))
    save(out/"N3_Native_Comparison.csv",results)
    unconv={key(r)[:-1] for r in native_index.values() if r["resolution_converged"]=="False"}
    expected={("A","NEGATIVE_M05",r,"F") for r in ("COMPOUND","NANKAI")} if count==1080 else set()
    print(f"Native SPE: {count} annual keys and {len(fiscal)} GFS rows; SQ/F unchanged, all 2026 values match")
    print(f"Native unresolved series: {sorted(unconv)}; new = {sorted(unconv-expected)}")
    if assemble:
        assert count==1080 and set(native_index)==set(reduced)
        build(repo,native,out,reduced,native_index,fiscal,fixed,central)

def build(repo,native,out,reduced,native_index,fiscal,fixed,central):
    native_central=indexed([r for r in fiscal if r["scope"]=="CENTRAL"])
    native_gg=indexed([r for r in fiscal if r["scope"]=="GENERAL_GOVERNMENT"])
    social=indexed([r for r in table((native/"Social_Contributions.csv").read_bytes()) if r["scenario"]=="NATIVE_N3"])
    by_quintile=collections.defaultdict(lambda:[0.,0.])
    household=[]
    for file in sorted(native.glob("Cells_NATIVE_N3_*.csv")):
        for r in table(file.read_bytes()):
            k=key(r)
            if k[3]!="N3":
                continue
            q=int(r["quintile"])
            group=by_quintile[k,q]
            group[0]+=number(r,"disposable_cash_proxy_trn")
            group[1]+=number(r,"households")
    for k in native_index:
        if k[3]=="N3":
            assert all(by_quintile[k,q][1]>0. for q in range(1,6))
    candidate={}
    for k,row in reduced.items():
        record=dict(row)
        if k[3]=="N3":
            n=native_index[k]
            act=native_central[k]
            balance=number(act,"balance")
            record.update({f:n[f] for f in record.keys() & n.keys() if f!="scenario"})
            record.update(scenario="B1_NATIVE_N3",b1_convergence="NATIVE_"+n["resolution_converged"].upper(),
                fixed_recovery=fixed[k]["resolution_converged"],b1_recovery_room=n["resource_room_nominal_trn"],
                b1_recovery_over=n["funding_over_nominal_trn"],social_contributions=social[k]["social_contributions"],
                central_debt_open=act["debt_open"],central_net_financing=act["net_financing"],
                central_balance=balance,central_unallocated=act["unallocated_cash"],
                central_cap=act["frame_cap_nominal"],central_need=act["need"],
                gg_conditional_debt=native_gg[k]["debt_close"])
            record["tax_ratio_pct"]=100*number(record,"tax_revenue_trn")/number(record,"nominal_gdp_trn")
            record["tax_ratio_reconsider"]=record["tax_ratio_pct"]>=30.
            for q in range(1,6):
                cash,count=by_quintile[k,q]
                cash_per=cash*1e12/count
                record[f"q{q}_cash_per_household"]=cash_per
                household.append(dict(zip(("condition","path","risk_case","policy","year"),k),quintile=q,
                    households=count,cash_per_household=cash_per,
                    d_cash_per_household=cash_per-number(fixed[k],f"q{q}_cash_per_household")))
        else:
            record["scenario"]="B1_F_CASH_RULE" if k[3]=="F" else "FIXED_SQ"
        candidate[k]=record
    save(out/"Integrated_Annual.csv",list(candidate.values()))
    save(out/"N3_Native_Household.csv",household)
    scope=[r for r in fiscal if r["policy"]=="N3"]
    save(out/"N3_Native_GFS.csv",scope)
    source=table((native/"C5_NATIVE_N3.csv").read_bytes())
    assert len(source)==1080
    for r in source:
        close(number(r,GDP),number(native_index[key(r)],GDP))
    save(out/"N3_Native_C5.csv",[r for r in source if r["policy"]=="N3"])
    summaries=[]
    comparisons=[]
    measures=(GDP,"tax_revenue_trn","gg_pb","central_debt","central_interest_paid",
              "central_uncovered_need","backlog_real_trn")
    for k,r in candidate.items():
        b=fixed[k]
        comp=dict(zip(("condition","path","risk_case","policy","year"),k))
        comp.update(policy_delta={f:number(r,f)-number(central[k] if f=="central_interest_paid" else b,
                    "interest_paid" if f=="central_interest_paid" else f) for f in measures})
        background=candidate[(*k[:2],"BACKGROUND",*k[3:])]
        risk={f:number(r,f)-number(background,f) for f in measures}
        comp.update({f"policy_{f}":v for f,v in comp.pop("policy_delta").items()})
        comp.update({f"risk_{f}":v for f,v in risk.items()})
        comparisons.append(comp)
    save(out/"Integrated_Differences.csv",comparisons)
    group=collections.defaultdict(list)
    for r in comparisons:
        group[tuple(r[f] for f in ("condition","path","risk_case","policy"))].append(r)
    for k,rows in sorted(group.items()):
        summaries.append(dict(zip(("condition","path","risk_case","policy"),k),
            signed_gdp_risk=sum(r["risk_"+GDP] for r in rows),
            gross_gdp_loss_risk=sum(max(0.,-r["risk_"+GDP]) for r in rows),
            signed_gdp_policy=sum(r["policy_"+GDP] for r in rows),
            cumulative_tax_policy=sum(r["policy_tax_revenue_trn"] for r in rows),
            central_debt_policy_2055=rows[-1]["policy_central_debt"],
            central_debt_risk_2055=rows[-1]["risk_central_debt"]))
    save(out/"Integrated_Summary.csv",summaries)
    dpath=out/"public/data.json"
    original=dpath.read_text().strip()
    data=json.loads(original)
    for row in data["rows"]:
        k=tuple(row[:5])
        rec=candidate[k]
        row[5]=rec["resolution_converged"]=="True"
        for i,field in enumerate(data["metrics"],6):
            val=rec.get(field,"")
            row[i]=float(val)*(100 if field=="n3_trial_rate" else 1) if val!="" else None
    update=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    hp=out/"public/index.html"
    html=hp.read_text()
    assert html.count(original)==1
    hp.write_text(html.replace(original,update).replace("B1暫定接続","B1統合暫定候補"))
    dpath.write_text(update+"\n")
    print("Integrated candidate: 1080 annual rows, 360 native N3 C5 rows and 1440 native N3 GFS rows")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("repo","native","output"):
        p.add_argument("--"+opt,type=Path,required=True)
    p.add_argument("--assemble",action="store_true")
    a=p.parse_args()
    run(a.repo,a.native,a.output,a.assemble)
