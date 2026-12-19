"""Compare the analysed B12-12 originals (SRC_DIR) with the fixed Git blobs and the delivery Manifest. Usage: Check_Inputs.py SRC_DIR REPO COMMIT OUT_CSV"""
import sys, csv, hashlib, subprocess
from pathlib import Path
src, repo, commit, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
base = "handoff/rp024-b12-12-integrated-full-series-20261219/"
used = ["Annual.csv","Investment.csv","Investment_Decision.csv","VAT.csv","Allocation.csv"]+[f"Native_Annual_{c}__BACKGROUND.csv" for c in ("A_NEGATIVE_M05","C_NEGATIVE_M05","C_BASE_1PCT")]+[f"Native_Fiscal_{c}__BACKGROUND.csv" for c in ("A_NEGATIVE_M05","C_NEGATIVE_M05","C_BASE_1PCT")]
man = {r["path"]: r["sha256"] for r in csv.DictReader((src/"Manifest.csv").open())}
rows = []
for f in used:
    d = (src/f).read_bytes(); h = hashlib.sha256(d).hexdigest()
    g = hashlib.sha256(subprocess.check_output(["git","-C",repo,"cat-file","blob",f"{commit}:{base}{f}"])).hexdigest()
    rows.append(dict(file=f, bytes=len(d), sha256=h, equals_git_blob=h==g, equals_fixed_manifest=man.get(f)==h))
with open(out,"w",newline="") as s:
    w = csv.DictWriter(s, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(all(r["equals_git_blob"] and r["equals_fixed_manifest"] for r in rows))
