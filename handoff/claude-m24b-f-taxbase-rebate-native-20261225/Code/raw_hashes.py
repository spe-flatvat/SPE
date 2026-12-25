# Per-file bytes/SHA256 of the 85 CSV outputs of every run listed in Config/Cases.csv (raw CSVs are not stored). Usage: raw_hashes.py RUNS_DIR OUT_CSV (run from the delivery root). Python -I -B.
import os, sys, csv, hashlib
R, out = sys.argv[1:3]
tags = [r["case"] for r in csv.DictReader(open("Config/Cases.csv", encoding="utf-8"))]
w = csv.writer(open(out, "w", newline=""), lineterminator="\n"); w.writerow(["case", "file", "bytes", "sha256"]); n = 0
for t in tags:
    d = f"{R}/X_{t}"
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if f.endswith(".csv") and os.path.isfile(p):
            b = open(p, "rb").read(); w.writerow([t, f, len(b), hashlib.sha256(b).hexdigest()]); n += 1
print(n)
