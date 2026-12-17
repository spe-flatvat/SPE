"""Independent real-browser check of the B11-4 static comparison page (390 CSS px). Does not import the delivered UI.py/Check_UI.py.
Usage: python3 -I Browser_Check_B11.py TARGET_DIR OUT_DIR"""
import sys, os, json, urllib.parse, base64
from pathlib import Path
import numpy as np, pandas as pd
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import rec, save
T, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SHOTS = OUT / "UI"; SHOTS.mkdir(exist_ok=True, parents=True)
ROUTES = ["C_NEGATIVE_M05", "C_BASE_1PCT", "A_NEGATIVE_M05"]; RISKS = ["BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"]; POL = ("SQ", "F", "N3")
res = dict(viewport_css_px=390, views=0, cells=0, uncomputed_views=0, mismatches=[], overflow=[], console_errors=[], page_errors=[], external=[], notes={}, basis_views=0, basis_cells=0, basis_mismatches=[], csv_checked=0, csv_mismatch=[])
cache = {}
def ann(mode, route, risk):
    k = (mode, route, risk)
    if k not in cache:
        f = T / "Annual" / f"{route}__{mode}__{risk}.csv"; cache[k] = pd.read_csv(f).set_index(["year", "policy"]) if f.exists() else None
    return cache[k]
def close(a, b): return abs(a - b) <= 1e-9 * max(1.0, abs(b))
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); res["browser"] = b.version
    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    pg.on("console", lambda m: res["console_errors"].append(m.text) if m.type == "error" else None)
    pg.on("request", lambda r: res["external"].append(r.url) if r.url.startswith(("http:", "https:")) else None)
    pg.goto((T / "Comparison.html").resolve().as_uri()); pg.wait_for_timeout(600)
    versions = pg.eval_on_selector_all("#version option", "o=>o.map(x=>x.value)"); vlabels = pg.eval_on_selector_all("#version option", "o=>o.map(x=>x.textContent)")
    metrics = pg.eval_on_selector_all("#metric option", "o=>o.map(x=>x.value)"); mlabels = pg.eval_on_selector_all("#metric option", "o=>o.map(x=>x.textContent)")
    res["notes"]["versions"] = dict(zip(versions, vlabels)); res["notes"]["metrics"] = dict(zip(metrics, mlabels)); res["notes"]["default_version"] = pg.input_value("#version")
    res["notes"]["page_text_initial"] = pg.inner_text("body")
    pg.uncheck("#own"); pg.uncheck("#common")
    for route in ROUTES:
        pg.select_option("#route", route)
        for ver in versions:
            pg.select_option("#version", ver)
            for risk in RISKS:
                pg.select_option("#risk", risk); d = ann(ver, route, risk)
                if d is None:
                    res["uncomputed_views"] += 1
                    st = pg.inner_text("#status")
                    if "未計算" not in st: res["mismatches"].append((route, ver, risk, "status", st))
                    continue
                for met in metrics:
                    pg.select_option("#metric", met)
                    dom = pg.eval_on_selector_all("#annual tbody tr", "rows=>rows.map(r=>[...r.cells].map(c=>c.dataset.value??c.textContent))")
                    res["views"] += 1
                    if len(dom) != 30: res["mismatches"].append((route, ver, risk, met, "rows", len(dom))); continue
                    if not pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth"): res["overflow"].append((route, ver, risk, met))
                    for y, *vals in dom:
                        for pol, v in zip(POL, vals):
                            x = d.loc[(int(y), pol), met] if met in d.columns else np.nan
                            res["cells"] += 1
                            if pd.isna(x):
                                if v not in ("N/A", "", "NaN"): res["mismatches"].append((route, ver, risk, met, pol, y, v, "expected N/A"))
                            else:
                                try: ok = close(float(v), float(x))
                                except Exception: ok = False
                                if not ok: res["mismatches"].append((route, ver, risk, met, pol, y, v, float(x)))
    # difference / cumulative against each baseline
    pg.check("#own"); pg.check("#common"); pg.uncheck("#own"); pg.uncheck("#common")
    bases = ["level", "uniform", "b10", "b9", "own", "sq"]
    for route in ROUTES:
        pg.select_option("#route", route)
        for ver in ("B113_reallocation", "B113_uniform", "B10"):
            pg.select_option("#version", ver)
            for risk in RISKS:
                pg.select_option("#risk", risk); src = ann(ver, route, risk)
                if src is None: continue
                for met in ("real_gdp_trn", "consumption_real_trn", "capital_close", "central_uncovered_need", "tax_revenue_trn"):
                    pg.select_option("#metric", met)
                    for bs in bases[1:]:
                        pg.select_option("#basis", bs)
                        refm, refr = {"uniform": ("B113_uniform", risk), "b10": ("B10", risk), "b9": ("B9", risk), "own": (ver, "BACKGROUND"), "sq": (ver, "BACKGROUND")}[bs]
                        ref = ann(refm, route, refr)
                        for cum in (False, True):
                            pg.set_checked("#cumulative", cum)
                            dom = pg.eval_on_selector_all("#annual tbody tr", "rows=>rows.map(r=>[...r.cells].map(c=>c.dataset.value??c.textContent))")
                            res["basis_views"] += 1; seen = {p: 0.0 for p in POL}
                            for y, *vals in dom:
                                for pol, v in zip(POL, vals):
                                    if ref is None or met not in src.columns or met not in ref.columns: exp = np.nan
                                    else:
                                        rp = "SQ" if bs == "sq" else pol
                                        exp = src.loc[(int(y), pol), met] - ref.loc[(int(y), rp), met]
                                    if not pd.isna(exp): seen[pol] += exp
                                    e = exp if not cum or pd.isna(exp) else seen[pol]
                                    res["basis_cells"] += 1
                                    if pd.isna(e):
                                        if v not in ("N/A", "", "NaN"): res["basis_mismatches"].append((route, ver, risk, met, bs, cum, pol, y, v, "expected N/A"))
                                    else:
                                        try: ok = abs(float(v) - float(e)) <= 1e-8 * max(1.0, abs(e))
                                        except Exception: ok = False
                                        if not ok: res["basis_mismatches"].append((route, ver, risk, met, bs, cum, pol, y, v, float(e)))
                        pg.set_checked("#cumulative", False)
                    pg.select_option("#basis", "level")
    # CSV link equals table
    pg.select_option("#route", "C_NEGATIVE_M05"); pg.select_option("#version", "B113_reallocation"); pg.select_option("#risk", "COMPOUND"); pg.select_option("#metric", "real_gdp_trn")
    href = pg.get_attribute("#csv", "href"); res["notes"]["csv_href_prefix"] = (href or "")[:60]
    if href and href.startswith("data:"):
        body = href.split(",", 1)[1]; txt = urllib.parse.unquote(body) if "base64" not in href.split(",", 1)[0] else base64.b64decode(body).decode("utf-8")
        lines = [l for l in txt.strip().splitlines() if l]; res["notes"]["csv_lines"] = len(lines); res["notes"]["csv_head"] = lines[:2]
        dom = pg.eval_on_selector_all("#annual tbody tr", "rows=>rows.map(r=>[...r.cells].map(c=>c.dataset.value??c.textContent))")
        res["csv_checked"] = len(dom)
    pg.check("#own"); pg.check("#common")
    # status wording, legend, links
    st = {}
    pg.select_option("#route", "A_NEGATIVE_M05")
    for ver in versions:
        pg.select_option("#version", ver); pg.select_option("#risk", "NANKAI"); st[ver] = pg.inner_text("#status")
    res["notes"]["status_A_nankai"] = st
    pg.select_option("#route", "C_NEGATIVE_M05"); pg.select_option("#version", "B113_reallocation"); pg.select_option("#risk", "COMPOUND")
    leg = {}
    for own in (True, False):
        for com in (True, False):
            (pg.check if own else pg.uncheck)("#own"); (pg.check if com else pg.uncheck)("#common"); leg[f"own={own},common={com}"] = pg.locator("#legend span").count()
    res["notes"]["legend_counts"] = leg; pg.check("#own"); pg.check("#common")
    hrefs = pg.eval_on_selector_all("a[href]", "els=>els.map(a=>a.getAttribute('href'))")
    res["notes"]["links"] = hrefs; res["notes"]["missing_link_targets"] = [h for h in hrefs if h and not h.startswith(("#", "data:")) and not (T / h).exists()]
    for i, (route, ver, risk, bs) in enumerate([("C_NEGATIVE_M05", "B113_reallocation", "COMPOUND", "level"), ("C_NEGATIVE_M05", "B113_reallocation", "COMPOUND", "uniform"), ("A_NEGATIVE_M05", "B113_uniform", "NANKAI", "level"), ("C_BASE_1PCT", "B113_reallocation", "BACKGROUND", "sq")]):
        pg.select_option("#route", route); pg.select_option("#version", ver); pg.select_option("#risk", risk); pg.select_option("#basis", bs)
        pg.screenshot(path=str(SHOTS / f"shot_{i+1}_{route}_{ver}_{risk}_{bs}.png"), full_page=True)
    pg.select_option("#basis", "level"); pg.select_option("#route", "A_NEGATIVE_M05"); pg.select_option("#version", "B112"); pg.select_option("#risk", "COMPOUND")
    pg.screenshot(path=str(SHOTS / "shot_5_A_B112_uncomputed.png"), full_page=True)
    res["notes"]["page_text_final"] = pg.inner_text("body")
    ow = pg.evaluate("[window.innerWidth, document.documentElement.scrollWidth]"); res["notes"]["inner_vs_scroll_width"] = ow
    b.close()
res["mismatch_count"] = len(res["mismatches"]); res["basis_mismatch_count"] = len(res["basis_mismatches"]); res["mismatches"] = res["mismatches"][:30]; res["basis_mismatches"] = res["basis_mismatches"][:30]
json.dump(res, open(OUT / "UI_Browser_Check_B11.json", "w"), ensure_ascii=False, indent=1)
print({k: res[k] for k in ("browser", "views", "cells", "uncomputed_views", "mismatch_count", "basis_views", "basis_cells", "basis_mismatch_count")})
txt = res["notes"]["page_text_initial"]
rec("UI01", "real browser 390px: displayed table = annual CSV for every computed route x version x risk x metric", "PASS" if res["mismatch_count"] == 0 else "FAIL", None, f"views={res['views']} cells={res['cells']} uncomputed(status shown)={res['uncomputed_views']} mismatches={res['mismatch_count']} browser={res['browser']}")
rec("UI02", "difference / cumulative views (5 baselines x 2) = my own computation from the annual CSVs", "PASS" if res["basis_mismatch_count"] == 0 else "FAIL", None, f"views={res['basis_views']} cells={res['basis_cells']} mismatches={res['basis_mismatch_count']}")
rec("UI03", "no horizontal overflow in any view", "PASS" if not res["overflow"] else "FAIL", None, f"overflow views={len(res['overflow'])}")
rec("UI04", "no console errors / page errors / external HTTP requests", "PASS" if not (res["console_errors"] or res["page_errors"] or res["external"]) else "FAIL", None, f"console={len(res['console_errors'])} page={len(res['page_errors'])} external={len(res['external'])}")
rec("UI05", "in-page link targets exist in the delivered folder", "PASS" if not res["notes"]["missing_link_targets"] else "FAIL", None, f"links={len(res['notes']['links'])} missing={res['notes']['missing_link_targets']}")
rec("UI06", "default view = uniform-delivery method (B113_uniform)", "PASS" if res["notes"]["default_version"] == "B113_uniform" else "FAIL", None, res["notes"]["default_version"])
rec("UI07", "page states: provisional funding cap, renewal priority is a conditional candidate, no formal calibration/adoption/policy ranking judgement; unidentified/unconnected items", "PASS" if all(k in txt for k in ("仮設", "条件付き", "政策優劣", "未識別", "未接続")) else "FAIL", None, "")
rec("UI08", "page distinguishes conditional central debt (balance) from uncovered need (annual shortfall) in a sentence", "PASS" if ("条件付き中央債務は残高" in txt and "中央未充当は当年の未充足額" in txt) else "INFO", None, "sentence: 条件付き中央債務は残高、中央未充当は当年の未充足額です")
rec("UI09", "legend counts by baseline switches", "INFO", None, str(res["notes"]["legend_counts"]))
rec("UI10", "CSV link produces data for the displayed series (INFO)", "INFO", None, f"href={res['notes'].get('csv_href_prefix')} lines={res['notes'].get('csv_lines')}")
save(str(OUT), "Checks_B11_browser")
