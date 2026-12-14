"""Write or verify individual delivery files against their exact-byte manifest."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

SPECIAL={"Manifest.csv","SHA256SUMS.txt"}
def hashed(data):
    return len(data),hashlib.sha256(data).hexdigest()

def write(root):
    entries=[]
    for path in sorted(root.rglob("*")):
        relative=path.relative_to(root).as_posix()
        if path.is_file() and relative not in SPECIAL and "__pycache__" not in path.parts:
            entries.append((relative,*hashed(path.read_bytes())))
    manifest=root/"Manifest.csv"
    with manifest.open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("file","bytes","sha256"))
        w.writerows(entries)
    entries.append(("Manifest.csv",*hashed(manifest.read_bytes())))
    (root/"SHA256SUMS.txt").write_text("".join(f"{h}  {n}\n" for n,_,h in entries),encoding="utf-8")

def verify(root,repo,pin,folder):
    def git(*args):
        return subprocess.check_output(["git","-C",str(repo),*args])
    paths=git("ls-tree","-r","--name-only",pin,folder).decode().splitlines()
    expected={r["file"]:(int(r["bytes"]),r["sha256"]) for r in
              csv.DictReader((root/"Manifest.csv").open(encoding="utf-8"))}
    assert {p.removeprefix(folder+"/") for p in paths}==set(expected)|SPECIAL
    for path in paths:
        name=path.removeprefix(folder+"/")
        size,sha=hashed(git("cat-file","blob",f"{pin}:{path}"))
        assert (size,sha)==hashed((root/name).read_bytes())
        if name not in SPECIAL:
            assert (size,sha)==expected[name]
        print(f"{name}\t{size}\t{sha}\tPASS")
    print(f"CUSTODY PASS {len(paths)}/{len(paths)} {pin}")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("--repo",type=Path)
    p.add_argument("--pin")
    p.add_argument("--folder")
    a=p.parse_args()
    if a.pin:
        verify(a.directory,a.repo,a.pin,a.folder)
    else:
        write(a.directory)
