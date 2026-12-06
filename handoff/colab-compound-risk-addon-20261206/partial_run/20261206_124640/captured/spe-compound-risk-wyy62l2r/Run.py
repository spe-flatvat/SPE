"""Execute the fixed SPE C4.1 economic paths with isolated risk replacements."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "Config.json").read_text())
C41 = "58d837cafb248b66ddc77248a300972ded103236"
C4_PIN = "10e49fdaf8970827918a57781a6d3bc75f896471"
AUDIT = "0311d99ee2efe96591c2f592167d5f0c742a71b9"
YEARS = range(2026,2056)


def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args])


def stage(repo,out):
    support = out / "support"
    support.mkdir(parents=True, exist_ok=True)

    def copy(pin,folder,names):
        for src,dst in names:
            (support/dst).write_bytes(git(repo,"cat-file","blob",pin+":"+folder+src))

    copy(C41,"handoff/chatgpt-c4-1-calibration-20261205/",[("Run.py","Calibration.py"),("Config.json","Config.json")])
    copy(C4_PIN,"handoff/chatgpt-c4-economic-fiscal-addon-20261205/",[(n,n) for n in ("C4.py","C4_Fiscal.py")])
    copy(AUDIT,"handoff/claude-supply-side-audit-n3-gap-20261203/Code/",[(n,n) for n in ("Runtime_Sens.py","Sens_Run.py")])
    copy("e18b87ad32d9a70d8c7b061bffb7f98b193bcf30","handoff/chatgpt-c5-addon-20261203/",[(n,n) for n in ("C5.py","C5_Config.json")])
    sys.path.insert(0,str(support))
    import C4
    draft = out/"draft"/C4.DRAFT_PATH
    draft.parent.mkdir(parents=True,exist_ok=True)
    draft.write_bytes(C4.blob(repo,C4.DRAFT,C4.DRAFT_PATH))
    return C4


def read(path):
    return json.loads(path.read_text())


def series(case, background):
    tw = CFG["taiwan"].copy()
    na = CFG["nankai"].copy()
    if case in ("TW_01","TW_10"):
        tw["loss"] = int(case[-2:])/100
    if case.startswith("TW_R"):
        tw["recovery"] = int(case[4:])
    active_tw = case in ("TAIWAN","COMPOUND") or case.startswith("TW_")
    active_na = case in ("NANKAI","COMPOUND","NANKAI_TAX","NANKAI_LEGACY")
    if case == "NANKAI_LEGACY":
        na.update(loss=.03,recovery=5)

    def loss(y,event,active):
        k = y-event["year"]
        return event["loss"]*max(0.,1-k/event["recovery"]) if active and k>=0 else 0.

    t = [loss(y,tw,active_tw) for y in YEARS]
    n = [loss(y,na,active_na) for y in YEARS]
    combined = [1-(1-a)*(1-b) for a,b in zip(t,n)]
    # Translate an intended GDP-denominated exposure into an ex-ante core
    # shock using the unshocked SQ GDP/core ratio. Output stays endogenous.
    scale = [r["Y"]/r["coreY"] for r in background] if background else [1.]*30
    multipliers = [1-d*(1 if case=="NANKAI_LEGACY" else s) for d,s in zip(combined,scale)]
    prices = [600/580]
    for y in list(YEARS)[1:]:
        prices.append(prices[-1]*(1.02+(tw["inflation_pp"] if active_tw and y==tw["year"] else 0.)))
    return dict(case=case, tw=t, na=n, combined=combined, multipliers=multipliers, prices=prices,
                inflation=[tw["inflation_pp"] if active_tw and y==tw["year"] else 0. for y in YEARS])


def install(risk):
    import Runtime_Sens as R
    import Sens_Run as S
    if risk["case"]=="CURRENT":
        return
    background = [e for e in S.EVENTS if e[1] in ("disaster","climate")] if risk["case"]!="NONE" else []
    def factors():
        return [math.prod(1-v for start,_,v in background if start==y)*m
                for y,m in zip(YEARS,risk["multipliers"])]
    S.risk_factors = factors
    S.prices_P2 = lambda: risk["prices"]
    original = R.adapt

    def adapt(source,factors,prices,growth,mode):
        lines = source.splitlines(keepends=True)
        for i,line in enumerate(lines):
            lhs = line.lstrip()
            indent = line[:len(line)-len(lhs)]
            if lhs.startswith("oil=c[") and risk["case"]=="NONE":
                lines[i] = indent+"oil=0.\n"
            if lhs.startswith("risk=oil+"):
                if risk["case"]=="NONE":
                    lines[i] = indent+"risk=0.\n"
                else:
                    lines[i] = indent+"risk=oil+("+lhs.split("+(c['exogenous_shocks']['disaster_gdp_loss']",1)[1]
                    lines[i] = lines[i].replace("risk=oil+(","risk=oil+(c['exogenous_shocks']['disaster_gdp_loss']",1)
            if lhs.startswith("inflation=.02+"):
                lines[i] = indent+f"inflation=.02+(.02 if oil else 0.)+{tuple(risk['inflation'])!r}[i]\n"
            if mode=="A" and lhs.startswith("next_coreY=coreY_anchor"):
                lines[i] = line.rstrip("\n")+f"*{tuple(risk['multipliers'])!r}[i]\n"
        return original("".join(lines),factors,prices,growth,mode)
    R.adapt = adapt


def anchor_run(out,condition,path,options):
    import C4
    import Runtime_Sens as R
    import Sens_Run as S
    install(options)
    job = out/"jobs"/f"{condition}_{path}"
    factors, growth, prices = S.risk_factors(), S.growth_path(path), S.prices_P2()
    result,sq,_ = R.run_common(out/"tree",job/"common",out/"draft",factors,
                              prices if condition=="C" else None,growth,condition)
    anchor = out/"traces"/"OFF"/f"{condition}_{path}"
    anchor.mkdir(parents=True)
    C4.dump(anchor/"common_n3.json",[[r for r in result["records"] if r["case"]==sq]])


def macro(out,condition,path,case,options):
    subprocess.run([sys.executable,"-B",__file__,"--anchor",str(out),condition,path,json.dumps(options)],check=True)
    install(options)
    # Copy the driver in scratch and route only its nested F entry through the
    # same risk overlay. The upstream C4.1 driver stays byte-identical.
    import Calibration
    Calibration.__file__ = __file__
    os.environ["SPE_RISK_OPTIONS"] = json.dumps(options)
    Calibration.worker(out,condition,path,"COMMON_05")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    repo,out=args.repo.resolve(),args.out.resolve()
    if out.is_relative_to(repo):
        parser.error("Use an output directory outside the repository")
    out.mkdir()
    C4=stage(repo,out)
    cases = CFG["main"]+CFG["sensitivity"]
    if args.smoke:
        cases=["CURRENT","BACKGROUND","COMPOUND"]
    git(repo,"worktree","add","--detach",str(out/"tree"),C4.TREE)
    try:
        for case in cases:
            dest=out/case
            dest.mkdir()
            for name in ("support","draft","tree"):
                (dest/name).symlink_to(out/name,target_is_directory=True)
            from concurrent.futures import ThreadPoolExecutor

            def run_job(job):
                c,p=job
                bg=out/"BACKGROUND"/"traces/OFF"/f"{c}_{p}"/"common_n3.json"
                options=series(case,read(bg)[0] if bg.exists() else None)
                if case=="NANKAI_TAX":
                    for branch in ("OFF","COMMON_05"):
                        source=out/"NANKAI"/"traces"/branch/f"{c}_{p}"
                        target=dest/"traces"/branch/f"{c}_{p}"
                        target.parent.mkdir(parents=True,exist_ok=True)
                        target.symlink_to(source,target_is_directory=True)
                else:
                    subprocess.run([sys.executable,"-B",__file__,"--macro",str(dest),c,p,case,json.dumps(options)],check=True)
                C4.dump(dest/f"{c}_{p}.json",options)
                print("MACRO",case,c,p,flush=True)

            jobs=[tuple(CFG["representative"])] if args.smoke or case in CFG["sensitivity"] else [
                (c,p) for c in CFG["conditions"] for p in CFG["paths"]]
            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(run_job,jobs))
    finally:
        git(repo,"worktree","remove","--force",str(out/"tree"))
    if not args.smoke:
        from Results import finish
        finish(repo,out,CFG)


if __name__=="__main__":
    if sys.argv[1] in ("--macro","--f-worker","--anchor"):
        sys.path.insert(0,str(Path(sys.argv[2])/"support"))
        import Calibration
        import C4
        if sys.argv[1]=="--macro":
            dest,c,p,case,options=sys.argv[2:]
            macro(Path(dest),c,p,case,json.loads(options))
        elif sys.argv[1]=="--anchor":
            dest,c,p,options=sys.argv[2:]
            anchor_run(Path(dest),c,p,json.loads(options))
        else:
            install(json.loads(os.environ["SPE_RISK_OPTIONS"]))
            Calibration.f_worker(*map(Path,sys.argv[2:]))
    else:
        run()
