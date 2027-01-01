"""Verify fixed handoff assets and stage the public overlay in an isolated worktree."""
from pathlib import Path
import csv
import hashlib
import io
import re
import subprocess
import sys

PACKAGE = "handoff/rp024-v101-label-unification-20270101"
BASE = "beb6ec990dbaf051b4b4aa64d31455f7b952a48c"


def git(*args):
    return subprocess.check_output(["git", *args])


def blob(rev, path):
    return git("cat-file", "blob", f"{rev}:{path}")


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def listed(diff):
    return {tuple(line.split("\t", 1)) for line in diff.decode().splitlines()}


action, delivery, *args = sys.argv[1:]
check(re.fullmatch("[a-f0-9]{40}", delivery), "Invalid delivery SHA")
manifest = blob(delivery, PACKAGE + "/Manifest.csv")
checksums = blob(delivery, PACKAGE + "/SHA256SUMS.txt").decode().splitlines()
planned = list(csv.DictReader(io.StringIO(manifest.decode())))
catalog = {}
for line in checksums:
    checksum, name = line.split("  ", 1)
    data = blob(delivery, PACKAGE + "/" + name)
    check(hashlib.sha256(data).hexdigest() == checksum, "SHA-256 mismatch: " + name)
    catalog[name] = data
check(catalog.get("Manifest.csv") == manifest, "Missing manifest checksum")
paths = set()
for row in planned:
    path = row["path"]
    check((path == "README.md" or path.startswith(("public/", "docs/", "policies/", "proposals/"))) and
          all(piece not in ("", ".", "..") for piece in path.split("/")) and
          re.fullmatch(r"[\w./-]+", path) and path not in paths, "Bad path: " + path)
    data = catalog[path]
    check(len(data) == int(row["bytes"]) and hashlib.sha256(data).hexdigest() == row["sha256"],
          "Manifest mismatch: " + path)
    paths.add(path)
expected = {(row["operation"], row["path"]) for row in planned}
check(len(expected) == len(paths), "Duplicate operation")
if action == "stage":
    check(git("rev-parse", "HEAD").decode().strip() == BASE, "Unexpected main base")
    check(not git("status", "--porcelain"), "Worktree has changes")
    for row in planned:
        dest = Path(row["path"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(catalog[row["path"]])
    git("add", "--", *sorted(paths))
    check(listed(git("diff", "--cached", "--name-status", "--no-renames")) == expected, "Unexpected staged paths")
    revision = git("write-tree").decode().strip()
elif action == "verify":
    revision, = args
    check(listed(git("diff", "--name-status", "--no-renames", BASE, revision)) == expected, "Unexpected commit paths")
else:
    raise SystemExit("Expected stage or verify")
for path in paths:
    check(blob(revision, path) == catalog[path], "Git bytes differ: " + path)
print(f"PASS: {len(paths)} public overlay files")
