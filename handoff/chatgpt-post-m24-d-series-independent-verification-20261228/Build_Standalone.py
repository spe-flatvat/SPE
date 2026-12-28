"""Embed a fixed B0 dataset in the offline comparison UI."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("template", type=Path)
parser.add_argument("data", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
template = args.template.read_text(encoding="utf-8")
marker = "@@B0_DATA@@"
if template.count(marker) != 1:
    parser.error("template must contain one B0 data marker")
dataset = json.loads(args.data.read_text(encoding="utf-8"))
if set(dataset) != {"data", "status"}:
    parser.error("expected data and status in the B0 dataset")
payload = json.dumps(dataset, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
args.output.write_text(template.replace(marker, payload.replace("<", "\\u003c")), encoding="utf-8")
