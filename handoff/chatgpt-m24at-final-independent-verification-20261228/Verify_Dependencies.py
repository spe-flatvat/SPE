"""Verify fixed manifests and original M22 pins from Git blobs."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

pkg, repo, at, out = map(Path, sys.argv[1:])
n=0
with (out/"M22_Dependencies.csv").open("w",newline="") as handle:
    writer=csv.writer(handle)
    writer.writerow(["commit","path","bytes","sha256","status"])
    for row in csv.DictReader((pkg/"Fixed_Dependencies.csv").open()):
        ref,path=row["source_commit"],row["source_path"]
        b=subprocess.check_output(["git","-C",repo,"cat-file","blob",ref+":"+path])
        hs=hashlib.sha256(b).hexdigest()
        status = "MATCH" if len(b)==int(row["bytes"]) and hs==row["sha256"] else "DIFFERENT"
        writer.writerow([ref,path,len(b),hs,status])
        assert status=="MATCH", path
        n+=1
count=0
for r in csv.DictReader((at/"Manifest.csv").open()):
    p=at/r["path"]
    with p.open("rb") as f:
        h=hashlib.file_digest(f,"sha256").hexdigest()
    assert p.stat().st_size==int(r["bytes"]) and h==r["sha256"], p
    count+=1
print("M22 dependencies matched",n)
print("M24at manifest entries matched",count)
for name in ("Manifest.csv","SHA256SUMS","Erratum.md","Config/Public_Candidate_Profile.json"):
    b=(at/name).read_bytes()
    print(name,len(b),hashlib.sha256(b).hexdigest())
