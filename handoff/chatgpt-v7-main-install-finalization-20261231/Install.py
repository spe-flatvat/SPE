"""Materialize and verify the fixed v7.0 installation using Git blobs."""
import csv
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

PACKAGE = "handoff/chatgpt-v7-main-install-finalization-20261231"
OLD_PACKAGE = "handoff/chatgpt-v7-final-execution-20261231"
OLD = "41f11002c4629b8753d29b519f4144f3f080845a"
TARGET = "engine/m24_v7_candidate"
TABLE = "Main_Install_Manifest.csv"
SUMS = "Main_Install_SHA256SUMS.txt"


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def git(*args):
    return subprocess.check_output(["git", *args])


def blob(rev, path):
    return git("cat-file", "blob", f"{rev}:{path}")


def verify(data, checksum, path, size=None):
    require(hashlib.sha256(data).hexdigest() == checksum, f"SHA-256 mismatch: {path}")
    require(size is None or len(data) == int(size), f"Size mismatch: {path}")


def tree(rev, path):
    raw = git("ls-tree", "-rz", rev, "--", path)
    return dict((entry.split(b"\t", 1)[1].decode(), entry.split(b" ", 1)[0].decode())
                for entry in raw.split(b"\0") if entry)


action, delivery, *parameters = sys.argv[1:]
require(re.fullmatch(r"[0-9a-f]{40}", delivery), "Invalid delivery SHA")
ledger = blob(delivery, f"{PACKAGE}/SHA256SUMS.txt")
package_paths = {f"{PACKAGE}/SHA256SUMS.txt"}
for line in ledger.decode().splitlines():
    checksum, path = line.split("  ", 1)
    full = f"{PACKAGE}/{path}"
    require(full not in package_paths, f"Duplicate package entry: {full}")
    verify(blob(delivery, full), checksum, full)
    package_paths.add(full)
require(package_paths == set(tree(delivery, PACKAGE)), "Delivery file list mismatch")

metadata = {name: blob(delivery, f"{PACKAGE}/{name}") for name in (TABLE, SUMS)}
entries = list(csv.DictReader(metadata[TABLE].decode().splitlines()))
records = {}
new_sums = []
source_trees = {"accepted": tree(OLD, OLD_PACKAGE), "delivery": tree(delivery, PACKAGE)}
for row in entries:
    path = row["path"]
    require(re.fullmatch(r"[A-Za-z0-9_.\-/]+", path) and
            not PurePosixPath(path).is_absolute() and
            all(part not in ("", ".", "..") for part in path.split("/")) and
            path not in records and path not in metadata, f"Invalid target entry: {path}")
    source = row["source"]
    rev, folder = {"accepted": (OLD, OLD_PACKAGE), "delivery": (delivery, PACKAGE)}[source]
    full_path = f"{folder}/{path}"
    data = blob(rev, full_path)
    mode = source_trees[source][full_path]
    require(mode in ("100644", "100755"), f"Invalid mode: {path}")
    verify(data, row["sha256"], path, row["bytes"])
    records[path] = (data, mode)
    new_sums.append(f"{row['sha256']}  {path}\n")
require("".join(new_sums).encode() == metadata[SUMS], "Installation checksum table mismatch")
records.update((name, (data, "100644")) for name, data in metadata.items())
expected = {f"{TARGET}/{name}": mode for name, (_, mode) in records.items()}

if action == "prepare":
    require(not Path(TARGET).exists(), f"Destination already exists: {TARGET}")
    for name, (data, mode) in records.items():
        path = Path(TARGET, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o755 if mode == "100755" else 0o644)
    git("add", "--", TARGET)
    # Shared Android storage can report filemode=false. Set executable bits in the index.
    executable = [path for path, mode in expected.items() if mode == "100755"]
    if executable:
        git("update-index", "--chmod=+x", "--", *executable)
    revision = git("write-tree").decode().strip()
elif action == "verify":
    revision, = parameters
else:
    raise SystemExit("Expected prepare or verify")

require(tree(revision, TARGET) == expected, "Installed path or mode mismatch")
for name, (data, _) in records.items():
    path = f"{TARGET}/{name}"
    require(blob(revision, path) == data, f"Installed bytes differ: {path}")
print(f"PASS: {len(records)} files, {sum(len(data) for data, _ in records.values())} bytes")
