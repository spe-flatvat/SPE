"""Materialize only the verified intermediate browser candidate from an SPE Git clone."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

CANDIDATE = "541873d3e9a357a300e97e7af9d149932236817f"
PREFIX = "handoff/rp024-v1-publication-candidates-20261227/public/simulate/"


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("repo", type=Path)
    args.add_argument("manifest", type=Path)
    args.add_argument("output", type=Path)
    a = args.parse_args()
    git = ["git", "-C", str(a.repo)]
    paths = set(subprocess.check_output(
        [*git, "ls-tree", "-r", "--name-only", CANDIDATE, "--", PREFIX], text=True
    ).splitlines())
    with a.manifest.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not paths or paths != {r["path"] for r in rows} or len(rows) != len(paths):
        raise ValueError("The deployment manifest and fixed tree differ")
    a.output.mkdir()
    for row in rows:
        name = row["path"]
        path = Path(name.removeprefix(PREFIX))
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Unexpected relative path: {path}")
        data = subprocess.check_output([*git, "show", f"{CANDIDATE}:{name}"])
        if len(data) != int(row["bytes"]) or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"Unexpected bytes: {name}")
        destination = a.output / "public" / "simulate" / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    print(f"Verified and placed {len(rows)} files at {a.output / 'public/simulate'}")


if __name__ == "__main__":
    main()
