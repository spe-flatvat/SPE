"""Compare delivery originals with GitHub bytes fetched at a fixed commit."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

repository, local, commit, directory = sys.argv[1:5]
local = Path(local)
paths = sorted(p for p in local.rglob("*") if p.is_file())
remote_paths = subprocess.check_output(
    ["git", "-C", repository, "ls-tree", "-r", "--name-only", commit, "--", directory], text=True
).splitlines()
wanted = {directory + "/" + str(p.relative_to(local)) for p in paths}
if wanted != set(remote_paths):
    raise SystemExit(f"Path difference: missing={sorted(wanted - set(remote_paths))}, extras={sorted(set(remote_paths) - wanted)}")
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["commit", "path", "local_bytes", "retrieved_bytes", "local_sha256", "retrieved_sha256", "status"])
failed = 0
for p in paths:
    relative = str(p.relative_to(local))
    expected = p.read_bytes()
    retrieved = subprocess.check_output(
        ["git", "-C", repository, "cat-file", "blob", f"{commit}:{directory}/{relative}"]
    )
    old = hashlib.sha256(expected).hexdigest()
    new = hashlib.sha256(retrieved).hexdigest()
    status = "MATCH" if (len(expected), old) == (len(retrieved), new) else "DIFFERENT"
    failed += int(status == "DIFFERENT")
    writer.writerow([commit, relative, len(expected), len(retrieved), old, new, status])
raise SystemExit(bool(failed))
