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


def replace(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Unexpected fixed code anchor: {old!r}")
    return source.replace(old,new)


def configure(root):
    old=json.loads(pinned(root,"b111","Calibration_Candidates.json").read_text())
    candidates={r["case"]:r for r in old["cases"]}
    cases={}
    for name in (CONTROL,"initial_scope_only_nh","nonhousing_retention_normalized_K3",
                 "neutral_utilization_100","linked_envelope_at_nh_scale",NH,"all_2020_2024_envelope90"):
        r=candidates[name]
        cases[name]=dict(k=r["k0_gdp"],delta=r["delta"],cap=r["ordinary_funding_cap_prior_gdp"],
                         neutral=r["neutral_wanted_to_cap"],linked=name in (CONTROL,"linked_envelope_at_nh_scale"))
    cases["funding_only"]=dict(cases[CONTROL],cap=cases[NH]["cap"],linked=False)
    cases["nonhousing_2020_2024_envelope100"]=dict(cases[NH],neutral=1.,
        cap=candidates[NH]["formation_to_gdp_for_arithmetic"])
    order=(CONTROL,"initial_scope_only_nh","nonhousing_retention_normalized_K3","funding_only",
           "neutral_utilization_100","linked_envelope_at_nh_scale",NH,
           "nonhousing_2020_2024_envelope100","all_2020_2024_envelope90")
    return {name:cases[name] for name in order}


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


def runner(path, risk, settings, root, stage):
    source=pinned(root,"b105","Run.py").read_text()
    source=replace(source,'        selection = f\'p == {path!r} and ({risk})\'',
                   f"        risk = {('risk == '+repr(risk))!r}\n"
                   '        selection = f\'p == {path!r} and ({risk})\'')
    if settings["id"]!=CONTROL:
        lines=["        growth = stage / 'Growth.py'",
               "        growth_source = growth.read_text()"]
        lines.extend(f"        growth_source = patch(growth_source,{old!r},{new!r})"
                     for old,new in growth_patches(settings))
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
    name,route,risk,cfg=job
    tag=f"{name}__{route}__{risk}"
    out=work/"native"/tag
    stage=work/"staged"/tag
    stage.mkdir(parents=True,exist_ok=True)
    if (out/"Annual_BASE.csv").exists() and (out/"Validation.json").exists():
        return tag,0
    entry=runner(route,risk,dict(cfg,id=name),root,stage)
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
    jobs=[(name,"C_NEGATIVE_M05","BACKGROUND",cfg) for name,cfg in cases.items()]
    for name in (CONTROL,NH):
        for route,risk in (("A_NEGATIVE_M05","BACKGROUND"),("C_BASE_1PCT","BACKGROUND"),("C_NEGATIVE_M05","COMPOUND")):
            jobs.append((name,route,risk,cases[name]))
    if args.only_control:
        jobs=jobs[:1]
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
