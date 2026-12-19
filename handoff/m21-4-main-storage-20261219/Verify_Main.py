#!/usr/bin/env python3
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import time

BASE = "792e9d9012a844f50e1433d29ca0393c601a700f"


def verify(repo, commit, manifest, out):
    start = time.monotonic()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    def tree(rev):
        raw = git("ls-tree", "-r", "-z", rev).decode().split("\0")[:-1]
        return {path: tuple(meta.split()) for meta, path in (r.split("\t", 1) for r in raw)}

    old = tree(BASE)
    new = tree(commit)
    assert len(old) == 151 and all(new.get(k) == v for k, v in old.items())
    with manifest.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert set(new) - set(old) == {r["main_path"] for r in rows}
    with out.open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(("path", "bytes", "sha256", "git_mode", "result"))
        for r in rows:
            p = r["main_path"]
            mode, kind, blob = new[p]
            data = git("cat-file", "blob", blob)
            digest = hashlib.sha256(data).hexdigest()
            assert (str(len(data)), digest, mode, blob) == tuple(
                r[k] for k in ("bytes", "sha256", "git_mode", "git_blob")), p
            w.writerow((p, len(data), digest, mode, "MATCH"))
    print(f"{len(rows)} additions SHA-256/size/mode match; 151 existing Git blobs and modes unchanged; {time.monotonic()-start:.2f}s")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("repo", type=Path)
    a.add_argument("commit")
    a.add_argument("manifest", type=Path)
    a.add_argument("out", type=Path)
    p = a.parse_args()
    verify(p.repo,p.commit,p.manifest,p.out)
