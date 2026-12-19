#!/usr/bin/env python3
"""Apply verified M21-2 additions to a clean worktree at fixed main."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

BASE = "792e9d9012a844f50e1433d29ca0393c601a700f"
ROOT = Path(__file__).resolve().parent


def git(tree, *args):
    return subprocess.check_output(["git", "-C", str(tree), *args])


def apply(tree):
    if git(tree, "rev-parse", "HEAD").decode().strip() != BASE:
        raise SystemExit("Unexpected main base")
    if git(tree, "status", "--porcelain", "--untracked-files=all"):
        raise SystemExit("Worktree must be clean")
    with (ROOT / "Storage_Manifest.csv").open(newline="") as stream:
        records = list(csv.DictReader(stream))
    staged = []
    for row in records:
        rel = Path(row["main_path"])
        if rel.is_absolute() or ".." in rel.parts:
            raise SystemExit(f"Invalid path: {rel}")
        target = tree / rel
        source = ROOT / "Candidate" / rel
        data = source.read_bytes()
        if target.exists() or target.is_symlink() or any(
            parent.is_symlink() for parent in target.parents if parent != tree
        ):
            raise SystemExit(f"Existing path or symlink: {target}")
        if len(data) != int(row["bytes"]) or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise SystemExit(f"Candidate mismatch: {source}")
        staged.append((target, data, row["git_mode"]))
    for target, data, mode in staged:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
        target.chmod(0o755 if mode == "100755" else 0o644)
    print(f"Applied {len(staged)} additions at {BASE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worktree", type=Path)
    apply(parser.parse_args().worktree.resolve())
