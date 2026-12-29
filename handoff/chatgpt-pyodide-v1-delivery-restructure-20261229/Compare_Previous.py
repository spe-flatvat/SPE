"""Compare complete lightweight browser results against the recovered browser originals."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess

SOURCE = "66467888ff2cad04cc0b1b6ea14f9bab033e10a3"
PREFIX = "handoff/chatgpt-pyodide-v1-final-publication-20261229/results/"
CASES = (("SQ", "chromium-SQ-dedup"), ("F", "chromium-F-custom"))


def benchmark(repo, path):
    return subprocess.check_output(["git", "--git-dir=" + str(repo), "show", f"{SOURCE}:{path}"])


def compare(repo, result, out, previous):
    old = PREFIX + previous + "/"
    previous_measurement = json.loads(benchmark(repo, old + "Measurement.json"))
    new = json.loads((result / "Measurement.json").read_text())
    if not new.get("result", {}).get("complete") or len(new["result"]["rows"]) != 30:
        raise ValueError("Missing complete 30-year run")
    for label in ("launch", "caseId", "engine", "overrides"):
        if previous_measurement[label] != new[label]:
            raise ValueError("Effective settings differ: " + label)
    expectation = {r["file"]: r for r in csv.DictReader(
        io.StringIO(benchmark(repo, old + "Raw_SHA256.csv").decode())
    )}
    actual = {p.name: p for p in result.glob("*.csv")}
    out.mkdir(parents=True, exist_ok=True)
    with (out / "Raw_Comparison.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "previous_bytes", "current_bytes", "previous_sha256", "current_sha256", "same"])
        identical = 0
        for n in sorted(expectation.keys() | actual.keys()):
            e = expectation.get(n, {})
            b = actual[n].read_bytes() if n in actual else None
            size = len(b) if b is not None else None
            sha = hashlib.sha256(b).hexdigest() if b is not None else None
            equal = size is not None and str(size) == e.get("bytes") and sha == e.get("sha256")
            identical += equal
            w.writerow([n, e.get("bytes"), size, e.get("sha256"), sha, equal])
    prior_native = json.loads(benchmark(repo, old + "comparison/Summary.json"))
    (out / "Previous_Native_Comparison.json").write_text(json.dumps(prior_native, indent=2) + "\n")
    previous_count, actual_count = len(expectation), len(actual)
    summary = {"case": new["caseId"], "browser": new["browser"], "years": 30,
               "prior_files": previous_count, "new_files": actual_count, "byte_identical": identical,
               "exact_previous_browser": identical == previous_count == actual_count,
               "phases_ms": new["phases"], "wasm_memory_bytes": new["memory"],
               "worker_ms": new["worker_total_ms"],
               "browser_resource_encoded_bytes": sum(x["encoded_bytes"] for x in new["resources"]),
               "browser_resource_transfer_bytes": sum(x["transfer_bytes"] for x in new["resources"])}
    (out / "Summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    for policy, previous in CASES:
        compare(args.repo, args.work / f"run-{policy}" / "1",
                args.work / "evidence" / policy, previous)


if __name__ == "__main__":
    main()
