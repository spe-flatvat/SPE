"""Self-retrieval check: every file listed in B9 Fixed_Inputs.json is read from the Git object of its fixed Commit and compared (bytes, SHA-256)."""
import hashlib, json, subprocess, sys, csv
from pathlib import Path
B9, REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
fx = json.loads((B9 / "Fixed_Inputs.json").read_text())
rows = []
for ref in fx:
    for f in ref["files"]:
        try:
            b = subprocess.check_output(["git", "-C", str(REPO), "cat-file", "blob", f"{ref['commit']}:{f['path']}"], stderr=subprocess.STDOUT)
            h = hashlib.sha256(b).hexdigest(); n = len(b)
            st = "OK" if (h == f["sha256"] and n == f["bytes"]) else "MISMATCH"
        except subprocess.CalledProcessError as e:
            h, n, st = "", 0, "MISSING"
        rows.append(dict(reference=ref["reference"], commit=ref["commit"], path=f["path"], listed_bytes=f["bytes"], actual_bytes=n, listed_sha256=f["sha256"], actual_sha256=h, status=st))
with open(OUT / "Fixed_Inputs_Verification.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
from collections import Counter
print(Counter(r["status"] for r in rows), len(rows), "files,", len(fx), "references")
for r in rows:
    if r["status"] != "OK": print(r["status"], r["reference"], r["path"])
