#!/usr/bin/env python3
"""M24ae run-level checks. usage: python3 -I -B checks.py RUNS_DIR JOBS_DIR OUT_DIR GUARD_LOG
Appends C01/C16/C17 to Results/Checks.csv and writes Results/Raw_Run_Hashes.csv."""
import csv, hashlib, sys
from pathlib import Path

RUNS, JOBS, OUT, GUARD = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows = list(csv.DictReader(open(OUT / "Results/Checks.csv")))
rows = [r for r in rows if r["id"] not in ("C01", "C16", "C17")]
def add(i, check, value, tol, ok):
    rows.append(dict(id=i, check=check, value=value, tolerance=tol, result="PASS" if ok else "FAIL"))
notes = []
differ = total = 0
for ref, new in (("AD_SQ", "AE_OFFQ"), ("AD_SF", "AE_OFFF"), ("AD_SN", "AE_OFFN")):
    a = RUNS / ("X_" + ref); b = RUNS / ("X_" + new)
    names = sorted(str(p.relative_to(a)) for p in a.rglob("*.csv"))
    assert names == sorted(str(p.relative_to(b)) for p in b.rglob("*.csv")), (ref, new, "file set")
    total += len(names); differ += sum((a / n).read_bytes() != (b / n).read_bytes() for n in names)
add("C01", f"both switches OFF: CSV files differing from M24ad SQ/F/N3 ({total} compared)", differ, 0, differ == 0)
env = {l.split()[0]: l.split()[2:] for f in ("first.txt", "rest.txt") for l in (JOBS / f).read_text().splitlines()}
bad = [e for t in ("AE_OFFQ", "AE_SQV") for e in env[t] if e.startswith(("SPE_F_", "SPE_N3_", "SPE_LABOR_SENS"))]
add("C16", "SQ jobs carry no F-only, N3-only or labor-sensitivity switch (count)", len(bad), 0, not bad)
msg = "SPE_LABOR_SENS=N3_AGE_BOUND applies to N3 with SPE_N3_PENSION_AGE only"
hit = msg in GUARD.read_text(errors="replace")
add("C17", "labor sensitivity on SQ stops with an error (guard)", int(hit), 1, hit)
rows.sort(key=lambda r: r["id"])
with open(OUT / "Results/Checks.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "check", "value", "tolerance", "result"], lineterminator="\n"); w.writeheader(); w.writerows(rows)
with open(OUT / "Results/Raw_Run_Hashes.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["run", "file", "bytes", "sha256"])
    for t in ("AE_OFFQ", "AE_OFFF", "AE_OFFN", "AE_SQV", "AE_SFV", "AE_SNV", "AE_SNL", "AE_SNVL"):
        d = RUNS / ("X_" + t)
        for p in sorted(d.rglob("*.csv")):
            w.writerow([t, str(p.relative_to(d)), p.stat().st_size, sha(p)])
print(sum(r["result"] == "PASS" for r in rows), "PASS /", len(rows))
