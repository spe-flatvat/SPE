"""Byte-compare every used input with the Git blob of the fixed commit.  usage: check_inputs.py <repo> <inputs_dir> <out_csv>"""
import sys, os, csv, hashlib, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FIXED, USED, path as load
repo, inp, out = sys.argv[1:4]
G = "/usr/bin/git"
res = []
for tag, rel, role in USED:
    commit, base = FIXED[tag]
    blob = subprocess.run([G, "-C", repo, "show", f"{commit}:{base}{rel}"], capture_output=True).stdout
    p = load(inp, tag, rel); data = open(p, "rb").read()
    st = "IDENTICAL_TO_GIT_BLOB" if data == blob and len(blob) > 0 else "MISMATCH"
    res.append((commit, base + rel, len(data), hashlib.sha256(data).hexdigest(), hashlib.sha256(blob).hexdigest(), st, role))
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["commit", "path", "bytes", "sha256_used", "sha256_git_blob", "status", "role"]); w.writerows(res)
n = sum(r[5] == "IDENTICAL_TO_GIT_BLOB" for r in res); print(f"{n}/{len(res)} IDENTICAL_TO_GIT_BLOB"); sys.exit(0 if n == len(res) else 1)
