"""Read pinned Git blobs and record byte-level verification."""
import csv
import hashlib
import pathlib
import subprocess
import sys

fixed = pathlib.Path(sys.argv[1])
repo = pathlib.Path(sys.argv[2])
runtime = pathlib.Path(sys.argv[3])
writer = csv.writer(sys.stdout)
writer.writerow(["group", "commit", "file", "bytes", "sha256", "status", "source"])


def blob(gitdir, ref, file):
    return subprocess.check_output(["git", "-C", gitdir, "cat-file", "blob", ref + ":" + file])


def emit(group, ref, file, content, size=None, digest=None):
    actual = hashlib.sha256(content).hexdigest()
    passed = (size is None or int(size) == len(content)) and (digest is None or digest == actual)
    writer.writerow([group, ref, file, len(content), actual,
                     ("MATCH" if passed else "DIFFERENT") if digest else "RECORDED",
                     "GitHub fixed commit (Git blob)"])


ar = "f3bdfe37b500424b39c769cb84410a768531dd45"
request = "ffdef17753e5117a3448923186879b7f7dac1916"
m22 = "9a96881749a195dc739e938c9da17b8ba026c015"
ar_dir = "handoff/claude-m24ar-final-comparison-20261227/"
m22_dir = "handoff/chatgpt-m22-integrated-runtime-20261224/"
request_file = "handoff/chatgpt-m24ar-independent-verification-request-20261227/Request.md"
emit("Request", request, request_file, blob(repo, request, request_file))
for row in csv.DictReader((fixed / ar_dir / "Manifest.csv").open()):
    path = ar_dir + row["path"]
    emit("M24ar manifest", ar, path, blob(repo, ar, path), row["bytes"], row["sha256"])
for name in ("Manifest.csv", "SHA256SUMS"):
    path = ar_dir + name
    emit("M24ar manifest file", ar, path, blob(repo, ar, path))
for line in (fixed / ar_dir / "Results/Frozen_Code_Inputs_SHA256.txt").read_text().splitlines():
    digest, name = line.split(maxsplit=1)
    path = ar_dir + name
    emit("M24ar frozen runtime", ar, path, blob(repo, ar, path), digest=digest)
for row in csv.DictReader((fixed / m22_dir / "Fixed_Dependencies.csv").open()):
    ref, path = row["source_commit"], row["source_path"]
    emit("M22 fixed dependency", ref, path, blob(runtime / "fiscal-source.git", ref, path),
         row["bytes"], row["sha256"])
for file in sorted((fixed / m22_dir).iterdir()):
    if file.is_file():
        path = m22_dir + file.name
        emit("M22 package", m22, path, blob(repo, m22, path))
