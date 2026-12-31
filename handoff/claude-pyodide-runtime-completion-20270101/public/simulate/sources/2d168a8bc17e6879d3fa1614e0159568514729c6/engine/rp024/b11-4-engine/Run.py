"""Execute the pinned native OFF model with scoped capital sensitivities."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys

from Fetch import pinned, prepare

HERE=Path(__file__).resolve().parent
CONTROL="B10_control"
NH="nonhousing_2020_2024_envelope90"
IMPROVED="B113_reallocation"
OFF="B113_uniform"
B112_PIN="a590a95ce94869bcc0b5464014f6e32b1f08e4df"
B112_DIR="handoff/rp024-b11-2-capital-sensitivity-20261217"


def replace(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Unexpected fixed code anchor: {old!r}")
    return source.replace(old,new)


def configure(root):
    from Fetch import fetch
    table=json.loads(fetch(root,B112_PIN,B112_DIR+"/Cases.json").read_text())
    return {IMPROVED:table[NH],OFF:table[NH]}


def growth_patches(a):
    k=a["k"]
    neutral=a["neutral"]
    cap=a["cap"]
    return [
        ("INITIAL_CAPITAL = 3. * INITIAL_OUTPUT",f"INITIAL_CAPITAL = {k!r} * INITIAL_OUTPUT"),
        ("DEPRECIATION = .05",f"DEPRECIATION = {a['delta']!r}"),
        ("NORMAL_FINANCE_SHARE = DEPRECIATION * INITIAL_CAPITAL / INITIAL_OUTPUT",
         "NORMAL_FINANCE_SHARE = DEPRECIATION * INITIAL_CAPITAL / INITIAL_OUTPUT" if a["linked"]
         else f"NORMAL_FINANCE_SHARE = {cap!r}"),
        ("RESERVE_SHARE = .10",f"RESERVE_SHARE = {(.1 if neutral==.9 else 1-neutral)!r}"),
        ("        baseline = state[\"ordinary_finance\"]\n        # Reserve",
         "        baseline = state[\"ordinary_finance\"]\n"
         "        state['b11_preexisting_demand_envelope'] = "
         "(.15 * self.previous_output if year != 2026 else 0.)\n        # Reserve"),
        ("demand_shift=authorized-baseline","demand_shift=authorized-state['b11_preexisting_demand_envelope']"),
        ("demand_shift=authorized-state[\"ordinary_finance\"]",
         "demand_shift=authorized-state['b11_preexisting_demand_envelope']"),
    ]


def allocation_patches():
    module=(HERE/"Allocation.py").read_text()
    return [
        ("class Production:",module+"\n\nclass Production:"),
        ("        realized = available*fill", """        uniform = available*fill
        ordinary = max(0.,state["ordinary_finance"] - state["displaced"]) if not initial else 0.
        wear = DEPRECIATION*self.capital if not initial else 0.
        work=self.options["capital"][state["year"]-2026].get("work_units",0.)
        transfer, donor, ordinary_delivered = allocate(output,fill,available,
            ordinary,wear,state.get("consumption_increment",0.),work)
        realized = uniform+transfer
        state.update(uniform_formation=uniform, allocation_transfer=transfer,
            allocation_donor=donor, ordinary_preallocation_delivered=ordinary_delivered,
            ordinary_identifiable_orders=min(available,ordinary), allocation_protected_work=work,
            allocation_consumption_debit=transfer, uniform_delivery_ratio=fill,
            allocation_policy_net_orders=sum(orders))"""),
        ("        production.close(production_state,(I,),desired,Y,b5_state)",
         "        production_state['consumption_increment']=C\n"
         "        production.close(production_state,(I,),desired,Y,b5_state)"),
        ("   production.close(production_state,(I,privI,pubI),z['desired'],Y,b5_state)",
         "   production_state['consumption_increment']=C-t['C']\n"
         "   production.close(production_state,(I,privI,pubI),z['desired'],Y,b5_state)"),
    ]


def runner(path, risks, settings, root, stage):
    source=pinned(root,"b105","Run.py").read_text()
    source=replace(source,'        selection = f\'p == {path!r} and ({risk})\'',
                   f"        risk = {('risk in '+repr(tuple(risks)))!r}\n"
                   '        selection = f\'p == {path!r} and ({risk})\'')
    if settings["id"]!=CONTROL:
        lines=["        growth = stage / 'Growth.py'",
               "        growth_source = growth.read_text()"]
        lines.extend(f"        growth_source = patch(growth_source,{old!r},{new!r})"
                     for old,new in growth_patches(settings)+(allocation_patches() if settings["id"]==IMPROVED else []))
        lines.append("        growth.write_text(growth_source)")
        injection="\n".join(lines)+"\n"
        source=replace(source,"        code = entry.read_text()",
            "        code = entry.read_text()\n"
            "        anchor_growth = '        # Embed the hook'\n"
            "        if code.count(anchor_growth) != 1:\n"
            "            raise ValueError('fixed staging hook missing')\n"
            f"        code = code.replace(anchor_growth, {injection!r} + anchor_growth)")
    entry=stage/"Native_Entry.py"
    entry.write_text(source)
    return entry


def run_job(root, work, trees, job):
    name,route,risks,cfg=job
    tag=f"{name}__{route}"
    out=work/"native"/tag
    stage=work/"staged"/tag
    stage.mkdir(parents=True,exist_ok=True)
    if (out/"Annual_BASE.csv").exists() and (out/"Validation.json").exists():
        return tag,0
    entry=runner(route,risks,dict(cfg,id=name),root,stage)
    env=dict(os.environ,SPE_FIXED_BLOBS=str(root),PYTHONDONTWRITEBYTECODE="1",
             SPE_FIXED_TREES=str(trees),SPE_B11_STAGE=str(stage),PATH=str(HERE)+os.pathsep+os.environ["PATH"])
    with (stage/"Execution.log").open("w") as log:
        p=subprocess.run([sys.executable,"-B",str(entry),"--repo",str(work),"--scratch",str(stage/"exec"),
            "--out",str(out),"--path",route,"--mode","OFF"],stdout=log,stderr=subprocess.STDOUT,env=env)
    return tag,p.returncode


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--trees",type=Path,required=True)
    parser.add_argument("--workers",type=int,default=5)
    parser.add_argument("--only-control",action="store_true")
    parser.add_argument("--skip-prepare",action="store_true")
    args=parser.parse_args()
    root,work=args.cache.resolve(),args.work.resolve()
    if not args.skip_prepare:
        prepare(root)
    cases=configure(root)
    jobs=[(name,route,risks,cases[name]) for name,route,risks in [
        (OFF,"C_NEGATIVE_M05",("BACKGROUND","TAIWAN","NANKAI")),
        (IMPROVED,"C_NEGATIVE_M05",("BACKGROUND","TAIWAN","NANKAI")),
        (OFF,"C_BASE_1PCT",("TAIWAN","NANKAI","COMPOUND")),
        (IMPROVED,"C_BASE_1PCT",("TAIWAN","NANKAI","COMPOUND")),
        (OFF,"A_NEGATIVE_M05",("TAIWAN","NANKAI","COMPOUND")),
        (IMPROVED,"A_NEGATIVE_M05",("BACKGROUND","TAIWAN","NANKAI","COMPOUND"))]]
    if args.only_control:
        jobs=jobs[:2]
    work.mkdir(parents=True,exist_ok=True)
    (work/"Jobs.json").write_text(json.dumps({f"{n}__{r}":a for n,r,a,_ in jobs},indent=2)+"\n")
    work.mkdir(parents=True,exist_ok=True)
    (work/"Cases.json").write_text(json.dumps(cases,indent=2)+"\n")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run_job,root,work,args.trees.resolve(),job) for job in jobs]
        results=[future.result() for future in as_completed(futures)]
    for tag,code in results:
        print(tag,code,flush=True)
    return any(code for _,code in results)


if __name__=="__main__":
    sys.exit(main())
