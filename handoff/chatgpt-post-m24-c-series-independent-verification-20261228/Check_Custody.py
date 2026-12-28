"""Verify workspace originals from a freshly fetched fixed Git commit."""
import csv, hashlib, subprocess, sys
from pathlib import Path
repo, root, commit = sys.argv[1:]
root = Path(root)
folder = "handoff/chatgpt-post-m24-c-series-independent-verification-20261228"
paths = {folder+"/"+p.relative_to(root).as_posix():p for p in root.rglob("*")
         if p.is_file() and "__pycache__" not in p.parts}
stored = set(subprocess.check_output(["git","-C",repo,"ls-tree","-r","--name-only",commit,"--",folder],text=True).splitlines())
assert paths.keys() == stored, (sorted(paths.keys()-stored),sorted(stored-paths.keys()))
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["fixed_commit","path","local_bytes","retrieved_bytes","local_sha256","retrieved_sha256","status"])
ok = True
for remote, p in sorted(paths.items()):
    a=p.read_bytes()
    b=subprocess.check_output(["git","-C",repo,"cat-file","blob",f"{commit}:{remote}"])
    da, db=hashlib.sha256(a).hexdigest(),hashlib.sha256(b).hexdigest()
    match=(len(a),da)==(len(b),db)
    ok=ok and match
    w.writerow([commit,remote,len(a),len(b),da,db,"MATCH" if match else "DIFFERENT"])
raise SystemExit(0 if ok else 1)
