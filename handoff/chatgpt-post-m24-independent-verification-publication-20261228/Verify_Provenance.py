"""Read fixed and reused original bytes from the local Git object store."""
import csv, hashlib, subprocess,sys
from pathlib import Path
repo,d=map(Path,sys.argv[1:3])
candidate="2b1503947a3eb95e8ba1285eb71396b23c3f2d5f"
counts=[]
with (d/"Manifest.csv").open() as handle:
    for r in csv.DictReader(handle):
        p=d/r["path"]
        b=p.read_bytes()
        assert len(b)==int(r["bytes"]) and hashlib.sha256(b).hexdigest()==r["sha256"],p
        counts.append(p)
print("Fixed manifest entries with bytes and SHA-256 verified:",len(counts))
p=subprocess.Popen(["git","-C",repo,"cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
from collections import Counter
matched=Counter()
for x in csv.DictReader((d/"Reuse_Register.csv").open()):
    # Verify the registered bytes reachable from the snapshot. The earlier source trees
    # are identified independently by Verify_Origin_Trees.py.
    expr=candidate+":"+x["path"]
    p.stdin.write((expr+"\n").encode());p.stdin.flush()
    header=p.stdout.readline().split()
    if len(header)!=3 or header[1]!=b"blob":
        print("MISSING",x["source_commit"],x["path"]);continue
    data=p.stdout.read(int(header[2]));p.stdout.read(1)
    assert len(data)==int(x["bytes"]) and hashlib.sha256(data).hexdigest()==x["sha256"],x["path"]
    matched[x["source_commit"]]+=1
p.stdin.close()
assert p.wait()==0
print("Reusable byte records reachable from the fixed snapshot:",dict(matched))
for x in ("Manifest.csv","SHA256SUMS","Post_Fetch_Verification.md"):
    b=(d/x).read_bytes();print(x,len(b),hashlib.sha256(b).hexdigest())
