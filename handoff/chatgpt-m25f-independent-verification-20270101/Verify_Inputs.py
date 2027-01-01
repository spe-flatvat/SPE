"""Verify obtained M25e and i032 originals against published byte indexes."""
import argparse
import csv
import hashlib
from pathlib import Path


def index(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def check(path, spec):
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if (len(raw), actual) != (int(spec["bytes"]), spec["sha256"]):
        raise ValueError(f"Byte index mismatch: {path}")
    return len(raw), actual


def main():
    parser = argparse.ArgumentParser()
    for name in ("fixed", "v7", "references", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    rows = []
    fixed = {r["path"]: r for r in index(args.fixed / "Manifest.csv")}
    for path in sorted(args.fixed.rglob("*")):
        if not path.is_file() or path.name == "Manifest.csv":
            continue
        rel = path.relative_to(args.fixed).as_posix()
        rows.append(("m25e", rel, *check(path, fixed[rel])))
    origins = {"v7": index(args.v7 / "data/Raw_Index.csv"),
               "m25b": index(args.references / "m25b/Manifest.csv")}
    for family, entries in origins.items():
        for r in entries:
            raw = Path(r["path"])
            if raw.parts[0] != "raw":
                continue
            case = r["case"] if family == "v7" else raw.parts[1].split("_", 1)[-1]
            if family == "m25b" and raw.parts[1] != (
                ("V0_" if case in {"ZERO_F", "ZERO_SQ"} else "CTRL_") + case
            ):
                continue
            path = args.references / family / case / raw.name
            if path.is_file():
                rows.append((family, r["path"], *check(path, r)))
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("source", "fixed_path", "bytes", "sha256"))
        writer.writerows(rows)
    print(f"verified {len(rows)} obtained originals")


if __name__ == "__main__":
    main()
