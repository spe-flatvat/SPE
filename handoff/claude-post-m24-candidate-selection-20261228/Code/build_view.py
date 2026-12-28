"""Gather the runs of the B0-B4 comparison (new and reused) under one naming: VIEW/X_<growth>_<crisis>_<arm>_<policy> (symlinks).
usage: build_view.py M24AT_RAW PREV_RAW DIAG_RAW NEW_RAW VIEW OUT_CSV
M24AT_RAW = fixed M24at originals, PREV_RAW = A-1..A-3 delivery 0ca39fd4, DIAG_RAW = policy-symmetry investigation 496e5c84."""
import csv, os, sys
from pathlib import Path

at, prev, diag, new, view, out = map(Path, sys.argv[1:])
view.mkdir(parents=True, exist_ok=True)
MAIN = [f"{g}_{c}_P_{p}" for g in ("GM", "G0") for c in ("PZ", "CP", "TW", "NA") for p in ("SQ", "F", "N3")]
KEY = [c for c in MAIN if c.startswith(("GM_PZ", "GM_CP"))]
PLAN = []   # (arm, case, source dir, origin)


def add(arm, case, src, origin):
    PLAN.append((arm, case, src, origin))


for c in MAIN:
    add("B0", c, at / c, "REUSED_M24at")
    for arm, old in (("B1", "DIVO"), ("B2", "A1")):
        if c in KEY:
            add(arm, c, prev / f"{old}_{c}", "REUSED_0ca39fd4")
        else:
            add(arm, c, new / f"{arm}_{c}", "NEW")
    add("B3", c, new / f"B3_{c}", "NEW")
    add("B4", c, new / f"B4_{c}", "NEW")
for c in KEY:
    g, cr, _, pol = c.split("_")
    add("B1STRICT", c, prev / f"DIVF_{c}", "REUSED_0ca39fd4")
    add("B0L01", c, diag / f"D3LIQ_{cr}_{pol}", "REUSED_496e5c84")
    for arm in ("B3CBP", "B4CBP", "B3CB2", "B0L26", "B3L26", "B3L01", "B3CBR175"):
        add(arm, c, new / f"{arm}_{c}", "NEW")

rows = []
for arm, case, src, origin in PLAN:
    g, cr, _, pol = case.split("_")
    tag = f"{g}_{cr}_{arm}_{pol}"
    ok = (src / "Kernel_ON_Annual.csv").exists()
    if ok:
        link = view / ("X_" + tag)
        if not link.is_symlink():
            os.symlink(src.resolve(), link)
    rows.append(dict(tag=tag, arm=arm, case=case, growth=g, crisis=cr, policy=pol, origin=origin,
                     source=src.name, status="AVAILABLE" if ok else "NOT_EXECUTED"))
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader(); w.writerows(rows)
print(len(rows), "planned;", sum(r["status"] == "AVAILABLE" for r in rows), "available;",
      sum(r["origin"] == "NEW" for r in rows), "new")
