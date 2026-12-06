"""Read-only C5 output for fixed diagnostics, sensitivity traces, or M20 outputs."""
import argparse
import csv
import hashlib
import html
import io
from itertools import product
import json
from math import isfinite
from pathlib import Path
import subprocess
import sys

POLICIES = ("SQ", "F", "N3")
PARTS = ("supply_side_core", "supply_absorbed", "demand_C", "demand_I", "demand_other")
SOURCE_PARTS = ("supply_side_core_labor", "supply_side_absorbed_capacity", "demand_C", "demand_I", "other")
HERE = Path(__file__).resolve().parent


def number(value):
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"Nonfinite input: {value}")
    return result


def indexed(rows, key):
    result = {}
    for row in rows:
        k = key(row)
        if k in result:
            raise ValueError(f"Duplicate key: {k}")
        result[k] = row
    return result


def read_csv(data):
    return csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))


def read_input(repo, directory, spec):
    if directory is not None:
        data = (directory / spec["name"]).read_bytes()
    else:
        data = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob",
                                        spec["commit"] + ":" + spec["path"]])
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError(f"SHA-256 mismatch: {spec['name']}")
    return read_csv(data)


def output_row(key, gdp, sq, desired, capacity, unmet, parts, eps, source):
    gap = gdp - sq
    if parts is not None and abs(gap - sum(parts)) > eps:
        raise ValueError(f"Decomposition does not reconcile: {key}")
    if desired is not None:
        if abs(unmet - max(0, desired - capacity)) > eps or abs(gdp - min(desired, capacity)) > eps:
            raise ValueError(f"Capacity identity does not reconcile: {key}")
    condition, path, year, policy = key
    return dict(condition=condition, path=path, year=year, policy=policy, source=source,
                real_gdp_trn=gdp, total_vs_SQ=gap,
                **dict(zip(PARTS, parts if parts is not None else [None] * len(PARTS))),
                supply_effect=sum(parts[:2]) if parts is not None else None,
                demand_CI=sum(parts[2:4]) if parts is not None else None,
                headroom=capacity - desired if desired is not None else None,
                potential=capacity, desired=desired, unmet=unmet,
                binding=int(unmet > eps) if unmet is not None else None)


def fixed_rows(config, repo, directory):
    def key(r):
        return r["condition"], r["path"], int(r["year"]), r["policy"]

    inputs = config["inputs"]
    annual = indexed(read_input(repo, directory, inputs["annual"]), key)
    decomp = indexed(read_input(repo, directory, inputs["decomposition"]), key)
    keys = list(product(config["conditions"], config["paths"],
                        range(config["first_year"], config["last_year"] + 1), POLICIES))
    if set(annual) != set(keys) or set(decomp) != {k for k in keys if k[-1] != "SQ"}:
        raise ValueError("Fixed input coverage differs from config")
    eps = config["tolerance_trn"]
    for k in keys:
        r = annual[k]
        sq = number(annual[(*k[:3], "SQ")]["real_gdp_trn"])
        gdp, desired, capacity, unmet = map(number, (r[x] for x in
            ("real_gdp_trn", "desired_trn", "capacity_trn", "unmet_trn")))
        parts = [0.0] * 5
        if k in decomp:
            original = decomp[k]
            if abs(gdp - sq - number(original["total_vs_SQ"])) > eps:
                raise ValueError(f"Source SQ difference mismatch: {k}")
            parts = [number(original[col]) for col in SOURCE_PARTS]
        result = output_row(k, gdp, sq, desired, capacity, unmet, parts, eps, "fixed_sensitivity")
        if result["binding"] != int(r["binding"]):
            raise ValueError(f"Source binding flag mismatch: {k}")
        yield result


def trace_rows(config, root):
    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))

    eps = config["tolerance_trn"]
    for c, p in product(config["conditions"], config["paths"]):
        job = root / f"{c}_{p}"
        f = load(job / "f.json")[0]
        trace = load(job / "f/F_Runtime_Trace.json")["years"]
        common = load(job / "common_n3.json")
        for year, rows in zip(range(config["first_year"], config["last_year"] + 1),
                              zip(common[0], f, trace, common[2], strict=True), strict=True):
            s, fr, ft, n = rows
            if any(int(r["year"]) != year for r in rows):
                raise ValueError(f"Misaligned traces: {c}, {p}, {year}")
            sq = number(s["Y"])
            fgdp, ngdp = number(fr["real_gdp_trn"]), number(n["real_GDP_trn"])
            fparts = [number(ft["coreY"]) - number(s["coreY"]),
                      config["capacity_absorption"] * (number(ft["supply"]) - number(s["supply"])),
                      number(ft["C"]) - number(s["C"]), number(ft["I"]) - number(s["I"])]
            fparts.append(fgdp - sq - sum(fparts))
            nparts = [number(n["GDP_" + name + "_difference_trn"]) for name in ("core", "supply", "C", "I")]
            nparts.append(number(n["GDP_other_difference_trn"]) + number(n["GDP_unmet_difference_trn"]))
            for policy, gdp, row, fields, parts in (
                ("SQ", sq, s, ("desired", "capacity", "unmet"), [0.0] * 5),
                ("F", fgdp, ft, ("desired", "capacity", "unmet"), fparts),
                ("N3", ngdp, n, ("desired_real_GDP_trn", "supply_ceiling_real_trn", "unmet_demand_real_trn"), nparts),
            ):
                yield output_row((c, p, year, policy), gdp, sq, *(number(row[k]) for k in fields),
                                 parts, eps, "sensitivity_trace")


def m20_rows(config, root):
    """Consume unchanged Run.py outputs. Keep unavailable traces blank."""
    with (root / "comparison/Annual_Comparison.csv").open(encoding="utf-8", newline="") as stream:
        annual = indexed((r for r in csv.DictReader(stream) if r["scope"] == "GENERAL_GOVERNMENT"),
                         lambda r: (r["condition"], int(r["year"]), r["policy"]))
    with (root / "dynamics/Annual.csv").open(encoding="utf-8", newline="") as stream:
        dynamics = indexed(csv.DictReader(stream),
                           lambda r: (r["condition"], int(r["year"]), r["case"]))
    eps = config["tolerance_trn"]
    for (c, year, policy), record in sorted(annual.items()):
        gdp = number(record["real_gdp_trn"])
        sq = number(annual[(c, year, "SQ")]["real_gdp_trn"])
        dyn = dynamics.get((c, year, policy), {})
        fields = [dyn.get(k) for k in ("desired_real_trn", "capacity_real_trn", "unmet_real_trn")]
        quantities = [None] * 3
        if all(x not in (None, "", "N/A") for x in fields):
            if abs(number(dyn["real_gdp_trn"]) - gdp) <= eps:
                quantities = list(map(number, fields))
        yield output_row((c, "M20_PRIMARY", year, policy), gdp, sq, *quantities,
                         [0.0] * 5 if policy == "SQ" else None, eps, "m20_integrated")


def write(rows, output):
    if not rows:
        raise ValueError("Empty input")
    output.mkdir(parents=True, exist_ok=False)
    columns = list(rows[0])
    with (output / "C5_Annual.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, columns)
        writer.writeheader()
        writer.writerows(rows)
    esc = html.escape
    def cell(value):
        return esc("—" if value is None else f"{value:.6f}" if isinstance(value, float) else str(value))
    headings = "".join(f'<th scope="col">{esc(k)}</th>' for k in columns)
    body = "".join("<tr>" + "".join(f"<td>{cell(r[k])}</td>" for k in columns) + "</tr>" for r in rows)
    # Reuse the prototype's standalone table and client-side substring filter.
    page = """<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>SPE C5｜需要・供給分解</title>
<style>body{font:15px system-ui;margin:24px;color:#172a3a}main{max-width:1400px;margin:auto}
input{padding:8px;margin-bottom:12px}section{overflow:auto;max-height:72vh}table{border-collapse:collapse}
td,th{padding:8px;border:1px solid #cbd5df;text-align:right;white-space:nowrap}
th{position:sticky;top:0;background:#e8eff6}tr:nth-child(even){background:#f6f9fc}</style>
<main><h1>SPE C5｜需要・供給分解</h1>
<p>実質兆円（2026年価格）。同条件・同年・同経路のSQとの差。potentialはモデル内の供給上限。
demand_otherは残差（N3では未充足需要の寄与を含む）。—は指標の原票なし。全国推計妥当性は未検証。</p>
<label>条件・経路・年・施策で絞り込み <input id="query" type="search"
oninput="for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())"></label>
<section aria-label="年次比較"><table><thead><tr>"""
    (output / "C5_Comparison.html").write_text(page + headings + "</tr></thead><tbody>" + body
                                                 + "</tbody></table></section></main></html>\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--repo", type=Path)
    mode.add_argument("--inputs", type=Path)
    mode.add_argument("--raw", type=Path)
    mode.add_argument("--m20-output", type=Path)
    parser.add_argument("--config", type=Path, default=HERE / "C5_Config.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    source = next(p.resolve() for p in (args.repo, args.inputs, args.raw, args.m20_output) if p is not None)
    if args.out.resolve().is_relative_to(source):
        parser.error("--out must be outside the input directory or repository")
    if args.raw:
        rows = list(trace_rows(config, source))
    elif args.m20_output:
        rows = list(m20_rows(config, source))
    else:
        rows = list(fixed_rows(config, args.repo, args.inputs))
    write(rows, args.out)
    print(f"{len(rows)} rows, {len({(r['condition'], r['path'], r['policy']) for r in rows})} cases")


if __name__ == "__main__":
    sys.exit(main())
