"""Resolve registered GitHub source trees without downloading unrelated data."""
import csv,json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
repo,d=map(Path,sys.argv[1:3])
base="https://api.github.com/repos/spe-flatvat/SPE/"
snapshot="2b1503947a3eb95e8ba1285eb71396b23c3f2d5f"
groups={}
for r in csv.DictReader((d/"Reuse_Register.csv").open()):
    folder="/".join(r["path"].split("/")[:3])
    groups.setdefault((r["source_commit"],folder),0)
    groups[(r["source_commit"],folder)]+=1
def api(path):
    return json.loads(subprocess.check_output(["curl","-fsS","--retry","1","--max-time","20",base+path]))
def resolve(entry):
    (commit,folder),count=entry
    ref=api("commits/"+commit)
    sha=ref["commit"]["tree"]["sha"]
    for component in folder.split("/"):
        sha=next(r["sha"] for r in api("git/trees/"+sha)["tree"] if r["path"]==component)
    local=subprocess.check_output(["git","-C",repo,"rev-parse",snapshot+":"+folder],text=True).strip()
    return dict(commit=ref["sha"],folder=folder,count=count,origin_tree=sha,snapshot_tree=local,match=sha==local)
with ThreadPoolExecutor(3) as pool:
    for item in pool.map(resolve,groups.items()): print(json.dumps(item,ensure_ascii=False))
