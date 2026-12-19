#!/usr/bin/env python3
"""Reuse the fixed M21-1 verifier on a full-ancestry GitHub fetch."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

PIN = "dcfe525cb13314b87cbbb111fb47e4d76c8499df"
SOURCE = "handoff/claude-m21-1-storage-scope-20261219"
ROOT = Path(__file__).resolve().parent


def write_csv(path, rows):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def generate(repo, target):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        source = temp / "source"
        source.mkdir()
        fixed = f"{PIN}:{SOURCE}"
        entries = git("ls-tree", "-r", "--name-only", "-z", fixed).decode().split("\0")[:-1]
        for name in entries:
            p = source / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(git("cat-file", "blob", f"{fixed}/{name}"))
        with (source / "Manifest.csv").open(newline="") as stream:
            manifest = {r["path"]: r for r in csv.DictReader(stream)}
        sums = dict(line.split("  ", 1)[::-1] for line in (source / "SHA256SUMS.txt").read_text().splitlines())
        assert len(entries) == 21 and set(entries) == set(sums) | {"SHA256SUMS.txt"}
        assert set(entries) == set(manifest) | {"Manifest.csv", "SHA256SUMS.txt"}
        receipts = []
        for name in entries:
            data = (source / name).read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            if name in sums:
                assert sha == sums[name], name
            if name in manifest:
                assert sha == manifest[name]["sha256"] and len(data) == int(manifest[name]["bytes"]), name
            receipts.append(dict(path=name, bytes=len(data), sha256=sha,
                                 expected="MANIFEST_AND_SUMS" if name in manifest else
                                 ("SUMS_ONLY" if name in sums else "FIXED_GIT_BLOB_SELF_RECORD")))
        write_csv(target / "M21_1_Receipts.csv", receipts)

        inventory = source / "Results/Storage_Inventory.csv"
        with inventory.open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        code = (source / "Code/Retrieve_Verify.py").read_text()
        start = code.index("    work = a.workdir")
        end = code.index("    out = []", start)
        # Only retrieval setup changes. The fixed verifier still reads blobs and checks bytes.
        code = code[:start] + """    work = a.url
    commits = sorted({r["source_commit"] for r in rows})
    state = {c: (run(["cat-file", "-e", c + "^{commit}"], work).returncode == 0, "")
             for c in commits}
""" + code[end:]
        adapted = temp / "Retrieve_From_Fetched_Repo.py"
        adapted.write_text(code)
        raw = temp / "raw"
        results = target / "Retrieval_Results.csv"
        subprocess.run([sys.executable, str(adapted), "--inventory", str(inventory),
                        "--results", str(results), "--url", str(repo), "--materialize", str(raw)], check=True)
        with results.open(newline="") as stream:
            verified = {r["id"]: r for r in csv.DictReader(stream)}
        assert len(verified) == len(rows) == 385
        assert sum(r["verify_state"] == "VERIFIED_AGAINST_LEDGER" for r in rows) == 327
        storage = []
        for row in rows:
            rec = verified[row["id"]]
            assert rec["state"] == "VERIFIED"
            rec["expected_origin"] = row["expected_origin"]
            rec["prior_evidence_class"] = row["verify_state"]
            if not row["storage_class"].startswith("新規追加"):
                continue
            rel = row["storage_candidate"]
            assert rel.startswith(("engine/rp024/", "reviews/RP-024/"))
            commit, name = row["source_commit"], row["source_path"]
            mode, kind, blob = git("ls-tree", commit, "--", name).decode().split("\t", 1)[0].split()
            assert kind == "blob" and mode in ("100644", "100755")
            dest = target / "Candidate" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write((raw / commit / name).read_bytes())
            dest.chmod(0o755 if mode == "100755" else 0o644)
            storage.append(dict(main_path=rel, source_commit=commit, source_path=name,
                                bytes=row["bytes"], sha256=row["sha256"], git_mode=mode, git_blob=blob))
        assert len(storage) == 185
        results.unlink()
        write_csv(results, list(verified.values()))
        write_csv(target / "Storage_Manifest.csv", storage)
        print(f"{len(storage)} candidates, {sum(int(r['bytes']) for r in storage)} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("target", type=Path, nargs="?", default=ROOT)
    args = parser.parse_args()
    generate(args.repo.resolve(), args.target.resolve())
