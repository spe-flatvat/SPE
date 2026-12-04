"""Replay the fixed November 29 SPE baseline into a fresh directory."""
import argparse
import contextlib
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
HOUSE_SOURCE = "5f5443d168c9225b33e7d7c85ae6e7d119054f4a"
HOUSE_RUNTIME = "handoff/chatgpt-f-hyper-depreciation-retained-earnings-20261123/Runtime_Sources.json"
HOUSE_REPLAY = "handoff/chatgpt-f-distribution-fiscal-integration-20261123/stage1-distribution/"
GG = "GENERAL_GOVERNMENT"


def digest(data):
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


class Baseline:
    def __init__(self, root, output, work, stack):
        self.root, self.output, self.work, self.stack = root, output, work, stack
        self.git_path = shutil.which("git")
        if self.git_path is None:
            raise RuntimeError("Git is required")
        self.routes, self.inputs, self.results = {}, {}, {}
        self.stage = ""
        self.routes_path = work/"routes.json"
        self.trace = work/"trace.jsonl"
        self.bin = work/"bin"
        self.bin.mkdir()
        shim = self.bin/"git"
        shim.write_text("#!"+sys.executable+"\n"+(HERE/"GitRead.py").read_text(encoding="utf-8"), encoding="utf-8")
        shim.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.bin)+os.pathsep+os.environ["PATH"],
                        SPE_REAL_GIT=self.git_path, SPE_REPLAY_ROUTES=str(self.routes_path),
                        SPE_REPLAY_TRACE=str(self.trace), PYTHONDONTWRITEBYTECODE="1")

    def git(self, *args, check=True):
        return subprocess.run([self.git_path,"-C",str(self.root),*args],check=check,capture_output=True)

    def raw(self, ref, path, usage):
        data = self.git("show",f"{ref}:{path}").stdout
        info = self.inputs.setdefault((ref,path), dict(commit=ref,path=path,location=f"git:{ref}:{path}",
                                                        kind="fixed_original",**digest(data),users=set(),uses=set()))
        info["users"].add(self.stage)
        info["uses"].add(usage)
        return data

    def copy(self, ref, source, target):
        data = self.raw(ref,source,"materialized")
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        return data

    def checkout(self, ref):
        target = self.work/f"tree-{ref[:12]}"
        self.git("worktree","add","--detach",str(target),ref)
        self.stack.callback(self.git,"worktree","remove","--force",str(target))
        return target

    def spawn(self, args):
        logfile = self.output/f"{self.stage}.log"
        with logfile.open("ab") as stream:
            return subprocess.run([sys.executable,"-B",*map(str,args)],env=self.env,
                                  stdout=stream,stderr=subprocess.STDOUT).returncode

    def household(self, ref, folder, code, out):
        dependencies = json.loads(self.raw(ref,folder+"/stage1-benefits-burdens/Dependencies.json","runtime_manifest"))
        for item in dependencies["fixed_dependencies"]:
            path = item["path"]
            if path.startswith(("handoff/chatgpt-f-middle-income-financing-","handoff/chatgpt-f-income-calibration-",
                                "handoff/chatgpt-f-distribution-fiscal-integration-")):
                data = self.copy(item["ref"],path,code.parent/Path(path).relative_to("handoff"))
                if digest(data) != {"size":item["size"],"sha256":item["sha256"]}:
                    raise ValueError(f"Household code/input mismatch: {path}")
        prep = self.work/"household-runtime"
        prior, runtime, native = prep/"prior", prep/"runtime", prep/"native"
        manifest = self.copy(HOUSE_SOURCE,HOUSE_RUNTIME,prior/"Runtime_Sources.json")
        for item in json.loads(manifest):
            data = self.copy(item["ref"],item["fixed_path"],runtime/item["path"])
            if digest(data) != {"size":item["size"],"sha256":item["sha256"]}:
                raise ValueError(f"Household dependency mismatch: {item['fixed_path']}")
        for filename in ("Replay.py","Dependencies.json","Common.py"):
            self.copy(HOUSE_SOURCE,HOUSE_REPLAY+filename,prep/filename)
        if self.spawn([prep/"Replay.py",runtime,prior,native]):
            raise RuntimeError("Household native runtime replay failed")
        return self.spawn([code/"stage4-integrated/Run.py",runtime,native,out])

    def run_stage(self, stage, ref, suffix, checkout=None):
        self.stage = stage
        folder = "handoff/chatgpt-"+suffix
        code = self.work/"runners"/stage
        out = self.output/stage
        out.mkdir()
        rec = self.results[stage] = dict(commit=ref,folder=folder,
            checkout=checkout or self.checkout_default,files=[],feeds=[])
        files = self.git("ls-tree","-r","--name-only",ref,"--",folder).stdout.decode().splitlines()
        write_json(self.routes_path,self.routes)
        self.trace.write_text("",encoding="utf-8")
        try:
            for name in files:
                if Path(name).suffix == ".py" or name == folder+"/Config.json":
                    self.copy(ref,name,code/Path(name).relative_to(folder))
            root = self.checkout(checkout) if checkout else self.active_checkout
            rc = self.household(ref,folder,code,out) if stage=="household" else self.spawn(
                [code/"Run.py","--root",root,"--outdir",out])
            if rc:
                log = (self.output/f"{stage}.log").read_text(encoding="utf-8",errors="replace").splitlines()
                rec["error"] = "\n".join(log[-12:]).replace(str(self.work),"<temporary>").replace(str(self.output),"<output>")
            rec["status"] = "PASS_RUN" if not rc else "STOP"
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
            rec.update(status="STOP",error=str(exc).replace(str(self.work),"<temporary>"))
        feeds = set()
        for commit,path,usage in {tuple(json.loads(line)) for line in self.trace.read_text().splitlines()}:
            try:
                self.raw(commit,path,usage)
            except subprocess.CalledProcessError:
                rec.setdefault("unavailable_fixed_reads",[]).append(f"{commit}:{path}")
            if usage == "regenerated":
                feeds.add(f"{commit}:{path}")
        rec["feeds"] = sorted(feeds)
        rec["checkout_inputs"] = self.checkout_inputs(rec["checkout"])
        for generated in sorted(p for p in out.rglob("*") if p.is_file()):
            relative = generated.relative_to(out).as_posix()
            path = folder+"/"+relative
            if path not in files:
                continue
            old = self.raw(ref,path,"output_reference")
            new = generated.read_bytes()
            rec["files"].append(dict(path=relative,exact=new==old,regenerated=digest(new),reference=digest(old)))
            if new==old and rec["status"]=="PASS_RUN":
                self.routes[f"{ref}:{path}"] = str(generated)
        if rec["status"] == "PASS_RUN":
            rec["status"] = "PASS_BYTE_MATCH" if rec["files"] and all(f["exact"] for f in rec["files"]) else "REVIEW_DIFFERENCES"
        print(stage,rec["status"],sum(f["exact"] for f in rec["files"]),len(rec["files"]),len(feeds),flush=True)

    def checkout_inputs(self, ref):
        return dict(commit=ref,tree=self.git("rev-parse",ref+"^{tree}").stdout.decode().strip(),
                    location="detached fixed worktree")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--outdir",type=Path,required=True)
    args = parser.parse_args()
    root, output = args.root.resolve(), args.outdir.resolve()
    if output.is_relative_to(root):
        parser.error("Use a new output directory outside the checkout")
    output.mkdir(parents=True,exist_ok=False)
    stages = json.loads((HERE/"Stages.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="spe-baseline-") as tmp, contextlib.ExitStack() as stack:
        task = Baseline(root,output,Path(tmp),stack)
        task.checkout_default = stages[-1][1]
        task.active_checkout = task.checkout(task.checkout_default)
        for row in stages:
            task.run_stage(*row)
        receipts = [dict(r,users=sorted(r["users"]),uses=sorted(r["uses"]))
                    for _,r in sorted(task.inputs.items())]
        write_json(output/"Dependencies.json",receipts)
        total = sum(len(r["files"]) for r in task.results.values())
        matched = sum(f["exact"] for r in task.results.values() for f in r["files"])
        validation = dict(status="PASS" if all(r["status"]=="PASS_BYTE_MATCH" for r in task.results.values())
                          else "PARTIAL",files_compared=total,files_exact=matched,stages=task.results)
        comparison = output/"comparison/Annual_Comparison.csv"
        if comparison.is_file():
            with comparison.open(encoding="utf-8",newline="") as stream:
                annual = list(csv.DictReader(stream))
            validation["main_case_years"] = sum(r["scope"]==GG for r in annual)
            validation["comparison_C_2055_full_precision"] = {
                r["policy"]:{k:r[k] for k in ("real_gdp_trn","pb","conditional_debt")}
                for r in annual if (r["condition"],r["year"],r["scope"])==("C","2055",GG)}
        write_json(output/"Validation.json",validation)
        return int(validation["status"]!="PASS")


if __name__ == "__main__":
    sys.exit(main())
