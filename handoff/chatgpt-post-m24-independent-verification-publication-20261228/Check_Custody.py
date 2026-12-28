"""Verify every delivered local file against its retrieved fixed Git blob."""
import csv,hashlib,subprocess,sys
from pathlib import Path
repo,root,commit=sys.argv[1:]
root=Path(root)
prefixes={"post":"handoff/chatgpt-post-m24-independent-verification-publication-20261228",
          "rp":"handoff/rp024-v1-publication-candidates-20261227"}
w=csv.writer(sys.stdout,lineterminator="\n")
w.writerow(["fixed_commit","path","local_bytes","retrieved_bytes","local_sha256","retrieved_sha256","status"])
passed=True
for part,prefix in prefixes.items():
    local=sorted(p for p in (root/part).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    if part=="post":
        remote=subprocess.check_output(["git","-C",repo,"ls-tree","-r","--name-only",commit,"--",prefix],text=True)
        assert set(remote.splitlines())=={prefix+"/"+str(p.relative_to(root/part)) for p in local}
    for p in local:
        name=prefix+"/"+str(p.relative_to(root/part))
        want=p.read_bytes()
        got=subprocess.check_output(["git","-C",repo,"cat-file","blob",commit+":"+name])
        a,b=hashlib.sha256(want).hexdigest(),hashlib.sha256(got).hexdigest()
        status="MATCH" if len(want)==len(got) and a==b else "DIFFERENT"
        w.writerow([commit,name,len(want),len(got),a,b,status])
        passed=passed and status=="MATCH"
raise SystemExit(not passed)
