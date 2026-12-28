"""Case ledger and register of reused originals (SHA-256 of real bytes).
usage: python -I -B make_ledger_d.py REPO_ROOT DELIVERY_DIR M24AT_REPO_ROOT"""
import csv, hashlib, sys
from pathlib import Path

repo, out, atrepo = map(Path, sys.argv[1:])
AT, C = "handoff/claude-m24at-final-credit-closure-20261227", "handoff/claude-post-m24-dividend-financial-structure-20261228"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ARMS = {"E1": "demand executed, no cap", "E2": "quota reallocation only", "OFF": "all D switches off (regression)",
        "CTLF": "label control: F label, SQ settings", "CTLS": "label control: SQ label, rebate switches removed",
        "EH": "E1 + liquidity includes government bonds", "EC": "E1 + C1 dividend rule + symmetric change",
        "EHC": "EH + EC", "EL": "demand executed, cap 0.8% of GDP", "EO": "demand executed, cap 1.9% of GDP (candidate)",
        "EOH": "EO + liquidity includes government bonds (diagnosis only)"}
stage = {}
for f in sorted((out / "Config").glob("Jobs_*.txt")):
    for line in f.read_text().splitlines():
        stage[line.split(" ", 1)[0]] = f.stem
rows, reuse = [], []
for d in sorted(p for p in (out / "Raw").iterdir() if p.is_dir()):
    arm, case = d.name.split("_", 1)
    done = out / "Logs/cases" / (d.name + ".done")
    rows.append(dict(tag=d.name, arm=arm, arm_meaning=ARMS[arm], case=case, origin="NEW", source_commit="this delivery",
                     jobs_file=stage[d.name], status="COMPLETED", last_year=2055,
                     seconds=done.read_text().split("sec=")[-1].strip(), csv_files=len(list(d.glob("*.csv")))))


def originals(root, rel, commit, tag, arm, case):
    files = sorted((root / rel).glob("*.csv"))
    rows.append(dict(tag=tag, arm=arm, arm_meaning="fixed baseline" if arm == "B0" else "C series: liquidity includes government bonds",
                     case=case, origin="REUSED", source_commit=commit, jobs_file="", status="COMPLETED", last_year=2055, seconds="",
                     csv_files=len(files)))
    for f in files:
        reuse.append(dict(tag=tag, kind="output", source_commit=commit, path=f"{rel}/{f.name}", bytes=f.stat().st_size, sha256=sha(f)))


for g in ("GM", "G0"):
    for c in ("PZ", "CP", "TW", "NA"):
        for p in ("SQ", "F", "N3"):
            case = f"{g}_{c}_P_{p}"
            originals(atrepo, f"{AT}/Raw/{case}", "9266075115c45552bc2f370f5f7e429e30007606", "B0_" + case, "B0", case)
            if g == "GM" and c in ("PZ", "CP"):
                originals(repo, f"{C}/Raw/C2_{case}", "75b0db52fbfcf05fb54066fda741d075300a54ab", "C2_" + case, "C2", case)
for f in sorted(p for p in (repo / C / "Runtime").rglob("*") if p.is_file() and "__pycache__" not in p.parts):
    reuse.append(dict(tag="", kind="runtime_base", source_commit="75b0db52fbfcf05fb54066fda741d075300a54ab",
                      path=str(f.relative_to(repo)), bytes=f.stat().st_size, sha256=sha(f)))
for name, data in (("Case_Ledger.csv", rows), ("Reuse_Register.csv", reuse)):
    with (out / name).open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator="\n"); w.writeheader(); w.writerows(data)
print(len(rows), "cases;", len(reuse), "reused files")
