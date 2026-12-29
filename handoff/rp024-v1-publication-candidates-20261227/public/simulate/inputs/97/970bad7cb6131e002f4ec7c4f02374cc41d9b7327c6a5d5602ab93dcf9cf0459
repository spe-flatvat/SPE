"""Join validated native B11 output and manifest-checked fixed series."""
import argparse
from collections import defaultdict
import hashlib
from pathlib import Path
import shutil

from Analyze import KEY, GDP, POLICIES, SCOPES, key, read, write, val, num
from Fetch import fetch, pinned, ROUTES
from Run import OFF, IMPROVED, NH, B112_PIN, B112_DIR

B113_PIN="8e3ac9bd030403e68df8d290a34cbf175df55be1"
B113_DIR="handoff/rp024-b11-3-capital-reproduction-20261217"
RISKS=("BACKGROUND","TAIWAN","NANKAI","COMPOUND")
EVENT={"TAIWAN":2027,"NANKAI":2031,"COMPOUND":2031}
MAIN="C_NEGATIVE_M05"
GROUPS=("Annual","Investment","Allocation","Fiscal","Recovery")
SELECT=("real_gdp_trn","nominal_gdp_trn","consumption_real_trn","household_real_resources",
        "capital_close","formation","depreciation","net_formation","allocation_transfer",
        "desired_real_trn","supply_potential_real_trn","central_debt","central_uncovered_need",
        "gg_pb","central_interest_paid","backlog_real_trn","work_units","ordinary_issuance")


def checked(cache,pin,folder,name):
    manifest=fetch(cache,pin,folder+"/Manifest.csv")
    entry=next((r for r in read(manifest) if r["path"]==name),None)
    if entry is None:
        return []
    path=fetch(cache,pin,folder+"/"+name)
    raw=path.read_bytes()
    assert len(raw)==int(entry["bytes"]) and hashlib.sha256(raw).hexdigest()==entry["sha256"],name
    return read(path)


def fixed_blocks(cache,mode,route,risk,force_b113=False):
    if (mode==IMPROVED and (route,risk) in ((MAIN,"BACKGROUND"),(MAIN,"COMPOUND"),("C_BASE_1PCT","BACKGROUND"))) or force_b113:
        pin,folder,case=B113_PIN,B113_DIR,mode
        label="B11-3固定"
    elif mode==OFF and (risk=="BACKGROUND" or (route,risk)==(MAIN,"COMPOUND")):
        pin,folder,case=B112_PIN,B112_DIR,NH
        label="B11-2ケース7固定"
    else:
        return {},None
    tag=f"{case}__{route}__{risk}.csv"
    return {g:checked(cache,pin,folder,g+"/"+tag) for g in GROUPS},label


def num_or_none(v):
    if v in (None,"","N/A"):
        return None
    try:
        return float(v)
    except ValueError:
        return None


def shared(groups,expected):
    count=0
    worst=0.
    for name,base in expected.items():
        if not base:
            continue
        identity=lambda r:(*key(r),r.get("scope"))
        newest={identity(r):r for r in groups[name]}
        assert newest.keys()=={identity(r) for r in base},name
        for r in base:
            actual=newest[identity(r)]
            for col,x in r.items():
                if col.startswith(("delta_","case7_","case8_")) or col not in actual:
                    continue
                y=num_or_none(actual[col])
                x=num_or_none(x)
                if x is not None and y is not None:
                    worst=max(worst,abs(x-y))
                    count+=1
            for col in ("binding","converged"):
                if col in r and col in actual:
                    assert r[col]==actual[col],(identity(r),col)
    assert worst<2e-7,worst
    return count,worst


def first_three(block,predicate):
    return next((r["year"] for i,r in enumerate(block) if len(block[i:i+3])==3
                 and all(predicate(t) for t in block[i:i+3])),None)


def load(work,native,cache,out,ui):
    provenance=[]
    worlds={}
    for route in ROUTES:
        for mode in (OFF,IMPROVED):
            for risk in RISKS:
                tag=f"{mode}__{route}__{risk}.csv"
                new={g:read(native/g/tag) if (native/g/tag).exists() else [] for g in GROUPS}
                present=bool(new["Annual"])
                source, origin=fixed_blocks(cache,mode,route,risk,force_b113=risk=="BACKGROUND" and route==MAIN)
                cells=delta=None
                if present and source and risk=="BACKGROUND" and route==MAIN:
                    cells,delta=shared(new,source)
                block=new if present else source
                report_origin=("REPRODUCED" if cells is not None else "NATIVE_NEW") if present else origin
                if not block:
                    provenance.append(dict(tag=tag,series=0,rows=0,source="UNAVAILABLE"))
                    continue
                fiscal={(*key(r),r["scope"]):r for r in block["Fiscal"]}
                family,path=route.split("_",1)
                assert {key(r) for r in block["Annual"]}=={(family,path,risk,p,str(y)) for p in POLICIES for y in range(2026,2056)}
                assert len(block["Annual"])==90 and len(fiscal)==360
                for g,rows in block.items():
                    if g=="Annual":
                        continue
                    for row in rows:
                        row["case"]=mode
                        row["provenance"]=report_origin
                        if g=="Investment" and not row.get("source_unidentified_real"):
                            row["source_unidentified_real"]=row["formation"]
                    write(out/g/tag,rows)
                for r in block["Annual"]:
                    k=key(r)
                    x=fiscal[(*k,"CENTRAL")]
                    r["case"]=mode
                    r["mode"]=mode
                    r["provenance"]=report_origin
                    r["ordinary_issuance"]=x["ordinary_issuance"]
                    r["central_frame_cap"]=x["frame_cap_nominal"]
                    r["central_frame_gdp_ratio"]=val(x,"frame_cap_nominal")/val(r,"nominal_gdp_trn")
                    r["price_index"]=val(r,"implicit_gdp_deflator")/(600/580)*100
                    r["allocation_transfer"]=val(r,"allocation_transfer")
                    r["supply_binding"]=None if r["year"]=="2026" else int(r["binding"]=="SUPPLY")
                    worlds[mode,k]=r
                provenance.append(dict(tag=tag,series=3,rows=90,source=report_origin,
                    reproduction_cells=cells,reproduction_max_abs=delta,
                    unconverged=sum(r["converged"]!="True" for r in block["Annual"])))
    for route in ROUTES:
        for b10mode,model in (("OFF","B10"),("ON","B10ON"),("B9","B9")):
            name=f"Annual_{route}_{b10mode}.csv"
            if b10mode=="ON":
                entry=next(r for r in read(pinned(cache,"b105","Manifest.csv")) if r["path"]==name)
                p=ui/name
                assert hashlib.sha256(p.read_bytes()).hexdigest()==entry["sha256"]
            else:
                p=pinned(cache,"b105",name)
            data=read(p)
            for row in data:
                row["mode"]=model
                for a,b in (("capital_close","production_capital"),("formation","production_investment"),("central_debt_gdp_pct","central_debt_pct")):
                    row[a]=row.get(b)
                if num(row,"supply_potential_real_trn") is not None and num(row,"desired_real_trn") is not None:
                    row["supply_binding"]=None if row["year"]=="2026" else int(val(row,"supply_potential_real_trn")<val(row,"desired_real_trn")-1e-7)
                worlds[model,key(row)]=row
    for mode,label in ((OFF,"B112"),(IMPROVED,"B113")):
        for route in ROUTES:
            for risk in RISKS:
                data,_=fixed_blocks(cache,mode,route,risk)
                for row in data.get("Annual",[]):
                    row["mode"]=label
                    row["price_index"]=val(row,"implicit_gdp_deflator")/(600/580)*100
                    row["supply_binding"]=None if row["year"]=="2026" else int(row["binding"]=="SUPPLY")
                    worlds[label,key(row)]=row
    summary=[]
    groups=defaultdict(list)
    files=defaultdict(list)
    for (mode,k),r in sorted(worlds.items()):
        own=worlds.get((mode,(*k[:2],"BACKGROUND",k[3],k[4])))
        sq=worlds.get((mode,(*k[:2],"BACKGROUND","SQ",k[4])))
        uniform=worlds.get((OFF,k))
        b10=worlds["B10",k]
        b9=worlds["B9",k]
        for n in SELECT:
            x=num(r,n)
            for col,ref in (("own",own),("same_sq",sq),("uniform",uniform),("b10",b10),("b9",b9)):
                v=num(ref,n) if ref else None
                r[f"{n}_vs_{col}"]=x-v if x is not None and v is not None else None
        for label,model in (("b9","B9"),("b10","B10"),("uniform",OFF)):
            peer=worlds.get((model,(*k[:2],"BACKGROUND",k[3],k[4])))
            bg_shift=val(own,GDP)-val(peer,GDP) if own and peer else None
            absolute=r[GDP+"_vs_"+label]
            gap=absolute-bg_shift if absolute is not None and bg_shift is not None else None
            r["peacetime_level_vs_"+label]=bg_shift
            r["crisis_gap_change_vs_"+label]=gap
            r["apparent_vs_"+label]=(k[2]!="BACKGROUND" and gap is not None and gap>1e-7
                                     and bg_shift< -1e-7 and absolute<=1e-7)
        if own and sq:
            assert abs(r[GDP+"_vs_same_sq"]-r[GDP+"_vs_own"]-(val(own,GDP)-val(sq,GDP)))<2e-7
        r["gdp_recovery_ratio"]=val(r,GDP)/val(own,GDP) if own else None
        r["household_recovery_ratio"]=val(r,"household_real_resources")/val(own,"household_real_resources") if own and val(own,"household_real_resources") else None
        r["fiscal_recovery_ratio"]=(val(r,"gg_pb")-val(own,"gg_pb"))/val(own,"nominal_gdp_trn") if own else None
        groups[mode,*k[:-1]].append(r)
        files[k[0]+"_"+k[1],mode].append(r)
    for ident,block in sorted(groups.items()):
        mode,family,path,risk,policy=ident
        end=block[-1]
        after=[r for r in block if risk in EVENT and int(r["year"])>EVENT[risk]]
        sumcol=lambda n:sum(val(r,n) for r in block) if any(num(r,n) is not None for r in block) else None
        frames=[num(r,"central_frame_gdp_ratio") for r in block]
        q=dict(mode=mode,condition=family,path=path,risk_case=risk,policy=policy,
               converged=all(r.get("converged")=="True" for r in block),
               signed_own_bg=sumcol(GDP+"_vs_own") if after else None,
               loss_only=sum(max(0.,-val(r,GDP+"_vs_own")) for r in block) if after and end[GDP+"_vs_own"] is not None else None,
               signed_sq_bg=sumcol(GDP+"_vs_same_sq"),signed_level_vs_b9=sumcol(GDP+"_vs_b9"),
               signed_bg_level_vs_b9=sumcol("peacetime_level_vs_b9"),
               signed_crisis_gap_change_vs_b9=sumcol("crisis_gap_change_vs_b9"),
               signed_bg_level_vs_sq=(sumcol(GDP+"_vs_same_sq") or 0)-(sumcol(GDP+"_vs_own") or 0),
               own_above=sum(val(r,GDP+"_vs_own")>1e-7 for r in block),
               apparent_b9=sum(r["apparent_vs_b9"] for r in block),
               apparent_b10=sum(r["apparent_vs_b10"] for r in block),
               apparent_uniform=sum(r["apparent_vs_uniform"] for r in block),
               frame_switch_years=";".join(r["year"] for r,a,b in zip(block[1:],frames,frames[1:]) if a is not None and b is not None and abs(a-b)>1e-6),
               physical_clear_year=next((r["year"] for r in after if num(r,"backlog_real_trn") is not None and val(r,"backlog_real_trn")<1e-9),None),
               gdp_recovery_year=first_three(after,lambda r:val(r,"gdp_recovery_ratio")>=.99),
               household_recovery_year=first_three(after,lambda r:val(r,"household_recovery_ratio")>=.99),
               fiscal_recovery_year=first_three(after,lambda r:r["central_uncovered_need_vs_own"] is not None
                    and val(r,"central_uncovered_need_vs_own")<=.01 and val(r,"fiscal_recovery_ratio")>=-.01))
        for n in SELECT:
            q[n+"_2055"]=end.get(n)
            q[n+"_vs_uniform_2055"]=end.get(n+"_vs_uniform")
            if mode in (OFF,IMPROVED):
                q["signed_"+n+"_vs_uniform"]=sumcol(n+"_vs_uniform")
        for n in ("formation_gdp","depreciation_gdp","formation_cfc","capital_retention"):
            a=[num(r,n) for r in block if r["year"]!="2026" and num(r,n) is not None]
            q["mean_"+n]=sum(a)/len(a) if a else None
        q["supply_years"]=sum(val(r,"supply_binding")==1 for r in block)
        q["cumulative_transfer"]=sumcol("allocation_transfer")
        summary.append(q)
    for (route,mode),block in files.items():
        slices={risk:[r for r in block if r["risk_case"]==risk] for risk in RISKS}
        for risk,slice_ in slices.items():
            write(out/"Annual"/f"{route}__{mode}__{risk}.csv",slice_)
    write(out/"Series_Summary.csv",summary)
    a_rows=[]
    for (mode,k),value_a in sorted(worlds.items()):
        if mode not in (OFF,IMPROVED) or k[0]!="A":
            continue
        c=worlds.get((mode,("C",*k[1:])))
        if c is not None:
            a_rows.append(dict(mode=mode,**dict(zip(KEY,k,strict=True)),
                A_legacy_core=value_a.get("legacy_demand_core"),
                C_legacy_core=c.get("legacy_demand_core"),
                gap=val(value_a,"legacy_demand_core")-val(c,"legacy_demand_core"),
                A_inherited_price=value_a.get("inherited_core_price"),
                A_effective_price=value_a["implicit_gdp_deflator"],source=value_a["provenance"]))
    a_groups=defaultdict(list)
    for r in a_rows:
        a_groups[r["mode"],r["risk_case"],r["policy"]].append(r)
    for id_,group in a_groups.items():
        assert len(group)==30 and max(abs(r["gap"]) for r in group)>1e-7,id_
    write(out/"A_Compatibility.csv",a_rows)
    write(out/"Provenance.csv",provenance)
    if (native/"Checks.csv").is_file():
        shutil.copyfile(native/"Checks.csv",out/"Checks.csv")
    if (native/"Check_Failures.csv").is_file():
        shutil.copyfile(native/"Check_Failures.csv",out/"Check_Failures.csv")
    print("B11 annual rows",sum(m in (OFF,IMPROVED) for m,k in worlds),"sources",len(provenance))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("work","native","cache","out","ui"):
        parser.add_argument("--"+n,required=True,type=Path)
    a=parser.parse_args()
    load(a.work,a.native,a.cache,a.out,a.ui)
