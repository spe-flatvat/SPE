"""Build a deterministic release manifest from a staged public/simulate tree."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("simulate", type=Path)
parser.add_argument("--engine", required=True)
parser.add_argument("--comparison", required=True)
parser.add_argument("--raw", required=True)
parser.add_argument("--input-ledger", type=Path, help="verify the exact deployed payload set against a fixed CSV")
args = parser.parse_args()
root = args.simulate


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def load(name):
    return json.loads((root / name).read_bytes())


for ref in (args.engine, args.comparison, args.raw):
    require(re.fullmatch(r"[a-f0-9]{40}", ref), f"Expected full commit SHA: {ref}")

catalog = load("cases.json")
standards = load("Standards.json")
inputs = load("inputs.json")
lock = load("runtime-lock.json")
packages = load("packages.json")
require(all(obj["engine"] == args.engine for obj in (catalog, standards, inputs)),
        "Engine mismatch in catalog, inputs or standards")
require(inputs["storage"] == "sha256", "Unrecognized input storage")
require(len(lock) == 14, "Expected the 14 fixed runtime resources")
for name, entry in lock.items():
    require(entry["path"] == f"runtime/{name}" and entry["url"].startswith("https://")
            and isinstance(entry["bytes"], int) and entry["bytes"] > 0
            and re.fullmatch(r"[a-f0-9]{64}", entry["sha256"]), f"Invalid runtime entry: {name}")
require(all(name in lock for name in packages["pure"]), "Pure wheel missing from runtime lock")

cases = catalog["cases"]
ids = {case["id"] for case in cases}
require(len(ids) == len(cases) and ids and ids == standards["cases"].keys(),
        "Case IDs missing, duplicated or inconsistent")
fields = ["real", "nominal", "disposable", "debt"]
files = ["cases.json", "Standards.json", "inputs.json", "runtime-lock.json",
         "packages.json", "Browser.py", "experiment.js"]
for case in cases:
    case_id = case["id"]
    require(re.fullmatch(r"[A-Z0-9_]+", case_id), f"Invalid case ID: {case_id}")
    standard = standards["cases"][case_id]
    require(case["source"] == standard["source"] == args.raw
            and standard["comparisonEngine"] == args.engine, f"Comparison provenance mismatch: {case_id}")
    rows = standard["rows"]
    require([row["year"] for row in rows] == list(range(2026, 2056)),
            f"Unexpected annual coverage: {case_id}")
    for row in rows:
        for field in fields:
            value = row[field]
            if field == "debt" and row["year"] == 2026 and value == "":
                continue
            require(math.isfinite(float(value)), f"Invalid comparison value: {case_id} {field}")
    name = f"specs/{case_id}.json"
    env = load(name)["env"]
    require(env["SPE_NATIVE_TAX_POLICY"] == case["policy"]
            and env["SPE_AC_ROUTE"] == case["condition"]
            and env.get("SPE_RISK_CASE", "NONE") == case["risk"]
            and float(env["SPE_AC_GROWTH"]) == float(case["growth"]),
            f"Effective launch settings disagree with catalog: {case_id}")
    files.append(name)

declared = {digest: size for _, size, digest in inputs["files"]}
payloads = [path for path in (root / "inputs").glob("*/*") if path.is_file()]
require(payloads, "No staged input payloads")
if args.input_ledger:
    with args.input_ledger.open(newline="", encoding="utf-8") as receipt:
        entries = {row["path"].split("/simulate/", 1)[1]: (int(row["bytes"]), row["sha256"])
                   for row in csv.DictReader(receipt) if "/simulate/inputs/" in row["path"]}
    actual = {path.relative_to(root).as_posix(): (path.stat().st_size, path.name) for path in payloads}
    require(entries and actual == entries, "Staged payload set differs from the fixed distribution ledger")
payload_index = {}
for path in sorted(payloads):
    data = path.read_bytes()
    require(path.parent.name == path.name[:2] and path.name in declared
            and len(data) == declared[path.name]
            and hashlib.sha256(data).hexdigest() == path.name, f"Invalid payload: {path}")
    payload_index[path.name] = len(data)

entries = {}
for name in sorted(files):
    data = (root / name).read_bytes()
    entries[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

release = {
    "schema": 1, "engine": args.engine, "formalEnginePath": "engine/m24_v1/",
    "comparisonCommit": args.comparison, "rawCommit": args.raw,
    "years": [2026, 2055], "annualUnits": {field: "兆円" for field in fields},
    "runtime": "Pyodide 0.27.7", "files": entries, "inputPayloads": payload_index,
}
output = root / "release.json"
temporary = output.with_suffix(".tmp")
temporary.write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
temporary.replace(output)
print(f"{output}: {len(ids)} cases, {len(files)} locked metadata and adapter files")
