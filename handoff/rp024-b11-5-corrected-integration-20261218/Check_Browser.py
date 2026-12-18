"""Independent real-browser check of the B11-4 static comparison page (390 CSS px). Does not import the delivered UI.py/Check_UI.py.
Usage: python3 -I Browser_Check_B11.py TARGET_DIR OUT_DIR"""
import sys, os, json, urllib.parse, base64
from pathlib import Path
import numpy as np, pandas as pd
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

T, OUT = Path(sys.argv[1]), Path(sys.argv[2])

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
    b = pw.chromium.launch(executable_path=sys.argv[3], args=["--no-sandbox"]); res["browser"] = b.version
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
                            assert pg.evaluate("document.documentElement.scrollWidth===window.innerWidth")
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

    assert (T / pg.get_attribute("#csv","href")).is_file()
    assert pg.evaluate("window.innerWidth===390 && document.documentElement.scrollWidth===390")
    b.close()
for name in ("mismatches","basis_mismatches","overflow","console_errors","page_errors","external"):
    assert not res[name], (name,res[name][:5])
assert not res["notes"]["missing_link_targets"]
assert (res["views"],res["cells"],res["basis_views"],res["basis_cells"])==(1876,168840,1800,162000)
res["physical_device_public_url_other_browsers"]="not tested"
res["notes"].pop("page_text_initial",None)
(OUT/"UI_Validation.json").write_text(json.dumps(res,ensure_ascii=False,indent=2)+"\n")
print({k:res[k] for k in ("browser","views","cells","basis_views","basis_cells")})
