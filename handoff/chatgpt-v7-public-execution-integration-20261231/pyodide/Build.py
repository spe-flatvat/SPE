"""Stage the v7 Pyodide adapter with the verified prior browser distribution."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

prior, engine, overlay, target = map(lambda p: Path(p).resolve(), sys.argv[1:])
assert not target.exists(), target
candidate = engine / "m24_v7_candidate"
base = engine / "m24_v1"
sha = "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74"
assert (candidate/"config/Fixed_Dependencies.csv").read_bytes() == (base/"M22/Fixed_Dependencies.csv").read_bytes()
subprocess.run(["sha256sum","-c","--quiet","Main_Install_SHA256SUMS.txt"],cwd=candidate,check=True)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def write(name, value):
    (target/name).write_text(json.dumps(value, ensure_ascii=False, separators=(",",":"))+"\n")

prior_release = (prior / "release.json").read_bytes()
assert digest(prior_release) == "9475cae4d2a9719da8b551f2e3221ef485166c7e0b2cbccfb27ecd569eb9b83a"
old_lock = json.loads(prior_release)
for name in ("inputs.json", "runtime-lock.json", "packages.json", "experiment.js",
             "specs/FINAL50_GM_PZ_P_SQ.json"):
    data = (prior / name).read_bytes()
    assert digest(data) == old_lock["files"][name]["sha256"], name
for name, expected in {
    "worker.js": "b29edb26a487e3613d0a1b145f7a889443c9d06b4c181808ba7e9a0a611c0346",
    "verified-runtime.js": "206917404b9f402b93fe4c8d4a6e7c2a5221411176a508dbe24f6fb73122846c",
    "release.js": "ebbe286fc10ee6ba3e5e7021b32b248b86fe283caffde2b323b1b1a489c3f0cc",
}.items():
    assert digest((prior / name).read_bytes()) == expected, name
target.mkdir(parents=True)
(target / "specs").mkdir()
shutil.copytree(prior / "inputs", target / "inputs")
for name in ("worker.js", "verified-runtime.js", "release.js", "runtime-lock.json", "packages.json", "experiment.js"):
    shutil.copy2(prior / name, target / name)
for file in overlay.iterdir():
    if file.is_file():
        shutil.copy2(file,target/file.name)

# Reproduce the native setup's patch order in a disposable build directory.
from tempfile import TemporaryDirectory
manifest=json.loads((prior/"inputs.json").read_bytes())
files={name:(size,key) for name,size,key in manifest["files"] if not name.startswith(("stages/bank_cb/","official-inputs/"))}

def add(logical, source):
    data=source.read_bytes()
    key=digest(data)
    asset=target/"inputs"/key[:2]/key
    asset.parent.mkdir(exist_ok=True,parents=True)
    if not asset.exists():
        asset.write_bytes(data)
    files[logical]=(len(data),key)

with TemporaryDirectory() as temp:
    stage=Path(temp)/"bank_cb"
    shutil.copytree(base/"Runtime/bank_cb",stage)
    for patch in (base/"Retained_Collateral.patch",):
        subprocess.run(["patch","--batch","--forward","-p1"],cwd=stage,input=patch.read_bytes(),check=True,stdout=subprocess.DEVNULL)
    subprocess.run(["bash",candidate/"code/Apply.sh",stage],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(["patch","--batch","--forward","--fuzz=0","-p1"],cwd=stage,input=(candidate/"code/F_Ledger_Guard.patch").read_bytes(),check=True,stdout=subprocess.DEVNULL)
    subprocess.run(["sha256sum","-c","--quiet",candidate/"config/Runtime_SHA256SUMS.txt"],cwd=stage,check=True)
    for checksum in (candidate/"config/Runtime_SHA256SUMS.txt").read_text().splitlines():
        _, name=checksum.split(maxsplit=1)
        p=Path(name)
        add("stages/bank_cb/"+p.as_posix(),stage/p)
for asset in (candidate/"inputs").iterdir():
    add("official-inputs/"+asset.name,asset)

# Retain the browser launcher's implicit stage settings and replace every old
# explicitly selected job setting with the matching official v7 job line.
spec=json.loads((prior/"specs/FINAL50_GM_PZ_P_SQ.json").read_bytes())
def parse(line):
    return dict(word.replace("{INPUT}","/spe/official-inputs").split("=",1) for word in line.split()[2:])
[old]=[line for line in (base/"Config/Main.txt").read_text().splitlines() if line.startswith("FINAL50_GM_PZ_P_SQ ")]
[new]=[line for line in (candidate/"config/Representative.txt").read_text().splitlines() if line.startswith("ZERO_SQ ")]
case="G0_CP_FINAL50_SQ"
original=spec["env"]
explicit=parse(old)
spec["env"]={k:v for k,v in original.items() if k not in explicit}
spec["env"].update(parse(new))
spec["env"]["SPE_NATIVE_TAX_POLICY"]="SQ"
spec["env"].pop("SPE_F_REPAY_FUNDABLE",None)
spec["env"].pop("SPE_RESEARCH_FX_RECYCLE",None)
spec=json.loads(json.dumps(spec).replace("X_FINAL50_GM_PZ_P_SQ","X_ZERO_SQ"))
write("specs/"+case+".json",spec)
write("cases.json",{"engine":sha,"cases":[{"id":case,"policy":"SQ","condition":"C_NEGATIVE_M05","growth":"0","risk":"COMPOUND"}]})
write("inputs.json",{"engine":sha,"storage":"sha256","files":[[n,*v] for n,v in sorted(files.items())],"links":manifest["links"]})
metadata=["cases.json","inputs.json","packages.json","runtime-lock.json","Browser.py","experiment.js","specs/"+case+".json"]
entries={}
for name in metadata:
    data=(target/name).read_bytes()
    entries[name]={"bytes":len(data),"sha256":digest(data)}
payloads={}
for key_prefix in sorted((target/"inputs").iterdir()):
    if key_prefix.is_dir():
        for asset in sorted(key_prefix.iterdir()):
            if not asset.is_file():
                continue
            data=asset.read_bytes()
            assert asset.name==digest(data) and key_prefix.name==asset.name[:2],asset
            payloads[asset.name]=len(data)
for key, size in old_lock["inputPayloads"].items():
    assert payloads.get(key) == size, f"Missing or invalid prior payload: {key}"
write("release.json",{"schema":1,"engine":sha,"comparisonCommit":"fe09cb5fd21de88af6df832cdb941cc21f6db590","files":entries,"inputPayloads":payloads})
