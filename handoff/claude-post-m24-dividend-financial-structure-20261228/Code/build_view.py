"""Gather runs under one naming VIEW/X_<growth>_<crisis>_<arm>_<policy> (symlinks).
usage: build_view.py M24AT_RAW B3_RAW NEW_RAW VIEW OUT_CSV
B0 = fixed M24at originals, B3 / B3CBP = candidate-selection originals (2b15039); C* = this delivery."""
import csv, os, sys
from pathlib import Path

at, b3, new, view, out = map(Path, sys.argv[1:])
view.mkdir(parents=True, exist_ok=True)
MAIN = [f"{g}_{c}_P_{p}" for g in ("GM", "G0") for c in ("PZ", "CP", "TW", "NA") for p in ("SQ", "F", "N3")]
KEY = [c for c in MAIN if c.startswith(("GM_PZ", "GM_CP"))]
rows = []


def add(arm, case, src, origin):
    g, cr, _, pol = case.split("_")
    tag = f"{g}_{cr}_{arm}_{pol}"
    ok = (src / "Kernel_ON_Annual.csv").exists()
    if ok:
        link = view / ("X_" + tag)
        if not link.is_symlink():
            os.symlink(src.resolve(), link)
    rows.append(dict(tag=tag, arm=arm, case=case, growth=g, crisis=cr, policy=pol, origin=origin,
                     source=src.name, status="AVAILABLE" if ok else "NOT_EXECUTED"))


for c in MAIN:
    add("B0", c, at / c, "REUSED_M24at")
    add("B3", c, b3 / f"B3_{c}", "REUSED_2b15039")
for c in KEY:
    add("B3CBP", c, b3 / f"B3CBP_{c}", "REUSED_2b15039")
for d in sorted(p for p in new.iterdir() if p.is_dir()):
    arm, case = d.name.split("_", 1)
    add(arm, case, d, "NEW")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader(); w.writerows(rows)
print(len(rows), "planned;", sum(r["status"] == "AVAILABLE" for r in rows), "available;",
      sum(r["origin"] == "NEW" for r in rows), "new")
