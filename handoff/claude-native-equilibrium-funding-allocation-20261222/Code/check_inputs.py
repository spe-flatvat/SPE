"""Byte-compare every USED input with its git blob.  usage: check_inputs.py <repo> <inputs_dir> <out_csv>"""
import sys, os, subprocess, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
repo, inp, out = sys.argv[1:4]; ok = 0; rows_ = []
for tag, rel, desc in C.USED:
    commit, base = C.FIXED[tag]
    blob = subprocess.run(["/usr/bin/git", "-C", repo, "show", f"{commit}:{base}{rel}"], capture_output=True, check=True).stdout
    local = open(C.path(inp, tag, rel), "rb").read()
    same = blob == local; ok += same
    rows_.append([tag, commit, base + rel, len(local), "IDENTICAL_TO_GIT_BLOB" if same else "DIFFERENT", desc])
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["tag", "commit", "path", "bytes", "result", "desc"]); w.writerows(rows_)
print(f"{ok}/{len(C.USED)} IDENTICAL_TO_GIT_BLOB")
sys.exit(0 if ok == len(C.USED) else 1)
