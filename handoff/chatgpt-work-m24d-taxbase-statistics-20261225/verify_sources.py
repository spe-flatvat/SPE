"""Verify every original, or retrieve and verify missing originals from the publisher."""
import argparse
import csv
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--download-missing", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parent
(root / "Original").mkdir(exist_ok=True)
with (root / "Sources.csv").open(encoding="utf-8", newline="") as file:
    for entry in csv.DictReader(file):
        path = root / "Original" / entry["file"]
        if not path.exists() and args.download_missing:
            request = Request(entry["official_url"], headers={"User-Agent": "SPE Source Verification"})
            with urlopen(request, timeout=60) as response:
                content = response.read()
        else:
            content = path.read_bytes()
        if (len(content), hashlib.sha256(content).hexdigest()) != (
            int(entry["bytes"]), entry["sha256"]
        ):
            raise SystemExit(f"STOP: publisher bytes differ: {path.name}")
        if not path.exists():
            path.write_bytes(content)
        print(f"PASS {path.name} {len(content)} {entry['sha256']}")
