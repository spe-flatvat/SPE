"""Verify all handed-off original bytes at an exact GitHub commit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path
import subprocess

BASIS = "handoff/rp024-b11-4-integrated-full-series-20261218"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pin", required=True)
    parser.add_argument("--local", type=Path, required=True)
    args = parser.parse_args()
    assert len(args.pin) == 40 and all(c in "0123456789abcdef" for c in args.pin)
    base = f"https://raw.githubusercontent.com/spe-flatvat/SPE/{args.pin}/{BASIS}"
    checks = {}
    for line in (args.local/"SHA256SUMS.txt").read_text().splitlines():
        sha, name = line.split("  ", 1)
        checks[name] = sha
    with (args.local/"Manifest.csv").open(newline="") as f:
        sizes = {r["path"]: int(r["bytes"]) for r in csv.DictReader(f)}
    assert set(checks) == set(sizes)|{"Manifest.csv"}
    checks["SHA256SUMS.txt"] = digest((args.local/"SHA256SUMS.txt").read_bytes())

    def verify(name):
        original = (args.local/name).read_bytes()
        retrieved = subprocess.check_output(
            ["curl", "-fsSL", "--retry", "2", "--max-time", "35", f"{base}/{name}"])
        assert retrieved == original and digest(retrieved) == checks[name], name
        assert len(retrieved) == sizes.get(name, len(original)), name
        return name, len(retrieved), checks[name]

    with ThreadPoolExecutor(max_workers=12) as pool:
        records = list(pool.map(verify, sorted(checks)))
    for name, size, sha in records:
        print(f"{sha}  {size}  {name}")
    print(f"PASS {len(records)} files, {sum(r[1] for r in records)} bytes")


if __name__ == "__main__":
    main()
