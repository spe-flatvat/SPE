"""Check individual B4 originals against a commit fetched from GitHub."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import subprocess

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--repo",required=True,type=Path)
parser.add_argument("--pin",required=True)
parser.add_argument("--local",required=True,type=Path)
args=parser.parse_args()
folder="handoff/rp024-b4-social-security-transmission-20261215"


def fetched(name):
    return subprocess.check_output(["git","-C",str(args.repo),"cat-file","blob",
                                    f"{args.pin}:{folder}/{name}"])


manifest=fetched("Manifest.csv")
assert manifest==(args.local/"Manifest.csv").read_bytes()
entries=list(csv.DictReader(io.StringIO(manifest.decode())))
tree=subprocess.check_output(["git","-C",str(args.repo),"ls-tree","-r","--name-only",
                              args.pin,"--",folder]).decode().splitlines()
assert set(tree)=={folder+"/"+r["path"] for r in entries}|{folder+"/Manifest.csv"}
for r in entries:
    data=fetched(r["path"])
    assert data==(args.local/r["path"]).read_bytes(),r["path"]
    assert len(data)==int(r["bytes"]),r["path"]
    assert hashlib.sha256(data).hexdigest()==r["sha256"],r["path"]
print(f"{args.pin}  {len(entries)+1} individual files verified")
print(f"Manifest.csv  {len(manifest)} bytes  {hashlib.sha256(manifest).hexdigest()}")
