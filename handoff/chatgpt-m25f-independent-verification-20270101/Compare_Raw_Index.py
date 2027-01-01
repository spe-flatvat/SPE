"""Compare exact generated file coverage and contents against prior fixed indexes."""
import argparse
import csv
import hashlib
from pathlib import Path


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    p = argparse.ArgumentParser()
    for field in ("runs", "v7_index", "m25b_index", "m25e_index", "output"):
        p.add_argument(field, type=Path)
    a = p.parse_args()
    formal = rows(a.v7_index)
    m25b = rows(a.m25b_index)
    m25e = rows(a.m25e_index)
    by_tag = {d.name[2:]: d for d in a.runs.glob("X_*") if (d / "Kernel_ON_Annual.csv").is_file()}
    output = []
    for tag, root in sorted(by_tag.items()):
        variant, case = tag.split("_", 1)
        targets = {}
        if variant in {"O", "OFF"}:
            targets["v7"] = {r["path"].split(f"/X_{case}/", 1)[1]: r for r in formal if r["case"] == case}
            prefix = f"raw/{'V0' if case in {'ZERO_SQ','ZERO_F'} else 'CTRL'}_{case}/"
            targets["m25b"] = {r["path"][len(prefix):]: r for r in m25b if r["path"].startswith(prefix)}
        else:
            prefix = f"raw/{tag}/"
            targets["m25e"] = {r["path"][len(prefix):]: r for r in m25e if r["path"].startswith(prefix)}
        generated = {x.name: x for x in root.glob("*.csv")}
        if (root / "stage/Manifest.csv").is_file():
            generated["stage/Manifest.csv"] = root / "stage/Manifest.csv"
        for group, expected in targets.items():
            for name in sorted(expected.keys() | generated.keys()):
                spec = expected.get(name)
                local = generated.get(name)
                actual_hash = hashlib.sha256(local.read_bytes()).hexdigest() if local else ""
                actual_size = local.stat().st_size if local else ""
                status = "EXTRA"
                if spec:
                    status = ("MATCH" if actual_hash == spec["sha256"] and actual_size == int(spec["bytes"])
                              else "DIFFERENT" if local else "MISSING")
                output.append((tag, group, name, actual_size, actual_hash,
                               spec["bytes"] if spec else "", spec["sha256"] if spec else "", status))
    with a.output.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("tag", "reference", "relative_path", "bytes", "sha256", "ref_bytes", "ref_sha256", "status"))
        w.writerows(output)


if __name__ == "__main__":
    main()
