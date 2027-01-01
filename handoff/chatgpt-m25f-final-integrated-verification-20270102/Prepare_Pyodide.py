from pathlib import Path
import hashlib,json,shlex
root=Path("m25final/web/simulate")
native=Path("m25final/run/stages/bank_cb")
base=Path("m25f/stage-audit/stages/official-v7")
manifest=json.loads((root/"inputs.json").read_text())
files={x[0]:x for x in manifest["files"]}
sha=lambda b:hashlib.sha256(b).hexdigest()
for p in native.glob("*.py"):
    if (base/p.name).is_file() and (base/p.name).read_bytes()==p.read_bytes():continue
    b=p.read_bytes()
    h=sha(b)
    target=root/"inputs"/h[:2]/h
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(b)
    files["stages/bank_cb/"+p.name]=["stages/bank_cb/"+p.name,len(b),h]
manifest["files"]=list(files.values())
(root/"inputs.json").write_text(json.dumps(manifest,separators=(",",":")))
spec_path=next((root/"specs").glob("*.json"))
spec=json.loads(spec_path.read_text())
job=next(s for s in Path("m25final/delivery/Executed.txt").read_text().splitlines() if s.startswith("DF_ZERO_SQ "))
for item in shlex.split(job)[2:]:
    k,v=item.split("=",1)
    if k.startswith("SPE_") and "{INPUT}" not in v:
        spec["env"][k]=v
spec_path.write_text(json.dumps(spec,separators=(",",":")))
release=json.loads((root/"release.json").read_text())
for p in [root/"inputs.json",spec_path]:
    b=p.read_bytes()
    entry=release["files"][p.relative_to(root).as_posix()]
    entry.update(sha256=sha(b),bytes=len(b))
(root/"release.json").write_text(json.dumps(release,separators=(",",":")))
contract_path=root/"public-assets.json"
contract=json.loads(contract_path.read_text())
contract["files"]={p:dict(bytes=n,sha256=h) for p,n,h in manifest["files"]}
contract_path.write_text(json.dumps(contract,separators=(",",":")))
b=contract_path.read_bytes()
release["files"]["public-assets.json"].update(bytes=len(b),sha256=sha(b))
release["inputPayloads"]={h:n for _,n,h in manifest["files"]}
(root/"release.json").write_text(json.dumps(release,separators=(",",":")))
