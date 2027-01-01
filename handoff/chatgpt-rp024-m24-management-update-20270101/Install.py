"""Verify the fixed delivery, stage its four management files, or verify main."""
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import sys

BASE = "e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4"
PACKAGE = "handoff/chatgpt-rp024-m24-management-update-20270101"
TARGETS = {
    "docs/DocumentationIndex.md",
    "docs/ProjectRoadmap.md",
    "specifications/ProjectStatus.md",
    "specifications/RPInventory.md",
}


def git(*args):
    return subprocess.check_output(["git", *args])


def blob(revision, path):
    return git("cat-file", "blob", f"{revision}:{path}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise SystemExit(message)


action, delivery, *args = sys.argv[1:]
catalog = {}
for line in blob(delivery, f"{PACKAGE}/SHA256SUMS.txt").decode().splitlines():
    expected, name = line.split("  ", 1)
    contents = blob(delivery, f"{PACKAGE}/{name}")
    require(sha(contents) == expected, f"Delivery SHA-256 mismatch: {name}")
    catalog[name] = contents
rows = list(csv.DictReader(io.StringIO(catalog["Manifest.csv"].decode())))
require(len(rows) == len(TARGETS) and {row["main_path"] for row in rows} == TARGETS,
        "Management target set differs")
for row in rows:
    path = row["main_path"]
    require(row["delivery_path"] == f"payload/{path}", f"Unexpected original path: {path}")
    data = catalog[row["delivery_path"]]
    require(sha(data) == row["sha256"] and len(data) == int(row["bytes"]),
            f"Manifest mismatch: {path}")
    require(sha(blob(BASE, path)) == row["base_sha256"], f"Base mismatch: {path}")

if action == "stage":
    require(git("rev-parse", "HEAD").decode().strip() == BASE, "Unexpected main base")
    require(not git("status", "--porcelain"), "Worktree is not clean")
    for row in rows:
        Path(row["main_path"]).write_bytes(catalog[row["delivery_path"]])
    git("add", "--", *sorted(TARGETS))
    revision = git("write-tree").decode().strip()
elif action == "verify":
    revision, = args
else:
    raise SystemExit("Expected stage or verify")
diff = git("diff", "--name-status", "--no-renames", BASE, revision).decode().splitlines()
require(set(diff) == {f"M\t{path}" for path in TARGETS}, "Unexpected installed paths")
for row in rows:
    require(blob(revision, row["main_path"]) == catalog[row["delivery_path"]],
            f"Installed bytes differ: {row['main_path']}")
print(f"PASS: {len(rows)} management Markdown files")
