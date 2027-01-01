import csv
import hashlib
from pathlib import Path
import subprocess
import sys

ref = sys.argv[1]
store = Path("post-fetch.git")
root = Path("delivery")
prefix = "handoff/chatgpt-m25f-final-integrated-verification-20270102/"
git = ["git", "-C", str(store), "-c", "http.sslVerify=false"]
def git_output(*args):
    return subprocess.check_output([*git,*args])

def by_path(commit,path):
    entry=git_output("ls-tree",commit,"--",path).decode().strip()
    fields, actual = entry.split("\t")
    assert actual==path, (path,actual)
    return fields.split()[2]

rows=[]
for filename in ("Manifest.csv","Raw_Transfer.csv","Raw_Reuse.csv"):
    for rec in csv.DictReader((root/filename).open()):
        path=rec["path"]
        commit=rec.get("source_commit",ref)
        source=rec.get("source_path",prefix+path)
        rows.append((path,commit,source,int(rec["bytes"]),rec["sha256"]))
for path in ("Manifest.csv","SHA256SUMS.txt"):
    bs=(root/path).read_bytes()
    rows.append((path,ref,prefix+path,len(bs),hashlib.sha256(bs).hexdigest()))
expected={r[2] for r in rows if r[1]==ref}
commits={r[1] for r in rows}
subprocess.run([*git,"fetch","--no-tags","--filter=blob:none","--no-write-fetch-head","--stdin","origin"],input=("\n".join(sorted(commits))+"\n").encode(),check=True)
paths={p.decode() for p in git_output("ls-tree","-r","--name-only","-z",ref,"--",prefix).split(b"\0") if p}
assert expected==paths,(expected-paths,paths-expected)
# resolve independently from immutable commit trees, then fetch requested objects into the empty verifier
objects={}
for row in rows:
    objects.setdefault(by_path(row[1],row[2]),[]).append(row)
known = subprocess.check_output([*git, "cat-file", "--batch-check"], input=("\n".join(sorted(objects))+"\n").encode()).decode()
ids = [line.split()[0] for line in known.splitlines() if line.endswith(" missing")]
for start in range(0,len(ids),250):
    subprocess.run([*git,"fetch","--no-tags","--no-write-fetch-head","--stdin","origin"],input=("\n".join(ids[start:start+250])+"\n").encode(),check=True)
    print("blobs fetched",min(start+250,len(ids)),len(ids),flush=True)
results=[]
for sha, specs in objects.items():
    bs=git_output("cat-file","blob",sha)
    actual=hashlib.sha256(bs).hexdigest()
    for rel,commit,source,size,digest in specs:
        results.append((rel,commit,source,size,len(bs),digest,actual,"PASS" if size==len(bs) and digest==actual else "FAIL"))
with Path("Post_Fetch_Custody.csv").open("w",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(("path","commit","source_path","expected_bytes","actual_bytes","expected_sha256","actual_sha256","status"))
    writer.writerows(sorted(results))
for scope in (ref,"reused","all"):
    found=[r for r in results if scope=="all" or (r[1]==ref if scope==ref else r[1]!=ref)]
    print(scope,len(found),sum(r[4] for r in found),sum(r[-1]=="FAIL" for r in found),flush=True)
assert all(r[-1]=="PASS" for r in results)
