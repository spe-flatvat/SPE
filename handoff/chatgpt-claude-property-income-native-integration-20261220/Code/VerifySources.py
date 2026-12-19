"""Compare consumed originals with Git blobs and independently published checksums."""
import csv
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
repo = root / "asset-work/check.git"
work = root / "native-work"
claude = work / "inputs/handoff/claude-agent-economic-validity-20261220"
baseline = work / "inputs/handoff/chatgpt-asset-linked-property-income-20261220"
records = []


def verify(commit, path, local, expected=None, size=None):
    ref = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", f"{commit}:{path}"])
    actual = local.read_bytes()
    digest = sha256(ref).hexdigest()
    assert actual == ref, path
    assert expected is None or digest == expected, path
    assert size is None or len(ref) == size, path
    records.append([commit, path, len(ref), digest, "Git fetch / cat-file", "PASS"])


for directory, commit in (
    (claude, "05f330ad9f6efc3c556a170c66a3a36f3b6138aa"),
    (baseline, "79bda945ad7185318dd0a4c5e172609fa044a0e3"),
):
    for line in (directory / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        local = directory / name
        verify(commit, "handoff/" + directory.name + "/" + name, local, digest)

with (claude / "Data/Fixed_Dependencies.csv").open() as handle:
    for row in csv.DictReader(handle):
        commit, name = row["commit"], row["path"]
        if name.startswith("handoff/" + baseline.name + "/"):
            local = work / "inputs" / name
        elif "primary-income-formation" in name:
            local = root / "asset-work/inputs" / name
        else:
            local = root / "fiscal-work" / name
        verify(commit, name, local, row["sha256"], int(row["bytes"]))

request = "handoff/chatgpt-claude-property-income-native-integration-request-20261220/Request.md"
request_sha = "f566dd7a27b974b5c9da95b2c1f0584c9d758bc4"
request_body = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", f"{request_sha}:{request}"])
records.append([request_sha, request, len(request_body), sha256(request_body).hexdigest(), "Git fetch / cat-file", "PASS"])
with (work / "delivery/Data/Verified_Inputs.csv").open("w", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(["commit", "path", "bytes", "sha256", "route", "status"])
    writer.writerows(dict.fromkeys(map(tuple, records)))
print(f"verified distinct fixed blobs = {len(set(map(tuple, records)))}")
