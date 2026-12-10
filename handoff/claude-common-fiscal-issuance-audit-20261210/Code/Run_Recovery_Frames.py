"""Claude 2026-12-10: fiscal-frame recovery counterfactuals through the pinned C4.1 macro worker.
Derived from Work Run.py of commit 3403c001 (handoff/chatgpt-f-fiscal-recovery-addon-20261210). With Frames_Settings.json modes R1_CAP1 and R2_CAP17 the
output is byte-identical to the Work fixed Annual.csv (control). Changes: (1) cap per year can be a frame (FIXED / GDP_LINK / REF_* / CAPOFF),
(2) deduction R1 or R2 and the cap multiplier are independent, (3) four conversions of the nominal room to the real funded amount
(LAG = Work default, CURRENT_BG, BUFFER, ITERATE), (4) extra output columns. Everything else (capital schedule, macro worker, GFS) is untouched."""
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AUDIT = "addec5990b86b8180951de594f9c6f647bc65349"
CAP = "5fa8272deacc7adc14b9229e66a8e55cc3ec73d5"
RISK = "e6419dff732f978af58eb4f2573fecd13c6c075b"
AUDIT_DIR = "handoff/claude-f-policy-transmission-audit-20261209/"
CAP_DIR = "handoff/chatgpt-capital-recovery-addon-20261207/"
RISK_DIR = "handoff/chatgpt-compound-risk-addon-20261206/"
PATHS = (("C","NEGATIVE_M05"),("C","BASE_1PCT"),("A","NEGATIVE_M05"))
POLICIES = ("SQ","F","N3")


def read_csv(raw):
    return list(csv.DictReader(io.StringIO(raw.decode())))


def write_csv(path, rows):
    with path.open("w",newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(repo, scratch, output):
    scratch.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=True)
    dependencies={}

    def source(pin,path):
        b=subprocess.check_output(["git","-C",str(repo),"show",f"{pin}:{path}"])
        dependencies[path]=dict(commit=pin,size=len(b),sha256=hashlib.sha256(b).hexdigest())
        return b

    def stage(name,b):
        (scratch/name).write_bytes(b)

    for name in ("Run.py","Config.json"):
        stage(name,source(RISK,RISK_DIR+name))
    for name in ("Capital.py","Parameters.json"):
        stage(name,source(CAP,CAP_DIR+name))
    for path in ("policies/FreedomPolicies.md","policies/FreedomPolicies_Annex.md","policies/StatusQuo.md",
                 "policies/New3linesPolicies.md","handoff/SPE_F_Provisional_Implementation_Basis_20261114.md"):
        source("8641866a9012ed76ba093542a41b0cc4a2e6009c",path)
    source(AUDIT,AUDIT_DIR+"Report.md")
    source(AUDIT,AUDIT_DIR+"Work_Implementation_Handoff.md")
    audit_source=source(AUDIT,AUDIT_DIR+"Code/Recovery_Funding.py").decode()
    func=audit_source[audit_source.index("def schedule_funded"):audit_source.index("\n\nOPT =")]
    env={}
    exec(func,env)
    funded=env["schedule_funded"]
    config=json.loads((scratch/"Parameters.json").read_bytes())
    sys.path.insert(0,str(scratch))
    from Capital import apply_options, schedule, replace_once
    import Run as upstream
    raw=upstream.series
    options=apply_options("COMPOUND",[{"Y":580,"coreY":580}]*30,raw,config)
    close_fields=("capital_close_real_trn","backlog_real_trn","repairs_real_trn","public_reconstruction_real_trn","supply_share")
    ref=schedule("COMPOUND",config,options)
    replay=funded("COMPOUND",config,options,None)
    assert all(a[k]==b[k] for a,b in zip(ref,replay,strict=True) for k in close_fields)
    diagnostics={(r["condition"],r["path"],r["policy"],int(r["year"])):r for r in read_csv(source(AUDIT,AUDIT_DIR+"Results/Recovery_Funding_Diagnostic.csv"))}
    fixed={}
    for condition in ("A","C"):
        for name in ("BACKGROUND","COMPOUND"):
            for row in read_csv(source(CAP,CAP_DIR+f"Capital_Annual_{name}_{condition}.csv")):
                fixed[condition,row["path"],row["policy"],name,int(row["year"])]=row
    assert all(float(fixed["C","NEGATIVE_M05","SQ","COMPOUND",r["year"]][k])==r[k] for r in replay for k in close_fields)
    patch=(scratch/"Run.py").read_text()
    patch=replace_once(patch,'        return original("".join(lines),factors,prices,growth,mode)',
        '        from Capital import common\n        return common(original("".join(lines),factors,prices,growth,mode),risk["capital"])')
    stage("Worker.py",patch.encode())
    model=upstream.stage(repo,scratch)
    import C4_Fiscal as fiscal
    fiscal_source=(scratch/"support/C4_Fiscal.py").read_text()
    fiscal_source=fiscal_source[fiscal_source.index("def integrate("):fiscal_source.index("def finish(")]
    fiscal_source=replace_once(fiscal_source,'if mode == "OFF" else ("N3",):','if mode == "COMMON_05" else ("N3",):')
    fiscal_source=replace_once(fiscal_source,'                    ns.update(read_macros=read_macros, apply_policy=apply_policy)', '''                    def book(rt, amounts, scope, year, c):
                        entries = apply_policy(rt, amounts, scope, year, c)
                        if scope != "CENTRAL" or c not in conds or policy != target:
                            return entries
                        macro = dataset[c,year,policy]
                        public = ledger[year-2026]["public_reconstruction_real_trn"]*macro["nominal"]/macro["real"]
                        matches = [e for e in entries if e.category=="capital_formation" and e.side=="out"]
                        assert len(matches)==1
                        return rt.build_ledger(replace(e,amount=e.amount+public)
                            if e is matches[0] else e for e in entries)
                    ns.update(read_macros=read_macros, apply_policy=book)''')
    if not (scratch/"tree").exists():
        subprocess.run(["git","-C",str(repo),"worktree","add","--detach",str(scratch/"tree"),model.TREE],check=True)
    settings=json.loads(Path(__file__).with_name("Frames_Settings.json").read_text())
    only=os.environ.get("FRAME_MODES")
    if only:
        settings["modes"]={k:v for k,v in settings["modes"].items() if k in only.split(",")}
    jobs=[(c,p,pol,m) for c,p in PATHS for pol in POLICIES for m in settings["modes"]]

    def execute(job):
        c,p,pol,mode=job
        bg=[fixed[c,p,pol,"BACKGROUND",y] for y in range(2026,2056)]
        # Fixed SQ macro anchor determines noncapital replacement, as in the original runner.
        # The original options require Y/coreY. Recover that ratio from the
        # fixed compound multiplier and recorded noncapital loss by year.
        anchor=[]
        for y in range(2026,2056):
            x=fixed[c,p,"SQ","COMPOUND",y]
            loss=float(x["noncapital_loss"])
            anchor.append(dict(Y=(1-float(x["assumed_core_multiplier"]))/loss if loss else 1.,coreY=1.))
        opt=apply_options("COMPOUND",anchor,raw,config)
        spec=settings["modes"][mode]
        def cap_at(lag):
            f=spec["frame"]
            if f=="FIXED":
                return settings["cap_nominal_trn"]*spec["multiplier"]
            if f=="CAPOFF":
                return float("inf")
            g=float(bg[lag]["nominal_gdp_trn"])
            if f=="REGIME":
                # two-regime reference band: crisis ratio while the fixed physical-only (R0 COMPOUND) backlog at the end of the previous year is positive, else normal ratio
                crisis=float(fixed[c,p,pol,"COMPOUND",2026+lag]["backlog_real_trn"])>1e-9
                ratio=settings["ref_pct_gdp"][spec["regime_crisis" if crisis else "regime_normal"]]/100
                return ratio*g*spec["multiplier"]
            ratio=settings["k0_gdp_link"] if f=="GDP_LINK" else settings["ref_pct_gdp"][f]/100
            return ratio*g*spec["multiplier"]
        rooms=[]
        for i,(y,b) in enumerate(zip(range(2026,2056),bg,strict=True)):
            # 2026 initializes the first opening reference. Subsequent years use only lagged inputs.
            lag=max(0,i-1)
            old=diagnostics[c,p,pol,2026+lag]
            close=float(old["need_background"])
            drag=float(old["crisis_nonpurchase_drag"])
            assert math.isclose(max(0.,settings["cap_nominal_trn"]-close),float(old["room_R1_cap1"]),abs_tol=2e-8)
            assert math.isclose(max(0.,settings["cap_nominal_trn"]-close-drag),float(old["room_R2_cap1"]),abs_tol=2e-8)
            room=max(0.,cap_at(lag)-close-(drag if spec["lagged_crisis_drag"] else 0.))
            rooms.append((room,float(bg[lag]["implicit_gdp_deflator"]),float(bg[i]["implicit_gdp_deflator"]),cap_at(lag),close,drag))
        defl_mode=spec.get("deflator","LAG")
        base_defl=[r[1] for r in rooms]
        def evaluate(rooms,defl):
            ledger=funded("COMPOUND",config,opt,[r[0]/d for r,d in zip(rooms,defl)])
            opt["capital"]=ledger
            for r,rm,deflator in zip(ledger,rooms,defl,strict=True):
                assert r["public_reconstruction_real_trn"]*deflator<=rm[0]+1e-9
                assert math.isclose(r["work_units"],min(r["need_work"],r["physical_limit"],float("inf") if r["funding_limit_work"]<0 else r["funding_limit_work"]),abs_tol=1e-9)
            jobdir=scratch/"jobs_out"/"_".join(job)
            compute_inputs={k:v for k,v in dependencies.items() if k.startswith((CAP_DIR,RISK_DIR,AUDIT_DIR+"Code/",AUDIT_DIR+"Results/"))}
            stamp=hashlib.sha256(json.dumps([compute_inputs,{k:v for k,v in settings.items() if k!="modes"},opt],sort_keys=True).encode()+patch.encode()).hexdigest()
            work=jobdir/stamp
            marker=work/"complete.json"
            trace=work/"traces"/"COMMON_05"/f"{c}_{p}"
            if not marker.exists():
                if work.exists():
                    work=jobdir/(stamp+"-"+str(os.getpid()))
                    marker=work/"complete.json"
                    trace=work/"traces"/"COMMON_05"/f"{c}_{p}"
                work.mkdir(parents=True)
                for name in ("support","draft","tree"):
                    (work/name).symlink_to(scratch/name,target_is_directory=True)
                with (work/"worker.log").open("w") as stream:
                    subprocess.run([sys.executable,"-B",str(scratch/"Worker.py"),"--macro",str(work),c,p,"COMPOUND",json.dumps(opt)],stdout=stream,stderr=subprocess.STDOUT,check=True)
                marker.write_text(json.dumps({name:hashlib.sha256((trace/name).read_bytes()).hexdigest() for name in ("common_n3.json","f.json")}))
            for name,digest in json.loads(marker.read_text()).items():
                assert hashlib.sha256((trace/name).read_bytes()).hexdigest()==digest
            common,_,n3=json.loads((trace/"common_n3.json").read_bytes())
            f=json.loads((trace/"f.json").read_bytes())[0]
            assert all([r["year"] for r in seq]==list(range(2026,2056)) for seq in (common,f,n3))
            fiscal_file=work/"fiscal_target.csv"
            if not fiscal_file.exists():
                from dataclasses import replace
                namespace=dict(vars(fiscal),MODES=("COMMON_05",),replace=replace,target=pol,ledger=ledger)
                def save(_repo,_out,rows,_checks,_comparison,_config):
                    write_csv(fiscal_file,[r for r in rows if r["policy"]==pol])
                namespace["finish"]=save
                exec(compile(fiscal_source,"fixed GFS with public purchase","exec"),namespace)
                namespace["integrate"](repo,work,dict(conditions=[c],paths=[p],reference_path=None))
            fiscal_rows=list(csv.DictReader(fiscal_file.open()))
            assert len(fiscal_rows)==30
            rows=[]
            for i,caprow in enumerate(ledger):
                y=caprow["year"]
                s=common[i] if pol=="SQ" else f[i] if pol=="F" else n3[i]
                real,nom=(s[a] for a in {"SQ":("Y","N"),"F":("real_gdp_trn","nominal_gdp_trn"),"N3":("real_GDP_trn","nominal_GDP_trn")}[pol])
                comparison=fixed[c,p,pol,"COMPOUND",y]
                background=float(bg[i]["real_gdp_trn"])
                if y==2026:
                    assert math.isclose(real,background,abs_tol=1e-8) and not caprow["work_units"]
                finance=fiscal_rows[i]
                assert int(finance["year"])==y and math.isclose(float(finance["real_gdp_trn"]),real,abs_tol=1e-9)
                rows.append(dict(condition=c,path=p,policy=pol,mode=mode,**caprow,room_nominal=rooms[i][0],
                    funding_reference_deflator=defl[i] if spec.get("deflator","LAG")=="LAG" else rooms[i][1],real_gdp=real,nominal_gdp=nom,
                    background_real_gdp=background,r0_real_gdp=float(comparison["real_gdp_trn"]),
                    loss_vs_background=background-real,loss_rate=1-real/background,
                    public_purchase_nominal=caprow["public_reconstruction_real_trn"]*nom/real,
                    **{k:finance[k] for k in ("consumption_real_trn","investment_real_trn","household_resource_nominal_trn","tax_revenue_trn","pb","conditional_debt","conditional_net_issuance","conditional_uncovered_accrual_need")},
                    actual_debt="N/A",gross_issuance="N/A",refinancing="N/A",
                    frame=spec["frame"],multiplier=spec["multiplier"],lagged_crisis_drag=int(spec["lagged_crisis_drag"]),deflator_mode=spec.get("deflator","LAG"),
                    cap_nominal_used=rooms[i][3],need_background_lag=rooms[i][4],crisis_drag_lag=rooms[i][5],funding_deflator_used=defl[i],
                    actual_deflator=nom/real,excess_nominal=max(0.,caprow["public_reconstruction_real_trn"]*nom/real-rooms[i][0]),
                    nominal_room_ok=int(caprow["public_reconstruction_real_trn"]*nom/real<=rooms[i][0]+1e-9)))
            return rows
        if defl_mode=="ITERATE":
            defl=list(base_defl)
            for it in range(1,settings["iterate_max"]+1):
                rows=evaluate(rooms,defl)
                excess=max(r["excess_nominal"] for r in rows)
                if excess<=1e-9:
                    break
                # monotone update: price used for conversion never below the actual current-year price of the previous iteration
                defl=[max(d,r["actual_deflator"]) for d,r in zip(defl,rows,strict=True)]
            for r in rows:
                r["iterations"]=it
                r["converged"]=int(excess<=1e-9)
        else:
            defl={"LAG":base_defl,"CURRENT_BG":[r[2] for r in rooms],"BUFFER":[r[1]*(1+spec.get("buffer",0.)) for r in rooms]}[defl_mode]
            rows=evaluate(rooms,defl)
            for r in rows:
                r["iterations"]=1
                r["converged"]=int(max(x["excess_nominal"] for x in rows)<=1e-9)
        print("completed",*job,flush=True)
        return rows

    from threading import Event, Thread
    done=Event()
    def heartbeat():
        while not done.wait(20):
            print("heartbeat: recovery macro workers active",flush=True)
    thread=Thread(target=heartbeat,daemon=True)
    thread.start()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            groups=list(pool.map(execute,jobs))
    finally:
        done.set()
    annual=[r for rows in groups for r in rows]
    assert len({tuple(r[k] for k in ("condition","path","policy","mode","year")) for r in annual})==len(jobs)*30
    write_csv(output/"Annual.csv",annual)
    summary=[]
    for rows in groups:
        last=rows[-1]
        first=rows[0]
        summary.append(dict(**{k:first[k] for k in ("condition","path","policy","mode","frame","multiplier","lagged_crisis_drag","deflator_mode")},
            gdp_2055=last["real_gdp"],backlog_2055=last["backlog_real_trn"],cumulative_loss=sum(r["loss_vs_background"] for r in rows),
            final_recovery_year=next((r["year"] for r in rows if r["year"]>2031 and r["backlog_real_trn"]<1e-8),"N/A"),
            funding_years=sum(r["funding_binding"] for r in rows),physical_years=sum(r["physical_binding"] for r in rows),
            cumulative_repairs_real=sum(r["repairs_real_trn"] for r in rows),cumulative_public_purchase_nominal=sum(r["public_purchase_nominal"] for r in rows),
            cumulative_room_nominal=sum(r["room_nominal"] for r in rows if r["room_nominal"]!=float("inf")),
            nominal_room_violations=sum(1 for r in rows if not r["nominal_room_ok"]),max_excess_nominal=max(r["excess_nominal"] for r in rows),
            iterations=first["iterations"],converged=first["converged"],
            cumulative_unfunded_work=sum(max(0.,min(r["need_work"],r["physical_limit"])-r["work_units"]) for r in rows),
            max_conditional_uncovered_accrual_need=max(float(r["conditional_uncovered_accrual_need"]) for r in rows),
            conditional_debt_2055=last["conditional_debt"]))
    write_csv(output/"Summary.csv",summary)
    (output/"Dependencies.json").write_text(json.dumps(dependencies,indent=2)+"\n")
    keys=[tuple(r[k] for k in ("condition","path","policy","mode","year")) for r in annual]
    (output/"Run_Check.json").write_text(json.dumps(dict(rows=len(annual),jobs=len(jobs),unique_keys=len(set(keys)),
        all_ledger_nominal_room_asserts_passed=True,modes=sorted(settings["modes"])),indent=2)+"\n")
    (output/"Execution.log").write_text("".join(f"{s['condition']} {s['path']} {s['policy']} {s['mode']} iterations={s['iterations']} converged={s['converged']}\n" for s in summary))

if __name__=="__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
