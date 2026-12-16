"""Compare every handoff original, including both ledgers, with a fixed Git retrieval."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--repo",type=Path,required=True)
parser.add_argument("--pin",required=True)
args = parser.parse_args()
folder = Path(__file__).resolve().parent
path = f"handoff/{folder.name}"


def git(*command):
    return subprocess.check_output(["git","-C",str(args.repo),*command])


with (folder/"Manifest.csv").open() as stream:
    entries = {r["path"]:r for r in csv.DictReader(stream)}
names = set(entries) | {"Manifest.csv","SHA256SUMS.txt"}
tree = git("ls-tree","-r","--name-only",args.pin,"--",path).decode().splitlines()
assert set(tree) == {f"{path}/{name}" for name in names}
with (folder/"SHA256SUMS.txt").open() as stream:
    sums = {name.strip():digest for digest,name in (line.split(maxsplit=1) for line in stream)}
assert set(sums) == names - {"SHA256SUMS.txt"}
for name in sorted(names):
    data = git("cat-file","blob",f"{args.pin}:{path}/{name}")
    digest = hashlib.sha256(data).hexdigest()
    assert data == (folder/name).read_bytes(), name
    if name in sums:
        assert digest == sums[name], name
    if name in entries:
        assert digest == entries[name]["sha256"] and len(data) == int(entries[name]["bytes"]), name
print(f"{args.pin}: {len(names)} files verified")
