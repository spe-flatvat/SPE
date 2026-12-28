"""Generate a SHA-256 manifest or verify a separately retrieved directory."""
import csv
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
manifest_name = "Manifest.csv"
sums_name = "SHA256SUMS"

def inspect(path):
    content = path.read_bytes()
    return len(content), hashlib.sha256(content).hexdigest()

def records(directory):
    return {p.relative_to(directory).as_posix(): inspect(p)
            for p in sorted(directory.rglob("*")) if p.is_file()}

if len(sys.argv) == 3:
    remote = Path(sys.argv[2])
    source, fetched = records(root), records(remote)
    if source != fetched:
        print("missing:", sorted(source.keys() - fetched.keys()))
        print("unexpected:", sorted(fetched.keys() - source.keys()))
        print("mismatched:", sorted(p for p in source.keys() & fetched.keys() if source[p] != fetched[p]))
        sys.exit(1)
    print(f"files={len(source)} raw={sum(p.startswith('Raw/') for p in source)} "
          f"bytes={sum(size for size, _ in source.values())} mismatches=0")
else:
    entries = {name: data for name, data in records(root).items() if name not in (manifest_name, sums_name)}
    with (root / manifest_name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("path", "bytes", "sha256"))
        writer.writerows((name, size, digest) for name, (size, digest) in entries.items())
    entries[manifest_name] = inspect(root / manifest_name)
    (root / sums_name).write_text("".join(f"{digest}  {name}\n" for name, (_, digest) in entries.items()))
