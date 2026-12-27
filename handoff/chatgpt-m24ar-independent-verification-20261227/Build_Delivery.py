"""Build a delivery from finished cases and selected unmodified raw CSVs."""
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

evidence, runtime = map(Path, sys.argv[1:3])
main_only = "main" in sys.argv[3:]
target = evidence / "delivery"
target.mkdir(exist_ok=True)
main = {row.split()[0] for row in (evidence / "Mainline_Jobs.txt").read_text().splitlines()}
ledger = list(csv.DictReader((evidence / "Case_Ledger.csv").open()))
files = ["Checkpoint_01.md", "Report.md", "Reproduce.md", "Environment.txt", "Setup.log",
         "Dependencies.py", "Fixed_Dependencies.csv", "Mainline_Jobs.txt", "Mainline_Execution.log",
         "Verify.py", "Summarize.py", "Build_Delivery.py", "Case_Ledger.csv", "Checks.csv",
         "Metric_Differences.csv", "Verify_UI.py", "Verify_UI_Render.js", "UI_Verification.jsonl",
         "UI_Render.json", "Copay_Method_Reproduction.csv"]
if not main_only:
    files += ["Sensitivity_Jobs.txt", "Sensitivity_Execution.log", "Additional_Jobs.txt",
              "Additional_Execution.log", "Solver_Jobs.txt", "Solver_Execution.log",
              "Compare_Solver.py", "Solver_Comparison.csv", "Verify_Policy.py", "Policy_Verification.json",
              "Check_Custody.py", "Mainline_Custody.csv", "Findings.md", "Difference_FAIL_STOP.md"]
for name in files:
    source = evidence / name
    if source.is_file():
        shutil.copyfile(source, target / name)
for row in ledger:
    tag = row["case"]
    if (main_only and tag not in main) or row["status"] == "UNEXECUTED":
        continue
    source = evidence / "cases" / (tag + ".json")
    destination = target / "Cases" / tag
    destination.mkdir(parents=True, exist_ok=True)
    if source.exists():
        record = json.loads(source.read_text())
        hashes = record.pop("hashes")
        old = record.pop("M24ap_OFF_hashes", [])
        (destination / "Verification.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        with (destination / "Raw_Hashes.csv").open("w", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["file", "status", "bytes", "sha256", "M24ap_OFF_status"])
            by_name = {item["file"]: item["status"] for item in old}
            for item in hashes:
                writer.writerow([item["file"], item["status"], *(item["actual"] or ("", "")),
                                 by_name.get(item["file"], "")])
    case = runtime / "runs" / ("X_" + tag)
    if row["status"] == "RUN_FAILED":
        log = runtime / "logs" / ("X_" + tag + ".log")
        if log.is_file():
            shutil.copyfile(log, destination / "STOP.log")
        for log in case.glob("job/staged/*/Execution.log"):
            shutil.copyfile(log, destination / "Staged_Execution.log")
    if "terminal_zero_nfc_credit_start" in row and row["terminal_zero_nfc_credit_start"] and tag in {
            "GM_PZ_P_N3", "GM_NA_P_N3", "GM_TW_P_N3", "GM_CP_P_N3"}:
        for log in case.glob("job/staged/*/Execution.log"):
            shutil.copyfile(log, destination / "Solver.log")
    if row["status"] == "COMPLETE":
        for name in ("Volume_Measure_Annual.csv", "Credit_Annual.csv", "principal_sequence.csv"):
            if (case / name).is_file():
                shutil.copyfile(case / name, destination / name)
paths = sorted(path for path in target.rglob("*") if path.is_file() and path.name not in
               ("Manifest.csv", "SHA256SUMS"))
with (target / "Manifest.csv").open("w", newline="") as handle, (target / "SHA256SUMS").open("w") as sums:
    manifest = csv.writer(handle, lineterminator="\n")
    manifest.writerow(["path", "bytes", "sha256"])
    for path in paths:
        relative = str(path.relative_to(target))
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        manifest.writerow([relative, path.stat().st_size, digest])
        sums.write(f"{digest}  {relative}\n")
