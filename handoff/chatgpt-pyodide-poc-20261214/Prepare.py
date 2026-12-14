"""Prepare fixed inputs on Linux, then collect the browser dependency surface."""
import argparse
import base64
import builtins
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zlib

import Browser

HERE=Path(__file__).resolve().parent
PIN="9b687e8c56206df5f28eb7eb9b06651f74f46204"
LATEST="afa4cfd7c39bb146fc405811a3d964af48404054"
DIR="handoff/chatgpt-common-integrated-runner-20261211"
RECENT="handoff/rp024-model-integration-recalculation-20261214"
GRID="6ffd83bb2ce4944ea59690b63e93aca1f6826c40"
CASE=Browser.CASE


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(repo, output):
    repo,output=repo.resolve(),output.resolve()
    output.mkdir(parents=True)
    def git(*args):
        return subprocess.check_output(["git","-C",str(repo),*args])
    def raw(rev,path):
        return git("cat-file","blob",f"{rev}:{path}")
    def select(rev,path):
        rows=csv.DictReader(io.StringIO(raw(rev,path).decode()))
        return [r for r in rows if r["scenario"]=="candidate" and
                tuple(r[k] for k in ("condition","path","risk_case","policy"))==CASE]
    fixed=select(PIN,f"{DIR}/Stage_B/Results/Annual_candidate.csv")
    recent=select(LATEST,f"{RECENT}/Annual.csv")
    assert len(fixed)==len(recent)==30
    (output/"reference.json").write_text(json.dumps(dict(old=fixed,recent=recent),ensure_ascii=False))
    with tempfile.TemporaryDirectory() as scratch:
        root=Path(scratch)
        for name in ("Run.py","Export.py","Settings.json"):
            dest="Integrated.py" if name=="Run.py" else name
            (root/dest).write_bytes(raw(PIN,f"{DIR}/{name}"))
        source=importlib.util.spec_from_file_location("Integrated",root/"Integrated.py")
        mod=importlib.util.module_from_spec(source)
        sys.modules["Integrated"]=mod
        source.loader.exec_module(mod)
        checkpoint=root/"checkpoints"
        checkpoint.mkdir()
        compile_builtin=builtins.compile
        def capture(source,filename,*args,**kwargs):
            result=compile_builtin(source,filename,*args,**kwargs)
            if filename=="fixed GFS with public capital formation":
                (root/"Fiscal_Adapter.py").write_text(source)
            return result
        builtins.compile=capture
        try:
            model=mod.Model(repo,root,checkpoint)
            c,p,risk,_=CASE
            mode=mod.read(root/"Settings.json")["candidate"]
            options=model.options(c,p,risk,mode)
            (root/"Metadata.json").write_bytes(mod.packed(dict(frames=model.frames,options=options,mode=mode)))
            for name,before,after in (
                 ("fixed/Run.py","    subprocess.run([sys.executable,\"-B\",__file__,\"--anchor\",",
                  "    from Browser import run_child\n    run_child([sys.executable,\"-B\",__file__,\"--anchor\","),
                 ("support/Calibration.py","    subprocess.run([sys.executable,\"-B\",__file__,\"--f-worker\",",
                  "    from Browser import run_child\n    run_child([sys.executable,\"-B\",__file__,\"--f-worker\",")):
                file=root/name
                file.write_text(Browser.substitute(file.read_text(),before,after))
            sys.path.insert(0,str(root))
            constants=[root/k for k in ("fixed","support","draft","tree","fiscal-input","blobs")]
            opened=set()
            def audit(event,args):
                if event!="open" or not isinstance(args[0],(str,bytes)):
                    return
                path=Path(args[0].decode() if isinstance(args[0],bytes) else args[0])
                if not path.is_absolute():
                    path=Path.cwd()/path
                if not path.is_relative_to(root):
                    return
                clean=path.resolve()
                if any(clean.is_relative_to(folder) for folder in constants) and clean.is_file() and clean.suffix!=".pyc":
                    opened.add(clean)
            sys.dont_write_bytecode=True
            sys.addaudithook(audit)
            first=Browser.run(root,raw)
            (output/"adapter-native.json").write_text(json.dumps(first,ensure_ascii=False,indent=2)+"\n")
            includes=opened | {root/f for f in ("Integrated.py","Export.py","Metadata.json","Fiscal_Adapter.py")}
            # Capture Python import sources even where importlib opened bytecode.
            includes |= {Path(m.__file__).resolve() for m in list(sys.modules.values())
                if getattr(m,"__file__",None) and Path(m.__file__).is_absolute() and
                any(Path(m.__file__).resolve().is_relative_to(folder) for folder in constants) and
                Path(m.__file__).suffix==".py"}
            pins=[]
            bundle={}
            for file in sorted(includes):
                rel=file.relative_to(root)
                data=file.read_bytes()
                item=dict(path=str(rel),bytes=len(data),sha256=digest(data))
                if rel.parts[0] in ("tree","fiscal-input","draft"):
                    pin={"tree":GRID,"fiscal-input":model.fiscal.M20,"draft":C4_draft()}[rel.parts[0]]
                    upstream="/".join(rel.parts[1:])
                    assert raw(pin,upstream)==data
                    item.update(commit=pin,source=upstream)
                if rel.parts[0]=="blobs":
                    pin,upstream=rel.parts[1],"/".join(rel.parts[2:])
                    assert raw(pin,upstream)==data
                    item.update(commit=pin,source=upstream)
                pins.append(item)
                bundle[str(rel)]=base64.b64encode(data).decode()
            for name in ("Browser.py","index.html","worker.js","app.js"):
                shutil.copyfile(HERE/name,output/name)
            (output/"Inputs.json").write_text(json.dumps(pins,indent=2)+"\n")
            (output/"Stage_Sources.json").write_bytes(mod.packed(dict(
                integrated=PIN, runtime_worktree=GRID, gfs_worktree=model.fiscal.M20, staged_blobs=model.inputs,
                calibrated_adapter="58d837cafb248b66ddc77248a300972ded103236",
                c4_fiscal_adapter="10e49fdaf8970827918a57781a6d3bc75f896471",
                supply_audit_adapter="0311d99ee2efe96591c2f592167d5f0c742a71b9")))
            bundle["Browser.py"]=base64.b64encode((HERE/"Browser.py").read_bytes()).decode()
            data=json.dumps(bundle,separators=(",",":")).encode()
            (output/"inputs.deflate").write_bytes(zlib.compress(data,9))
            print(f"Prepared {len(bundle)} files, {sum(x['bytes'] for x in pins)} input bytes.")
        finally:
            builtins.compile=compile_builtin
            for name in ("tree","fiscal-input"):
                if (root/name).exists():
                    git("worktree","remove","--force",str(root/name))


def C4_draft():
    import C4
    return C4.DRAFT


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args=parser.parse_args()
    prepare(args.repo,args.output)
