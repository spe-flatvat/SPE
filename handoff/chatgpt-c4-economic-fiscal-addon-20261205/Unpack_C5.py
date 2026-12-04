"""Restore C5 --raw directories from the preserved C4 trace projections."""
import argparse
import json
from pathlib import Path

MODES = ("OFF", "INCOME", "WAGE", "BOTH")


def unpack(source, output):
    output.mkdir()
    for condition in ("A", "C"):
        data = json.loads((source / f"C4_C5_Traces_{condition}.json").read_text())
        fields = data["fields"]
        for path, job in data["jobs"].items():
            def rows(name):
                keys = fields[name if name in fields else "N3"]
                return [dict(zip(keys, values, strict=True)) for values in job[name]]
            sq, f, trace = rows("SQ"), rows("F"), rows("FT")
            for mode in MODES:
                dest = output / mode / f"{condition}_{path}"
                (dest / "f").mkdir(parents=True)
                for name, value in (("f.json", [f]), ("f/F_Runtime_Trace.json", {"years":trace}),
                                    ("common_n3.json", [sq, None, rows(mode)])):
                    (dest / name).write_text(json.dumps(value), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    unpack(args.source, args.output)
