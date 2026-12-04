"""Reuse the pinned C4 fiscal adapter and C5 decomposition."""
import csv
from html import escape
import io
import json
import math
import subprocess
import sys


def integrate(repo, out, cfg):
    import C4
    import C4_Fiscal as fixed

    delivery = out / "deliver"
    delivery.mkdir()
    collected, checks = [], {}
    primary = cfg["primary"]
    rc, rp = cfg["representative"]

    def collect(repo, out, rows, verification, comparison, config):
        collected.extend(r for r in rows if r["mode"] in ("OFF", "BOTH", primary)
                         or (r["condition"], r["path"]) == (rc, rp))
        checks.update(verification)

    def read_inputs(out, mode, path, conditions):
        return {k: v for c in conditions for k, v in fixed.inputs(
            out, mode if (out / "traces" / mode / f"{c}_{path}").exists() else primary, path, [c]).items()}

    source = (out / "support/C4_Fiscal.py").read_text()
    source = source[source.index("def integrate("):source.index("def finish(")]
    source = C4.hook(source, 'if mode == "OFF" else ("N3",)',
                     'if mode != "BOTH" else ("N3",)')
    source = C4.hook(source, '            for mode in MODES:\n                for policy',
                     '            for mode in MODES:\n'
                     '                conds = config["conditions"] if mode in standard else [representative]\n'
                     '                for policy')
    ns = dict(vars(fixed), inputs=read_inputs, finish=collect,
              standard=("OFF", "BOTH", primary), representative=rc)
    exec(compile(source, "fixed_c4_fiscal_driver", "exec"), ns)
    for path in cfg["paths"]:
        modes = list(cfg["common_modes"]) if path == rp else [primary]
        ns["MODES"] = ("OFF", "BOTH", *modes)
        ns["integrate"](repo, out, dict(cfg, paths=[path]))

    legacy_max = 0.0
    c5_records = {}
    parts = ("supply_side_core", "supply_absorbed", "demand_C", "demand_I", "demand_other")
    for mode in ("OFF", "BOTH", *cfg["common_modes"]):
        c5config = json.loads((out / "support/C5_Config.json").read_text())
        if mode not in ("OFF", "BOTH", primary):
            c5config.update(conditions=[rc], paths=[rp])
        config_path = out / f"c5_{mode}.json"
        C4.dump(config_path, c5config)
        dest = out / "c5" / mode
        subprocess.run([sys.executable, "-B", str(out / "support/C5.py"), "--config", str(config_path),
                        "--raw", str(out / "traces" / mode), "--out", str(dest)], check=True)
        for row in fixed.read_csv(dest / "C5_Annual.csv"):
            k = (mode, row["condition"], row["path"], int(row["year"]), row["policy"])
            c5_records[k] = row

    def key(r):
        return r["mode"], r["condition"], r["path"], int(r["year"]), r["policy"]

    index = {key(r): r for r in collected}
    errors = []
    for path in cfg["paths"]:
        pin = C4.blob(repo, "10e49fdaf8970827918a57781a6d3bc75f896471",
                      f"handoff/chatgpt-c4-economic-fiscal-addon-20261205/C4_Annual_{path}.csv")
        for prior in csv.DictReader(io.StringIO(pin.decode())):
            if prior["mode"] not in ("OFF", "BOTH"):
                continue
            current = index[key(prior)]
            fields = ("real_gdp_trn","nominal_gdp_trn","real_wage_proxy_man","pb",
                      "conditional_debt","conditional_net_interest","central_conditional_refunding")
            for col in fields:
                gap = abs(float(prior[col]) - current[col])
                legacy_max = max(legacy_max, gap)
                fixed.near(gap, 0, f"fixed C4 {col}", 1e-8)

    bridge = []
    for (mode, c, path, year, policy), r in index.items():
        k = c, path, year, policy
        off = c5_records["OFF", *k]
        baseline = c5_records["BOTH", *k] if policy == "N3" else off
        record = c5_records[mode, *k]
        delta = {p: float(record[p]) - float(baseline[p]) for p in parts}
        gap = float(record["total_vs_SQ"]) - float(baseline["total_vs_SQ"])
        fixed.near(sum(delta.values()), gap, "C5 delta relative to SQ", 1e-8)
        move_sq = float(c5_records[mode, c, path, year, "SQ"]["real_gdp_trn"]) - float(
            c5_records["OFF", c, path, year, "SQ"]["real_gdp_trn"])
        fixed.near(r["real_gdp_trn"] - float(baseline["real_gdp_trn"]), gap + move_sq, "C5 GDP delta", 1e-8)
        bridge.append(dict(mode=mode, **record, **{"delta_" + p: v for p, v in delta.items()},
                           change_vs_legacy_policy_gap=gap, change_in_sq_gdp=move_sq,
                           change_vs_legacy_gdp=gap+move_sq))
        if mode.startswith("COMMON") and year == 2026:
            for col in ("real_gdp_trn", "nominal_gdp_trn", "real_wage_proxy_man", "pb", "conditional_debt"):
                fixed.near(r[col], index["OFF", *k][col], "2026 " + col, 1e-8)

    for (mode, c, path, year, policy), row in index.items():
        if (mode.endswith("_OFF") and policy in ("SQ", "F")):
            for col in ("real_gdp_trn", "real_wage_proxy_man", "pb", "conditional_debt"):
                fixed.near(row[col], index[primary,c,path,year,policy][col], "switch isolation " + col, 1e-8)

    diagnostics = {}
    for (mode, c, p, y, policy), row in index.items():
        folder = out / "traces" / mode / f"{c}_{p}"
        job = mode, c, p
        if job not in diagnostics:
            sq, native, n3 = json.loads((folder / "common_n3.json").read_text())
            f = json.loads((folder / "f/F_Runtime_Trace.json").read_text())["years"]
            offsq = json.loads((out / "traces/OFF" / f"{c}_{p}/common_n3.json").read_text())[0]
            extra = folder / "C41_Index.json"
            year_info = json.loads(extra.read_text()) if extra.exists() else None
            cells = json.loads((folder / "C4_Fiscal_Trace.json").read_text())["cells"]
            grouped = {y: [] for y in fixed.YEARS}
            for cell in cells:
                grouped[cell["year"]].append(cell)
            diagnostics[job] = sq, native, f, offsq, year_info, grouped
        sq, native, f, offsq, year_info, grouped = diagnostics[job]
        i = y - 2026
        labor = {"SQ": sq[i], "N3": native[i], "F": f[i]}[policy]["labor"]
        cells = grouped[y] if policy == "N3" else []
        row.update(effective_labor=labor, output_per_effective_worker=row["real_gdp_trn"]/labor,
                   implicit_price=row["nominal_gdp_trn"]/row["real_gdp_trn"],
                   anchor_sq_output_per_worker_2026_ratio=(offsq[i]["Y"]/offsq[i]["labor"])/(offsq[0]["Y"]/offsq[0]["labor"]),
                   applied_core_productivity=year_info["core_productivity"][i] if year_info else None,
                   common_wage_factor=year_info["factor"][i] if year_info else None,
                   common_household_adjustment_trn=year_info["adjustment"][i] if year_info else None,
                   real_wage_vs_own_2026=row["real_wage_proxy_man"]/index[mode,c,p,2026,policy]["real_wage_proxy_man"],
                   eligible_5m_households=sum(x["households"] for x in cells if x["eligible_5m"]) if cells else None,
                   modeled_households=sum(x["households"] for x in cells) if cells else None,
                   old_national_tax_trn=sum(x["c41_oldtax"] for x in cells) if cells and year_info else None,
                   old_local_tax_trn=sum(x["c41_localtax"] for x in cells) if cells and year_info else None,
                   old_premiums_trn=sum(x["c41_premium"] for x in cells) if cells and year_info else None)
        legacy = index["BOTH" if policy == "N3" else "OFF", c,p,y,policy]
        for metric in ("real_gdp_trn", "nominal_gdp_trn", "real_wage_proxy_man", "gross_income",
                       "household_resource_nominal_trn", "consumption_real_trn", "investment_real_trn",
                       "tax_revenue_trn", "pb", "conditional_debt", "conditional_debt_pct_gdp",
                       "conditional_net_interest", "central_conditional_refunding"):
            row["delta_legacy_" + metric] = None if row[metric] is None else row[metric] - legacy[metric]
        for col, value in row.items():
            if isinstance(value, float) and not math.isfinite(value):
                errors.append((job, y, policy, col))

    if errors or len(index) != len(collected) or len(index) != 2130:
        raise ValueError(("coverage or finite values", len(index), len(collected), errors[:3]))
    for path in cfg["paths"]:
        fixed.write_csv(delivery / f"Annual_{path}.csv", [r for r in collected if r["path"] == path])
        fixed.write_csv(delivery / f"C5_{path}.csv", [r for r in bridge if r["path"] == path])
    C4.dump(delivery / "Validation.json", dict(annual_rows=len(index), c5_bridges=len(bridge),
            fixed_legacy_max_abs_delta=legacy_max, anchor_2026_reconciliation="PASS",
            c5_gdp_bridge="PASS", sq_f_tax_premium_switch_isolation="PASS", finite_numeric_values="PASS", fiscal_checks=checks))
    focus = [r for r in collected if (r["condition"],r["path"],r["year"]) == (rc,rp,2055)]
    cols = ["mode","policy","real_wage_vs_own_2026","gross_income","consumption_real_trn",
            "real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","pb","conditional_debt",
            "conditional_net_interest","central_conditional_refunding","eligible_5m_households"]
    def cell(v):
        return "" if v is None else format(v, ",.4f") if isinstance(v,float) else escape(str(v))
    table = "<thead><tr>" + "".join(f"<th scope=col>{k}</th>" for k in cols) + "</tr></thead>"
    table += "<tbody>" + "".join("<tr>" + "".join(f"<td>{cell(r[k])}</td>" for k in cols) + "</tr>" for r in focus) + "</tbody>"
    annual_links = " ".join(f'<a href="Annual_{p}.csv">{p} 年次</a> · <a href="C5_{p}.csv">C5</a><br>' for p in cfg["paths"])
    (delivery / "Comparison.html").write_text(
        '<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>SPE C4.1</title><style>body{font:16px system-ui;margin:2rem;color:#172938;background:#f7f9fa}'
        'table{border-collapse:collapse;background:white}th,td{padding:.6rem;border:1px solid #cddbe2;text-align:right}th{background:#dcecf0}'
        '.scroll{overflow:auto}a{color:#115d75}</style><h1>SPE C4.1 比較</h1><h2>条件C・−0.5%経路・2055年</h2>'
        '<p>賃金は各ケースの2026年比。金額は兆円、世帯数はモデル上の推計世帯数。</p>'
        f'<div class="scroll"><table>{table}</table></div><h2>年次データ</h2>{annual_links}</html>',
        encoding="utf-8")
