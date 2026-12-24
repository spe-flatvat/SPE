"""Embed approved aggregate JSON in the offline comparison template."""
import json
from pathlib import Path
import sys

source, target = map(Path, sys.argv[1:])
data = json.loads(source.read_text(encoding="utf-8"))
if data["schema"] != 1 or not data["cases"] or not data["metrics"]:
    raise ValueError("Missing version-one comparison data")
ids = [case["id"] for case in data["cases"]]
if len(ids) != len(set(ids)):
    raise ValueError("Duplicate case IDs")
for case in data["cases"]:
    years = [r["year"] for r in case["annual"]]
    if not years or years != sorted(set(years)) or years[-1] != case["last"]:
        raise ValueError(case["id"])
encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
template = Path(__file__).with_name("Comparison.template.html").read_text(encoding="utf-8")
target.write_text(template.replace("/*PAYLOAD*/", encoded), encoding="utf-8")
