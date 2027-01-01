"""Resolve new raw bytes to a fixed original only when size and SHA-256 match."""
import argparse
import csv
from pathlib import Path

from Compare_Raw_Index import rows


def main():
    parser = argparse.ArgumentParser()
    for name in ("raw", "v7", "m25b", "m25e", "out"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    fixed = {}
    for row in rows(a.v7):
        fixed[(row["bytes"], row["sha256"])] = (row["source_commit"], row["source_path"], "v7")
    for manifest, commit, prefix, label in (
        (a.m25b, "716a6dcbbe617fc0dfe81e613eddf44137faac5b",
         "handoff/claude-m25b-corporate-credit-20270101/", "m25b"),
        (a.m25e, "ddc41a6dc861d81174cc5e618e814e7e4414f5c6",
         "handoff/claude-m25e-integrated-circulation-20270101/", "m25e"),
    ):
        for row in rows(manifest):
            if row["path"].startswith("raw/"):
                fixed.setdefault((row["bytes"], row["sha256"]), (commit, prefix + row["path"], label))
    reuse, transfer = [], []
    for row in rows(a.raw):
        found = fixed.get((row["bytes"], row["sha256"]))
        if found:
            reuse.append({**row, **dict(zip(("source_commit", "source_path", "source"), found))})
        else:
            transfer.append(row)
    cols = ["path", "bytes", "sha256", "git_blob"]
    for name, contents, fields in (
        ("Raw_Reuse.csv", reuse, cols + ["source_commit", "source_path", "source"]),
        ("Raw_Transfer.csv", transfer, cols),
    ):
        with (a.out / name).open("w", newline="") as f:
            writer = csv.DictWriter(f, fields)
            writer.writeheader()
            writer.writerows(contents)
    print(f"reused by byte index={len(reuse)} new originals={len(transfer)}")


if __name__ == "__main__":
    main()
