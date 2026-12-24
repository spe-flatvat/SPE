"""Compare raw CSV bytes to the fixed CM_ON receipt and available originals."""
import csv
import hashlib
from pathlib import Path
import sys

runtime, actual, output = map(Path, sys.argv[1:])
results = runtime/"source/handoff/chatgpt-common-financial-market-native-20261223/Results"
with (results/"Byte_Identity.csv").open(newline="") as stream:
    expected = {r["file"]: r["expected"] for r in csv.DictReader(stream) if r["check"] == "ON_REPEAT"}
assert len(expected) == 85
names = {p.name for p in actual.glob("*.csv")}
matches = []
with output.open("w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["file","actual_bytes","fixed_original_bytes","actual_sha256","fixed_sha256","match"])
    for name in sorted(names | expected.keys()):
        payload = (actual/name).read_bytes() if name in names else None
        digest = hashlib.sha256(payload).hexdigest() if payload is not None else None
        fixed = results/("CM_ON_"+name)
        original = fixed.read_bytes() if fixed.is_file() else None
        match = (digest is not None and digest == expected.get(name)
                 and (original is None or original == payload))
        matches.append(match)
        writer.writerow([name, None if payload is None else len(payload),
                         None if original is None else len(original), digest, expected.get(name), match])
print(f"{sum(matches)}/{len(matches)} raw CSV hashes match")
raise SystemExit(not all(matches))
