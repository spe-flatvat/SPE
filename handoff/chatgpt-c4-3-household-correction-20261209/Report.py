"""C4.2 household outputs layered onto fixed fiscal and C5 reporting."""
import csv
import json
import math
from collections import defaultdict

from BaseReport import publish as base_publish, near, write
from Household import GRID
from Plan import plan

PUBLIC={"REPORT_ONLY","AC01_AC07"}
PATHS={("C","NEGATIVE_M05"),("C","BASE_1PCT"),("A","NEGATIVE_M05")}


def publish(repo,out,cfg,annual,bridge,audits):
    groups={}
    public=defaultdict(list)
    identities=0
    max_filtered=0.
    total_cells=0
    previous={}
    sources=[]
    for k,item in annual.items():
        c,p,case,mode,policy,y=k
        loc=(c,p,case)
        if loc not in groups:
            root=out/case/"traces/COMMON_05"/f"{c}_{p}"
            read=lambda q:json.loads((root/q).read_bytes())
            sq,parity,n3=read("common_n3.json")
            f=read("f/F_Runtime_Trace.json")["years"]
            frows=read("f.json")[0]
            factor=read("C41_Index.json")["factor"]
            cells=defaultdict(dict)
            for row in read("C4_Fiscal_Trace.json")["cells"]:
                cells[row["year"]][row["cell"]]=row
            groups[loc]=(sq,n3,f,frows,factor,cells)
        sq,n3,f,frows,factor,actual=groups[loc]
        i=y-2026
        s,t,z=sq[i],f[i],n3[i]
        trace={"SQ":s["macro_row"]["c42_household"],"F":t["hh_trace"],"N3":z["c42_household"]}[policy]
        filtered={"SQ":s["C"],"F":t["C"],"N3":float(z["GDP_C_difference_trn"])+s["C"]}[policy]
        effective=math.fsum(r[3]*r[4] for r in trace["cells"])+trace["flat_mpc"]*trace["residue"]
        near(effective,trace["effective"],"independent cell sum")
        near(math.fsum(r[3] for r in trace["cells"])+trace["residue"],trace["raw"],"cash total")
        near(math.fsum(r[3]*trace["flat_mpc"] for r in trace["cells"])+trace["flat_mpc"]*trace["residue"],
             trace["flat_mpc"]*trace["raw"],"equal MPC")
        prior=previous.get(k[:-1],0.)
        expected=(1-trace["lam"])*prior+trace["lam"]*trace["target"] if y>2026 else 0.
        near(filtered,expected,"filtered target")
        previous[k[:-1]]=filtered
        max_filtered=max(max_filtered,abs(filtered-expected))
        identities+=1
        item.update(c42_cash_input=trace["raw"],c42_cash_unallocated=trace["residue"],
                    c42_cash_allocated=trace["raw"]-trace["residue"],c42_effective_mpc=trace["effective_mpc"],
                    c42_weighted_cash=effective,c42_cell_reweighting=trace["correction"],
                    c42_consumption_target_real=trace["target"],c42_filtered_c_real=filtered,
                    c42_cell_mpc_domestic_real=trace["correction"]*trace["dom"]/trace["deflator"])

        source=trace["sources"]
        booked={k:v for k,v in source.items() if k not in
                ("gross_cash","excluded_legacy","excluded_pension","vat_replaced","in_kind_allocated")}
        near(math.fsum(booked.values()),trace["raw"],"cash sources")
        near(source["gross_cash"]-source["excluded_legacy"]-source["excluded_pension"]-
             source["vat_replaced"],trace["raw"],"cash exclusions")
        near(math.fsum(r[0] for r in trace["cells"]),source["vat"],"VAT allocation")
        sources.append(dict(condition=c,path=p,case=case,policy=policy,year=y,
                            raw=trace["raw"],calculation_residual=trace["residue"],
                            residual_excluding_separate_estate=trace["residue"]-source["estate_cash"],**source))
        if case not in PUBLIC:
            continue
        params=plan()[0][case]
        stats=GRID["stats"]
        population=s["demography"]["population"] if policy=="SQ" else frows[i]["population"] if policy=="F" else None
        uplift=params.get("uplift",1.04) if params.get("common") else 1.04
        cursor={"SQ":s["coreD"],"F":t["coreD"],"N3":sq[i]["coreD"]}[policy]
        anchor=sq[0]["coreD"]
        rows=public[case,c,p]
        local_count=0.
        for j,(x,response) in enumerate(zip(GRID["income_cells"],trace["cells"],strict=True)):
            if policy=="N3":
                src=actual[y][j]
                count,income=src["households"],src["income_yen"]
                oldtax,local,premium=(src[n] for n in ("c41_oldtax","c41_localtax","c41_premium"))
                policy_tax,saved,kind,lost=(src[n] for n in ("flat_tax_delta_trn","premium_saved_trn","in_kind_trn","EITC_removal_trn"))
            else:
                q=x["quintile"]
                count=population/stats["mean_household_size"]*x["share"]
                scale=cursor/anchor*factor[i]
                income=x["income_yen"]*scale*uplift
                oldtax=stats["income_tax_mean_paid_yen"][q]*stats["income_tax_paid_per2000"][q]/2000*scale*count/1e12
                local=stats["local_tax_mean_paid_yen"][q]*stats["local_tax_paid_per2000"][q]/2000*scale*count/1e12
                premium=stats["observed_premium_total_yen"][q]*(stats["paid_per_2000"][q]-stats["amount_unknown_per_2000"][q])/2000*scale*uplift*count/1e12
                policy_tax,saved,kind,lost=0.,0.,0.,0.
            vat,med,identified,allocated,mpc=response
            gross=count*income/1e12
            local_count+=count
            rows.append(dict(policy=policy,year=y,cell=j,quintile=x["quintile"]+1,households=round(count,3),
                income_yen=round(income,3),income_real_yen=round(income/(cursor/anchor),3),
                old_national_tax=round(oldtax,8),old_local_tax=round(local,8),old_premium=round(premium,8),
                new_tax_delta=round(policy_tax,8),premium_relief=round(saved,8),lost_eitc=round(lost,8),in_kind=round(kind,8),
                vat_cash_proxy=round(vat,8),medical_cash_proxy=round(med,8),net_cash_change=round(allocated,8),
                disposable_cash_proxy=round(gross-oldtax-local-premium+allocated,8),mpc=mpc,
                domestic_target_contribution_real=round(mpc*allocated*trace["dom"]/trace["deflator"],8)))
            total_cells+=1
        if population is not None:
            near(local_count,population/stats["mean_household_size"],"household weights")

    base_publish(repo,out,cfg,annual,bridge,audits)
    dest=out/"deliver"
    for (case,c,p),rows in public.items():
        near(len(rows),2610,"29 cells x 30 years x 3 policies")
        write(dest/f"Cells_{case}_{c}_{p}.csv",rows)
    fields=list(dict.fromkeys(k for row in sources for k in row))
    write(dest/"Cash_Sources.csv",[{k:r.get(k,"") for k in fields} for r in sources])
    path=dest/"Validation.json"
    val=json.loads(path.read_bytes())
    val.update(cell_cash_equal_mpc_and_filtered_checks=identities,maximum_filtered_error_real_trn=max_filtered,
               public_cell_rows=total_cells,public_cell_files=len(public),
               n3_attribution="Original Ctarget_sources and C_filtered_sources retained with independently recomputed cell channel and effective parameters.")
    path.write_text(json.dumps(val,indent=2,ensure_ascii=False)+"\n")
