#!/usr/bin/env python3
"""Confirm that a page with a new UI still carries the fixed computation base unchanged.

usage: python3 -I -B check_base.py <simulate dir> <PUBLIC_SHA256SUMS.txt of commit 9f7cec89>
Only index.html and app.js belong to the UI and may differ or be replaced; added files are listed, not rejected."""
import hashlib
import sys
from pathlib import Path

root, table = Path(sys.argv[1]), Path(sys.argv[2])
UI = {"index.html", "app.js"}
RELEASE = "bb0f5c0b34001fe366e6f5d3b82283d00ba4b37ca9402b36ca164c59e56c6001"
expected = dict(reversed(line.split("  ", 1)) for line in table.read_text().splitlines())
base = {name: digest for name, digest in expected.items() if name not in UI}
present = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
bad = [n for n, d in base.items() if n not in present or hashlib.sha256((root / n).read_bytes()).hexdigest() != d]
release = hashlib.sha256((root / "release.json").read_bytes()).hexdigest() if "release.json" in present else None
print("base files", len(base), "changed or missing", len(bad), sorted(bad)[:10])
print("release id", "OK" if release == RELEASE else "DIFFERS")
print("added files", sorted(present - set(expected))[:20])
sys.exit(1 if bad or release != RELEASE else 0)
