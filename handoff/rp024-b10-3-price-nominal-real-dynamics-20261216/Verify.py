"""Compare a GitHub-retrieved B10-3 commit to the independent local originals."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--repo",type=Path,required=True)
parser.add_argument("--pin",required=True)
parser.add_argument("--local",type=Path,required=True)
args=parser.parse_args()
folder="handoff/rp024-b10-3-price-nominal-real-dynamics-20261216"


def git(*cmd):
    return subprocess.check_output(["git","-C",str(args.repo),*cmd])


with (args.local/"Manifest.csv").open() as f:
    entries={item["path"]:item for item in csv.DictReader(f)}
names=set(entries)|{"Manifest.csv","SHA256SUMS.txt"}
remote=git("ls-tree","-r","--name-only",args.pin,"--",folder).decode().splitlines()
assert set(remote)=={f"{folder}/{name}" for name in names}
with (args.local/"SHA256SUMS.txt").open() as f:
    sums={name.strip():digest for digest,name in (line.split(maxsplit=1) for line in f)}
assert sums.keys()==names-{"SHA256SUMS.txt"}
for name in sorted(names):
    retrieved=git("cat-file","blob",f"{args.pin}:{folder}/{name}")
    assert retrieved==(args.local/name).read_bytes(),name
    digest=hashlib.sha256(retrieved).hexdigest()
    if name in sums:
        assert digest==sums[name],name
    if name in entries:
        assert len(retrieved)==int(entries[name]["bytes"]) and digest==entries[name]["sha256"],name
    else:
        print(f"{name}  {len(retrieved)} bytes  {digest}")
print(f"{args.pin}: {len(names)} files verified")
