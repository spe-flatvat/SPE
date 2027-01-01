"""Index only final accepted-run CSV directories, preserving original bytes."""
import argparse
import csv
import hashlib
import os
from pathlib import Path

from Verify_Independent import one_raw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runs", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    paths = []
    for case in sorted(args.runs.glob("X_*")):
        try:
            accepted = one_raw(case)
        except ValueError:
            continue
        sources = list(accepted.glob("*.csv"))
        stage_index = accepted / "stage/Manifest.csv"
        if stage_index.is_file():
            sources.append(stage_index)
        for source in sorted(sources):
            destination = args.out / "raw" / case.name[2:] / source.relative_to(accepted)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not destination.exists():
                os.link(source, destination)
            data = destination.read_bytes()
            if data != source.read_bytes():
                raise ValueError(f"Existing staged original differs: {destination}")
            digest = hashlib.sha256(data).hexdigest()
            # The Git object identity is for transfer deduplication. SHA-256 is the custody check.
            blob_id = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            paths.append((destination.relative_to(args.out).as_posix(), len(data), digest, blob_id))
    with (args.out / "Raw_Index.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("path", "bytes", "sha256", "git_blob"))
        writer.writerows(paths)
    print(f"{len(paths)} original CSV files, {sum(row[1] for row in paths)} bytes")


if __name__ == "__main__":
    main()
