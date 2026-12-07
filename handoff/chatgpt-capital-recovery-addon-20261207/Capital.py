"""Supplementary productive-capital inventory and fixed-runtime integration."""
import json
import math
from pathlib import Path


def replace_once(source, old, new):
    if source.count(old)!=1:
        raise ValueError("Unexpected source anchor: "+old)
    return source.replace(old,new)


def schedule(case, config, options):
    p=dict(config,**config["sensitivities"].get(case,{}))
    base=p["productive_pool"]
    stock=base
    pending={"tw":0.,"na":0.}
    years={"tw":2027,"na":2031}
    active={k:any(options[k]) for k in years}
    rows=[]
    for y in range(2026,2056):
        opening=stock
        depreciation=p["depreciation"]*opening if y>2026 else 0.
        replacement=p["depreciation"]*base if y>2026 else 0.
        opening_backlog=sum(pending.values())
        # The second shock only destroys surviving productive assets.
        damage={k: max(0.,opening-depreciation)*p["damage"][k]
                if active[k] and y==years[k] else 0. for k in years}
        service_stock=opening-sum(damage.values())
        for k,v in damage.items():
            pending[k]+=v
        eligible={k:v if y>=years[k]+p["mobilization_delay"] else 0. for k,v in pending.items()}
        work_limit=p["workforce_annual"]
        material_limit=p["material_annual"]
        work=min(sum(eligible.values())/p["efficiency"],work_limit,material_limit)
        repaired=work*p["efficiency"]
        allocations={k:repaired*v/sum(eligible.values()) if repaired else 0. for k,v in eligible.items()}
        for k in years:
            pending[k]=max(0.,pending[k]-allocations[k])
        spend=work*p["cost_per_repair"]
        public=spend*p["public_share"]
        imports=spend*p["import_share"]
        displaced=min(replacement,(spend-imports)*p["displacement_share"])
        normal=replacement-displaced
        stock=opening-depreciation+normal+repaired-sum(damage.values())
        row=dict(year=y,capital_open_real_trn=opening,capital_service_real_trn=service_stock,
            capital_close_real_trn=stock,damage_tw_real_trn=damage["tw"],damage_na_real_trn=damage["na"],
            depreciation_real_trn=depreciation,normal_replacement_real_trn=normal,
            repairs_real_trn=repaired,repairs_tw_real_trn=allocations["tw"],repairs_na_real_trn=allocations["na"],
            backlog_open_real_trn=opening_backlog,backlog_real_trn=sum(pending.values()),
            backlog_tw_real_trn=pending["tw"],backlog_na_real_trn=pending["na"],
            public_reconstruction_real_trn=public,private_reconstruction_real_trn=spend-public,
            public_remaining_cost_real_trn=sum(pending.values())/p["efficiency"]*p["cost_per_repair"]*p["public_share"],
            private_remaining_cost_real_trn=sum(pending.values())/p["efficiency"]*p["cost_per_repair"]*(1-p["public_share"]),
            imported_real_trn=imports,displaced_real_trn=displaced,reconstruction_net_demand_real_trn=spend-imports-displaced,
            workforce_limit_real_trn=work_limit,material_limit_real_trn=material_limit,
            work_units=work,shared_limit_binding=int(sum(eligible.values())/p["efficiency"]>min(work_limit,material_limit)),
            both_eligible=int(all(v>0 for v in eligible.values())),
            supply_share=(service_stock/base)**p["capacity_elasticity"]-1)
        assert stock>=0 and service_stock>=0 and work<=min(work_limit,material_limit)
        assert math.isclose(opening_backlog+sum(damage.values())-repaired,row["backlog_real_trn"],abs_tol=1e-9)
        assert math.isclose(opening-depreciation+normal+repaired-sum(damage.values()),stock,abs_tol=1e-9)
        rows.append(row)
    return rows


def apply_options(case, background, original, cfg):
    override=case in cfg["sensitivities"]
    options=original("COMPOUND" if override else case,background)
    options["case"]=case
    if case in ("CURRENT","NONE","BACKGROUND"):
        return options
    rows=schedule(case,cfg,options)
    t,n=(cfg["noncapital_share"][k] for k in ("tw","na"))
    for i,row in enumerate(rows):
        residual=1-(1-options["tw"][i]*t)*(1-options["na"][i]*n)
        row["noncapital_loss"]=residual
        row["legacy_loss"]=options["combined"][i]
        options["multipliers"][i]=1-residual*(background[i]["Y"]/background[i]["coreY"])
    options["capital"]=rows
    return options


def common(source, rows):
    supply=tuple(r["supply_share"] for r in rows)
    demand=tuple(r["reconstruction_net_demand_real_trn"] for r in rows)
    source=replace_once(source,"        if p['growth_hypothesis_mode']=='EDUCATION_LEVEL':",
                        f"        supply+=coreY*{supply!r}[i]\n        if p['growth_hypothesis_mode']=='EDUCATION_LEVEL':")
    return replace_once(source,"        desired=coreY",
                        f"        finite+={demand!r}[i]\n        desired=coreY")


def stage_sources(fixed, config):
    path=fixed/"Config.json"
    rules=json.loads(path.read_bytes())
    rules["sensitivity"]=[*config["sensitivities"],"NANKAI_TAX"]
    path.write_text(json.dumps(rules))
    path=fixed/"Run.py"
    source=path.read_text()
    source=replace_once(source,"def series(case, background):","def fixed_series(case, background):")
    source=replace_once(source,"def install(risk):",'''from Capital import apply_options, common
PARAMETERS = json.loads((HERE/"Parameters.json").read_text())
def series(case, background):
    if case == "NANKAI_TAX":
        result = apply_options("NANKAI", background, fixed_series, PARAMETERS)
        result["case"] = case
        return result
    return apply_options(case, background, fixed_series, PARAMETERS)


def install(risk):''')
    source=replace_once(source,'        return original("".join(lines),factors,prices,growth,mode)',
                        '''        patched = original("".join(lines),factors,prices,growth,mode)
        return common(patched, risk["capital"]) if "capital" in risk else patched''')
    path.write_text(source)
    path=fixed/"Results.py"
    source=path.read_text()
    a=source.index('                        if out.name != "NANKAI_TAX"')
    b=source.index('                    ns.update',a)
    source=source[:a]+'''                        ratio = tax_ratio(c,path,policy,year) if out.name=="NANKAI_TAX" and c in conds and year==tax_year else 1.
                        public = public_book(out,c,path,year,dataset[c,year,policy]) if scope=="CENTRAL" and c in conds else 0.
                        return rt.build_ledger(replace(e, amount=e.amount*ratio)
                            if ratio!=1. and e.category in TAXES and e.side=="in" and e.amount is not None else
                            replace(e, amount=e.amount+public, source="SPE capital recovery direct government purchase")
                            if public and e.category=="capital_formation" and e.side=="out" else e
                            for e in entries)

'''+source[b:]
    source=replace_once(source,'            tax_year=cfg["nankai"]["year"],tax_ratio=tax_ratio)',
                        '            tax_year=cfg["nankai"]["year"],tax_ratio=tax_ratio,public_book=public_book)')
    source=replace_once(source,"from Run import C41, YEARS, git, read","from Run import C41, YEARS, git, read\nfrom Capital import public_book")
    path.write_text(source)


_PUBLIC_CACHE={}
def public_book(out,c,path,y,p):
    key=(out,c,path)
    if key not in _PUBLIC_CACHE:
        _PUBLIC_CACHE[key]=json.loads((out/f"{c}_{path}.json").read_bytes()).get("capital")
    rows=_PUBLIC_CACHE[key]
    return rows[y-2026]["public_reconstruction_real_trn"]*p["nominal"]/p["real"] if rows else 0.
