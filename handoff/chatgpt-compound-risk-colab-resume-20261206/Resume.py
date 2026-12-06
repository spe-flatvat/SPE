"""Checkpointed orchestration for the fixed SPE compound-risk runner."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid

PIN = "e6419dff732f978af58eb4f2573fecd13c6c075b"
FOLDER = "handoff/chatgpt-compound-risk-addon-20261206/"
HERE = Path(__file__).resolve().parent
DEFAULTS = json.loads((HERE/"Config.json").read_text())
TRACE = ("common_n3.json","f.json","f/F_Runtime_Trace.json","C4_Fiscal_Trace.json","C41_Index.json")
MACRO_FILES = ("options.json","anchor.json",*TRACE)
FISCAL_FILES = ("rows.json","checks.json")
C5_FILES = ("C5_Annual.csv",)
DEP_PINS = ("6ffd83bb2ce4944ea59690b63e93aca1f6826c40","235d6e78e4c57d5335a26d8abe0da9429b3462a8",
            "10e49fdaf8970827918a57781a6d3bc75f896471","58d837cafb248b66ddc77248a300972ded103236",
            "0311d99ee2efe96591c2f592167d5f0c742a71b9","e18b87ad32d9a70d8c7b061bffb7f98b193bcf30",
            "3c77eafc2073fdaba4c129164817d2f57c9421b9","f6861604ce1107a42247b6407b877f704798c744",
            "0e815dbe6d3731124f07249b6a02ae9a76b9ca8c","1239343bd128b60ecdb3ed646df88c48b739363f",
            "cd441e1c24d79ebd0ea9eb718081bf201deeed68")
FETCH_REFS = ("refs/heads/work/chatgpt-handoff","refs/heads/work/claude-handoff",
              "refs/tags/m20-baseline-20261130-source","refs/tags/m20-baseline-20261130-claude-deps")


def packed(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args])


def read(p):
    return json.loads(p.read_bytes())


def resources(path):
    mem = {}
    try:
        mem = {line.split(":")[0]:int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith(("MemTotal:","MemAvailable:"))}
    except OSError:
        pass
    cgroup = {}
    for name in ("memory.current","memory.max","memory.events","cpu.max"):
        for mount in (Path("/sys/fs/cgroup"),):
            try:
                cgroup[name]=(mount/name).read_text().strip()
            except OSError:
                pass
    return dict(cpus=os.cpu_count(),load=os.getloadavg(),ram=mem,cgroup=cgroup,
                disk_free_bytes=shutil.disk_usage(path).free)


class Progress:
    def __init__(self, local, persistent, interval):
        self.begin=time.monotonic()
        self.local,self.persistent=local,persistent
        self.interval=interval
        self.lock=threading.Lock()
        self.stop=threading.Event()
        self.state="prepare"
        self.counts=dict(macro=0,fiscal=0,c5=0)
        self.started=dict(macro=0,fiscal=0,c5=0)
        self.reused=dict(macro=0,fiscal=0,c5=0)
        self.totals={}

    def log(self,event,**info):
        with self.lock:
            row=dict(event=event,elapsed=round(time.monotonic()-self.begin,2),**info)
            line=json.dumps(row,ensure_ascii=False)
            print(line,flush=True)
            for logfile in (self.local,self.persistent):
                with logfile.open("a",encoding="utf-8") as stream:
                    stream.write(line+"\n")
                    stream.flush()

    def heartbeat(self):
        while not self.stop.wait(self.interval):
            self.log("heartbeat",stage=self.state,completed=dict(self.counts),total=self.totals,
                     resources=resources(self.local.parent))

    def done(self,stage,key,status):
        with self.lock:
            self.counts[stage]+=1
            self.reused[stage]+=status=="reused"
            n=self.counts[stage]
        self.log(status,stage=stage,key=key,completed=n,total=self.totals[stage])

    def child(self,stage,key,args):
        folder=self.local.parent/"children"
        folder.mkdir(exist_ok=True)
        path=folder/(stage+"-"+"-".join(key)+".log")
        with path.open("wb") as stream:
            proc=subprocess.Popen(args,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                while proc.poll() is None:
                    if self.stop.wait(.25):
                        raise KeyboardInterrupt
            except BaseException:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL)
                        proc.wait()
                self.log("child_interrupted",stage=stage,key=key,exit_code=proc.returncode)
                raise
        if proc.returncode:
            tail=path.read_bytes()[-5000:].decode(errors="replace")
            self.log("child_failure",stage=stage,key=key,exit_code=proc.returncode,tail=tail,
                     resources=resources(self.local.parent))
            raise subprocess.CalledProcessError(proc.returncode,args)
        self.log("child_exit",stage=stage,key=key,exit_code=proc.returncode)


class Checkpoints:
    def __init__(self, root, fingerprint, progress):
        self.root=root/fingerprint
        self.fingerprint=fingerprint
        self.progress=progress

    def resolve(self,stage,key,dependencies,names,produce,validate=lambda _:None):
        folder=self.root/stage/("--".join(key))
        spec=dict(run=self.fingerprint,stage=stage,key=list(key),dependencies=dependencies)
        if folder.exists():
            try:
                manifest=read(folder/"complete.json")
                assert manifest["spec"]==spec and manifest["status"]=="complete"
                assert set(manifest["sha256"])==set(names)
                for n in names:
                    p=folder/n
                    assert p.is_file() and not p.is_symlink() and sha(p)==manifest["sha256"][n],n
                validate(folder)
            except (OSError,ValueError,AssertionError,KeyError,TypeError) as e:
                self.progress.log("rejected_checkpoint",stage=stage,key=key,error=repr(e))
                folder.rename(folder.with_name(folder.name+".invalid-"+uuid.uuid4().hex[:8]))
            else:
                self.progress.done(stage,key,"reused")
                return folder,sha(folder/"complete.json")
        folder.parent.mkdir(parents=True,exist_ok=True)
        tmp=Path(tempfile.mkdtemp(dir=folder.parent,prefix=".writing-"))
        try:
            with self.progress.lock:
                self.progress.started[stage]+=1
            self.progress.log("start",stage=stage,key=key)
            produce(tmp)
            validate(tmp)
            hashes={n:sha(tmp/n) for n in names}
            marker=tmp/"complete.json"
            for n in names:
                with (tmp/n).open("rb") as stream:
                    os.fsync(stream.fileno())
            with marker.open("wb") as stream:
                stream.write(packed(dict(spec=spec,status="complete",sha256=hashes)))
                stream.flush()
                os.fsync(stream.fileno())
            tmp.rename(folder)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
        self.progress.done(stage,key,"committed")
        return folder,sha(folder/"complete.json")


def copyfile(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)


def prepare(repo,local,progress):
    if not (repo/".git").exists():
        repo.mkdir(parents=True,exist_ok=True)
        progress.child("prepare",("git-init",),["git","init","-q",str(repo)])
    pins=(PIN,*DEP_PINS)
    for pin in pins:
        if subprocess.run(["git","-C",str(repo),"cat-file","-e",pin+"^{commit}"],
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
            progress.child("prepare",("git-fetch",),["git","-C",str(repo),"fetch","--no-tags","--filter=blob:none",
                "https://github.com/spe-flatvat/SPE.git",*FETCH_REFS])
            break
    for pin in pins:
        git(repo,"cat-file","-e",pin+"^{commit}")
    fixed=local/"fixed"
    fixed.mkdir()
    for name in ("Run.py","Results.py","Config.json"):
        (fixed/name).write_bytes(git(repo,"cat-file","blob",PIN+":"+FOLDER+name))
    sys.path.insert(0,str(fixed))
    import Run
    root=local/"runtime"
    root.mkdir()
    model=Run.stage(repo,root)
    progress.child("prepare",("worktree",),["git","-C",str(repo),"worktree","add","--detach",str(root/"tree"),model.TREE])
    return Run,root,fixed


def execute(args,progress,local):
    run,root,fixed=prepare(args.repo,local,progress)
    import C4
    rules=run.CFG.copy()
    if args.scope=="representative":
        c,p=rules["representative"]
        rules.update(conditions=[c],paths=[p])
    signature=dict(pin=PIN,dependencies=DEP_PINS,python=platform.python_version(),os=platform.system(),
                   machine=platform.machine(),openpyxl=importlib.metadata.version("openpyxl"),scope=args.scope,
                   files={p.name:sha(p) for p in (HERE/"Resume.py",*(fixed.iterdir()))})
    checkpoint=Checkpoints(args.checkpoint,digest(packed(signature)),progress)
    cases=rules["main"]+rules["sensitivity"]
    representative=tuple(rules["representative"])
    jobs={case:([representative] if case in rules["sensitivity"] else
                [(c,p) for c in rules["conditions"] for p in rules["paths"]]) for case in cases}
    progress.totals=dict(macro=sum(map(len,jobs.values())),fiscal=len(cases),c5=len(cases))
    hashes={}
    restored={}

    def macro_job(job):
        c,p=job
        ck=case,c,p
        jobkey=f"{c}_{p}"
        bg=restored.get(("BACKGROUND",c,p))
        deps={}
        if case not in ("CURRENT","NONE","BACKGROUND"):
            deps["BACKGROUND"]=hashes["BACKGROUND",c,p]
        options=run.series(case,read(bg/"anchor.json")[0] if bg else None)
        deps["options"]=digest(packed(options))
        if case=="NANKAI_TAX":
            source=restored["NANKAI",c,p]
            deps["NANKAI"]=hashes["NANKAI",c,p]

        def validate(folder):
            if read(folder/"options.json")!=options:
                raise ValueError("risk options differ")
            annual=read(folder/"common_n3.json")
            for seq in (*annual,read(folder/"anchor.json")[0],read(folder/"f.json")[0],
                        read(folder/"f/F_Runtime_Trace.json")["years"]):
                if [r["year"] for r in seq]!=list(run.YEARS):
                    raise ValueError("macro year coverage")

        def produce(tmp):
            if case=="NANKAI_TAX":
                for name in MACRO_FILES[1:]:
                    copyfile(source/name,tmp/name)
            else:
                # Each job runs in an isolated temporary namespace. The fixed
                # checkout and immutable staged source are shared read-only.
                with tempfile.TemporaryDirectory(prefix="macro-",dir=local) as stage:
                    work=Path(stage)
                    for name in ("support","draft","tree"):
                        (work/name).symlink_to(root/name,target_is_directory=True)
                    progress.child("macro",ck,[sys.executable,"-B",str(fixed/"Run.py"),"--macro",str(work),
                                              c,p,case,json.dumps(options)])
                    for name in TRACE:
                        copyfile(work/"traces/COMMON_05"/jobkey/name,tmp/name)
                    copyfile(work/"traces/OFF"/jobkey/"common_n3.json",tmp/"anchor.json")
            (tmp/"options.json").write_bytes(packed(options))

        payload,receipt=checkpoint.resolve("macro",ck,deps,MACRO_FILES,produce,validate)
        restored[ck],hashes[ck]=payload,receipt
        dest=root/case
        for name in TRACE:
            copyfile(payload/name,dest/"traces/COMMON_05"/jobkey/name)
        copyfile(payload/"options.json",dest/(jobkey+".json"))

    def fiscal_step(integrate,repo,dest,config,collect):
        case=dest.name
        ck=(case,)
        deps={":".join((case,c,p)):hashes[case,c,p] for c,p in jobs[case]}
        if case=="NANKAI_TAX":
            deps.update({k:hashes["fiscal",k] for k in ("BACKGROUND","NANKAI")})

        def produce(tmp):
            # Capture the original driver's rows by temporarily rebinding
            # only its output callback. Financial rules and aggregation stay fixed.
            callbacks=integrate.__globals__
            original=callbacks["finish"]
            def save(repo,dest,rows,verification,comparison,config):
                (tmp/"rows.json").write_text(json.dumps(rows,allow_nan=False))
                (tmp/"checks.json").write_text(json.dumps(verification,allow_nan=False))
            callbacks["finish"]=save
            try:
                integrate(repo,dest,config)
            finally:
                callbacks["finish"]=original

        def validate(folder):
            if len(read(folder/"rows.json"))!=len(jobs[case])*90 or not read(folder/"checks.json"):
                raise ValueError("fiscal checkpoint coverage")

        payload,receipt=checkpoint.resolve("fiscal",ck,deps,FISCAL_FILES,produce,validate)
        hashes["fiscal",case]=receipt
        collect(repo,dest,read(payload/"rows.json"),read(payload/"checks.json"),[],config)

    def c5_step(out,dest):
        case=dest.name
        deps={":".join((case,c,p)):hashes[case,c,p] for c,p in jobs[case]}
        deps["config"]=sha(dest/"c5.json")
        def produce(tmp):
            progress.child("c5",(case,),[sys.executable,"-B",str(out/"support/C5.py"),"--config",
                str(dest/"c5.json"),"--raw",str(dest/"traces/COMMON_05"),"--out",str(dest/"c5")])
            copyfile(dest/"c5/C5_Annual.csv",tmp/"C5_Annual.csv")
        def validate(folder):
            import csv
            with (folder/"C5_Annual.csv").open() as stream:
                if sum(1 for _ in csv.DictReader(stream))!=len(jobs[case])*90:
                    raise ValueError("C5 coverage")
        payload,_=checkpoint.resolve("c5",(case,),deps,C5_FILES,produce,validate)
        copyfile(payload/"C5_Annual.csv",dest/"c5/C5_Annual.csv")

    try:
        progress.state="macro"
        for case in cases:
            pool=ThreadPoolExecutor(max_workers=args.parallel)
            try:
                list(pool.map(macro_job,jobs[case]))
            except BaseException:
                progress.stop.set()
                pool.shutdown(wait=True,cancel_futures=True)
                raise
            finally:
                pool.shutdown(wait=True)
            if args.stop_after==case:
                progress.log("intentional_stop",stage="macro",key=[case],exit_code=75)
                return 75
        progress.state="fiscal/c5/aggregate"
        src=(fixed/"Results.py").read_text()
        src=C4.hook(src,'        ns["integrate"](repo,dest,dict(conditions=conditions,paths=paths,reference_path=None))',
            '        fiscal_step(ns["integrate"],repo,dest,dict(conditions=conditions,paths=paths,reference_path=None),collect)')
        a=src.index('        subprocess.run([sys.executable')
        b=src.index('        for row in fixed.read_csv',a)
        src=src[:a]+'        c5_step(out,dest)\n'+src[b:]
        if args.scope=="representative":
            src=C4.hook(src,'if r["mode"]!="COMMON_05":',
                        'if r["mode"]!="COMMON_05" or r["condition"] not in cfg["conditions"]:')
            src=C4.hook(src,'len(standard)*8','len(standard)*len(cfg["conditions"])*len(cfg["paths"])')
        namespace=dict(__name__="fixed_results_resume",fiscal_step=fiscal_step,c5_step=c5_step)
        compile_source=compile(src,"fixed Results.py with resume callbacks","exec")
        exec(compile_source,namespace)
        namespace["finish"](args.repo,root,rules)
        allow={"Comparison.html","Focus_Years.csv","Cumulative.csv","Validation.json"}
        for case in cases:
            count=len(jobs[case])
            for prefix in ("Annual","C5"):
                for suffix in ([f"_{c}" for c in rules["conditions"]] if count>1 else [""]):
                    allow.add(f"{prefix}_{case}{suffix}.csv")
        files={p.name for p in (root/"deliver").iterdir()}
        if files!=allow:
            raise ValueError(("output allowlist mismatch",files^allow))
        new_output=local/"export"
        new_output.mkdir()
        for name in sorted(allow):
            copyfile(root/"deliver"/name,new_output/name)
        new_output.rename(args.output)
        return 0
    finally:
        git(args.repo,"worktree","remove","--force",str(root/"tree"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--scratch",type=Path,required=True)
    p.add_argument("--checkpoint",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--parallel",type=int,choices=(1,2,3),default=DEFAULTS["parallel"])
    p.add_argument("--scope",choices=("full","representative"),default="full")
    p.add_argument("--stop-after",help="Test only: exit 75 after the given macro case.")
    args=p.parse_args()
    for name in ("repo","scratch","checkpoint","output"):
        setattr(args,name,getattr(args,name).resolve())
    if args.output.exists():
        p.error("Choose a new output path to preserve prior deliverables")
    if any(x.is_relative_to(args.repo) for x in (args.scratch,args.checkpoint,args.output)):
        p.error("Keep run files outside the input repository")
    for x in (args.scratch,args.checkpoint,args.output.parent):
        x.mkdir(parents=True,exist_ok=True)
    lock=(args.scratch/".run.lock").open("a+")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    run_id=time.strftime("%Y%m%dT%H%M%S")+"-"+uuid.uuid4().hex[:8]
    local=args.scratch/run_id
    local.mkdir()
    logs=args.checkpoint/"logs"
    logs.mkdir(exist_ok=True)
    progress=Progress(local/"progress.jsonl",logs/(run_id+".jsonl"),DEFAULTS["heartbeat_seconds"])
    heartbeat=threading.Thread(target=progress.heartbeat,daemon=True)
    heartbeat.start()
    code=1
    try:
        progress.log("run_start",scope=args.scope,parallel=args.parallel,resources=resources(local))
        code=execute(args,progress,local)
    except KeyboardInterrupt:
        code=130
        progress.log("interrupted",stage=progress.state)
    except Exception as e:
        code=e.returncode if isinstance(e,subprocess.CalledProcessError) and e.returncode>0 else 1
        progress.log("failure",stage=progress.state,error=repr(e),traceback=traceback.format_exc(),
                     resources=resources(local))
    finally:
        progress.stop.set()
        heartbeat.join()
        progress.log("run_end",stage=progress.state,exit_code=code,started=progress.started,reused=progress.reused,
                     resources=resources(local))
    return code


if __name__=="__main__":
    sys.exit(main())
