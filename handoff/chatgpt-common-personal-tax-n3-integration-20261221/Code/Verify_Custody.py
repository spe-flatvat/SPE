"""Compare the published subtree to the source directory after an independent fetch."""
import csv
from hashlib import sha256
from pathlib import Path, PurePosixPath
import subprocess
import sys

repo, commit, source, prefix, receipt = sys.argv[1:]
base = Path(source)


def git(*args):
    return subprocess.check_output(["git","-C",repo,*args])


files = {p.relative_to(base).as_posix():p for p in base.rglob("*") if p.is_file()}
remote = {}
for entry in git("ls-tree","-r","-z",commit,"--",prefix).split(b"\0"):
    if not entry:
        continue
    obj,path = entry.split(b"\t",1)
    mode,kind,oid = obj.decode().split()
    assert mode=="100644" and kind=="blob"
    relative = PurePosixPath(path.decode()).relative_to(prefix).as_posix()
    remote[relative]=oid
assert files.keys()==remote.keys(), (sorted(files.keys()-remote.keys()), sorted(remote.keys()-files.keys()))
rows=[]
for name,path in sorted(files.items()):
    local=path.read_bytes()
    received=git("cat-file","blob",remote[name])
    digest=sha256(local).hexdigest()
    assert len(local)==len(received) and digest==sha256(received).hexdigest() and local==received,name
    rows.append((commit,name,len(local),digest,"GitHub commit → independent bare git fetch → cat-file blob","PASS"))
with open(receipt,"w",newline="") as out:
    w=csv.writer(out)
    w.writerow(["commit","file","bytes","sha256","source","status"])
    w.writerows(rows)
print(f"CUSTODY PASS {len(rows)}/{len(rows)} files {sum(x[2] for x in rows)} bytes {commit}")
