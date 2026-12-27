"""Produce case completion, benchmark, and failure ledgers."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

fixed, evidence = map(Path, sys.argv[1:3])
logs = ["Mainline", "Sensitivity", "Solver", "Additional"]
run_status = {}
for name in logs:
    log = evidence / (name + "_Execution.log")
    if log.exists():
        for line in log.read_text().splitlines():
            fields = line.split()
            if len(fields) == 3 and fields[1].startswith("exit="):
                run_status[fields[0]] = (int(fields[1].split("=")[1]), int(fields[2].split("=")[1]), name)
main = [line.split()[0] for line in (evidence / "Mainline_Jobs.txt").read_text().splitlines()]
tags = main + sorted(set(run_status).difference(main))
with (evidence / "Case_Ledger.csv").open("w", newline="") as handle, \
     (evidence / "Metric_Differences.csv").open("w", newline="") as diffs, \
     (evidence / "Checks.csv").open("w", newline="") as checks, \
     (evidence / "Raw_Hash_Differences.csv").open("w", newline="") as raw:
    w, d, c, h = [csv.writer(f, lineterminator="\n") for f in (handle, diffs, checks, raw)]
    w.writerow(["case", "batch", "status", "exit_code", "seconds", "last_year", "hash_match",
                "hash_different", "raw_reference_missing", "actual_files_missing", "C13", "C13Y",
                "logged_wedge_rows", "unlogged_ordinary_evaluations", "numeric_fields_checked",
                "numeric_missing", "values_outside_reference_rounding", "maximum_numeric_difference",
                "checks_pass", "checks_fail", "first_zero_investment", "terminal_zero_nfc_credit_start",
                "first_principal_arrears", "largest_gdp_drop_year", "largest_gdp_drop_fraction", "remarks"])
    d.writerow(["case", "field", "max_abs", "max_difference_year", "max_rounding_bound", "missing",
                "outside_rounding"])
    c.writerow(["case", "check", "status", "maximum_abs", "limit", "checked", "missing"])
    h.writerow(["case", "reference", "file", "status", "actual_bytes", "actual_sha256",
                "expected_bytes", "expected_sha256"])
    for tag in tags:
        path = evidence / "cases" / (tag + ".json")
        record = json.loads(path.read_text()) if path.exists() else {}
        rc, sec, batch = run_status.get(tag, (None, None, "Mainline"))
        state = ("COMPLETE" if rc == 0 and record.get("last_year") == 2055 else
                 "RUN_FAILED" if rc not in (0, None) else
                 "UNVERIFIED_OUTPUT" if rc == 0 else "UNEXECUTED")
        metric = record.get("metrics", {})
        check = record.get("checks", {})
        counts = Counter(row["status"] for row in record.get("hashes", []))
        check_count = Counter(row["status"] for row in check.values())
        iterations = record.get("iterations", [])
        drop = record.get("largest_gdp_drop", {})
        w.writerow([tag, batch, state, rc, sec, record.get("last_year"), counts["MATCH"],
                    counts["DIFFERENT"], counts["NO_REFERENCE"], counts["MISSING"],
                    check.get("C13", {}).get("maximum"), check.get("C13Y", {}).get("maximum"),
                    sum(row["wedge_logged"] for row in iterations), sum(row["plain_sequence_gaps"] for row in iterations),
                    len(metric), sum(m["missing"] for m in metric.values()),
                    sum(m["outside_rounding"] for m in metric.values()),
                    max((m["max_abs"] for m in metric.values()), default=None),
                    check_count["PASS"], check_count["FAIL"], record.get("first_zero_investment"),
                    record.get("terminal_zero_nfc_credit_start"), record.get("first_principal_arrears"),
                    drop.get("year"), drop.get("rate"), record.get("incomplete_verification")])
        for field, row in metric.items():
            d.writerow([tag, field, row["max_abs"], row["max_difference_year"], row["max_allowed"],
                        row["missing"], row["outside_rounding"]])
        for field, row in check.items():
            c.writerow([tag, field, row["status"], row["maximum"], row["limit"], row["checked"], row["missing"]])
        for source, key in (("M24ar", "hashes"), ("M24ap", "M24ap_OFF_hashes")):
            for row in record.get(key, []):
                h.writerow([tag, source, row["file"], row["status"], *(row["actual"] or ("", "")),
                            *(row["expected"] or ("", ""))])
