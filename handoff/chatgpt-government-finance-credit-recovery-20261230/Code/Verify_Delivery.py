from pathlib import Path
import csv
import hashlib
import subprocess
import sys

checkout, commit, directory, local = sys.argv[1:]
local = Path(local)
list_files = subprocess.check_output(
    ["git", "-C", checkout, "ls-tree", "-rz", "--name-only", commit, "--", directory]
).decode().strip("\0").split("\0")
local_names = {str(p.relative_to(local)) for p in local.rglob("*") if p.is_file()}
remote_names = {p[len(directory) + 1:] for p in list_files}
if local_names != remote_names:
    raise SystemExit(f"File list mismatch: {local_names ^ remote_names}")
count = 0
size = 0
writer = csv.writer(sys.stdout)
writer.writerow(("path", "bytes", "sha256", "byte_match"))
for name in sorted(local_names):
    expected = (local / name).read_bytes()
    retrieved = subprocess.check_output(["git", "-C", checkout, "show", f"{commit}:{directory}/{name}"])
    if retrieved != expected:
        raise SystemExit(f"Byte mismatch: {name}")
    writer.writerow((name, len(retrieved), hashlib.sha256(retrieved).hexdigest(), "MATCH"))
    count += 1
    size += len(retrieved)
print(f"{count} files, {size} bytes", file=sys.stderr)
