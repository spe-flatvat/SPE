"""Compare new OFF run CSV bytes against fixed raw B0 and earlier independent B3."""
import csv, hashlib, subprocess, sys
from pathlib import Path
runs,out=map(Path,sys.argv[1:])
base="9266075115c45552bc2f370f5f7e429e30007606"
base_dir="handoff/claude-m24at-final-credit-closure-20261227/Raw/GM_CP_P_SQ"
older=Path("post-bundle/post/Raw/B3_GM_CP_P_SQ/Independent_Raw_Hashes.csv")
expected={r["file"]:(int(r["bytes"]),r["sha256"]) for r in csv.DictReader(older.open())}
rows=[]
def digest(data):
    return len(data),hashlib.sha256(data).hexdigest()
for arm in ("OFF","OFF_PUBLISHED_ENV","OFF3"):
    root=runs/("X_"+("OFF" if arm=="OFF_PUBLISHED_ENV" else arm)+"_GM_CP_P_SQ")
    files={p.name:p for p in root.glob("*.csv")}
    if not files:
        continue
    if arm=="OFF":
        names=subprocess.check_output(["git","-C","spe","ls-tree","--name-only",f"{base}:{base_dir}"],text=True).splitlines()
        ref={n:digest(subprocess.check_output(["git","-C","spe","cat-file","blob",f"{base}:{base_dir}/{n}"])) for n in names if n.endswith(".csv")}
    elif arm=="OFF_PUBLISHED_ENV":
        baseline=Path("post-notebook-test/runtime/runs/X_GM_CP_P_SQ")
        ref={p.name:digest(p.read_bytes()) for p in baseline.glob("*.csv")}
    else:
        ref=expected
    for n in sorted(set(files)|set(ref)):
        a=digest(files[n].read_bytes()) if n in files else (None,None)
        b=ref.get(n,(None,None))
        rows.append((arm,n,*a,*b,"MATCH" if a==b else "DIFFERENT" if a[0] and b[0] else "MISSING"))
with (out/"OFF_Regression.csv").open("w",newline="") as file:
    w=csv.writer(file,lineterminator="\n")
    w.writerow(["case","file","actual_size","actual_sha256","fixed_size","fixed_sha256","status"])
    w.writerows(rows)
