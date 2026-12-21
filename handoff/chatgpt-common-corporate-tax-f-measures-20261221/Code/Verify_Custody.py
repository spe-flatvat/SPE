"""Compare the exactly named delivery tree against local bytes in a fresh fetched bare repo."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

repo, commit, prefix, folder = sys.argv[1:]
root = Path(folder)

def git(*args):
    return subprocess.check_output(["git","-C",repo,*args])

local = {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}
remote = {p.decode().removeprefix(prefix + "/") for p in
          git("ls-tree","-rz","--name-only",commit,"--",prefix).split(b"\0") if p}
if set(local) != remote:
    raise ValueError((sorted(set(local)-remote), sorted(remote-set(local))))
with (root/"Manifest.csv").open(newline="",encoding="utf-8") as f:
    manifest = {row["path"]: row for row in csv.DictReader(f)}
assert set(manifest) == set(local)-{"Manifest.csv","SHA256SUMS.txt"}
writer = csv.writer(sys.stdout)
writer.writerow(["path","local_bytes","fetched_bytes","local_sha256","fetched_sha256","status"])
for path, file in sorted(local.items()):
    original = file.read_bytes()
    fetched = git("cat-file","blob",f"{commit}:{prefix}/{path}")
    local_digest, remote_digest = (hashlib.sha256(b).hexdigest() for b in (original,fetched))
    if path in manifest:
        assert int(manifest[path]["bytes"]) == len(original)
        assert manifest[path]["sha256"] == local_digest
    assert len(original) == len(fetched) and local_digest == remote_digest, path
    writer.writerow([path,len(original),len(fetched),local_digest,remote_digest,"MATCH"])
