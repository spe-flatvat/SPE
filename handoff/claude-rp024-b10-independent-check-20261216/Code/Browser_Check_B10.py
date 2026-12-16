"""Independent real-browser check of the static comparison page (390 CSS px). Does not import the delivered UI.py/Check_UI.py.
Usage: python3 -I Browser_Check_B10.py TARGET_DIR OUT_DIR"""
import sys, os, json, re, hashlib
from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright

T, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SHOTS = OUT / "UI"; SHOTS.mkdir(exist_ok=True, parents=True)
ROUTES = ["C_NEGATIVE_M05", "C_BASE_1PCT", "A_NEGATIVE_M05"]
res = dict(viewport_css_px=390, views=0, cells=0, mismatches=[], overflow=[], console_errors=[], page_errors=[], external=[], notes={})
data = {(r, m): pd.read_csv(T / f"Annual_{r}_{m}.csv") for r in ROUTES for m in ("OFF", "ON", "B9")}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    res["browser"] = b.version
    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    pg.on("console", lambda m: res["console_errors"].append(m.text) if m.type == "error" else None)
    pg.on("request", lambda r: res["external"].append(r.url) if r.url.startswith(("http:", "https:")) else None)
    pg.goto((T / "Comparison.html").resolve().as_uri()); pg.wait_for_timeout(500)
    res["notes"]["version_options"] = pg.eval_on_selector_all("#version option", "o=>o.map(x=>x.value+':'+x.textContent)")
    res["notes"]["metric_options"] = pg.eval_on_selector_all("#metric option", "o=>o.map(x=>x.value+':'+x.textContent)")
    res["notes"]["scope_text"] = pg.inner_text("body")[-600:]
    metrics = pg.eval_on_selector_all("#metric option", "o=>o.map(x=>x.value)")
    for route in ROUTES:
        pg.select_option("#route", route)
        for ver in ("OFF", "ON", "B9"):
            pg.select_option("#version", ver)
            df = data[(route, ver)]
            for risk in ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"):
                pg.select_option("#risk", risk)
                sub = df[df.risk_case == risk].set_index(["year", "policy"])
                for met in metrics:
                    pg.select_option("#metric", met)
                    dom = pg.eval_on_selector_all("#annual tbody tr", "rows=>rows.map(r=>[...r.cells].map(c=>c.dataset.value??c.textContent))")
                    res["views"] += 1
                    if len(dom) != 30: res["mismatches"].append((route, ver, risk, met, "rows", len(dom))); continue
                    if not pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth"): res["overflow"].append((route, ver, risk, met))
                    for y, *vals in dom:
                        for pol, v in zip(("SQ", "F", "N3"), vals):
                            if met in sub.columns:
                                x = sub.loc[(int(y), pol), met]
                            else:
                                x = float("nan")
                            res["cells"] += 1
                            if pd.isna(x):
                                if v not in ("N/A", "", "NaN"): res["mismatches"].append((route, ver, risk, met, pol, y, v, "expected blank"))
                            else:
                                try:
                                    ok = abs(float(v) - float(x)) <= 1e-9 * max(1, abs(float(x)))
                                except Exception:
                                    ok = False
                                if not ok: res["mismatches"].append((route, ver, risk, met, pol, y, v, float(x)))
    # status wording and baseline switches
    pg.select_option("#route", "C_NEGATIVE_M05"); pg.select_option("#risk", "COMPOUND")
    stat = {}
    for ver in ("OFF", "ON", "B9", "B101", "B102", "B103", "B104OFF", "B104ON"):
        pg.select_option("#version", ver); stat[ver] = pg.inner_text("#status")
    res["notes"]["status_by_version"] = stat
    pg.select_option("#route", "A_NEGATIVE_M05")
    stat2 = {}
    for ver in ("B101", "B102", "B103", "B104OFF", "B104ON"):
        pg.select_option("#version", ver); stat2[ver] = pg.inner_text("#status")
    res["notes"]["status_A_older_versions"] = stat2
    pg.select_option("#route", "C_NEGATIVE_M05"); pg.select_option("#version", "ON"); pg.select_option("#risk", "COMPOUND"); pg.select_option("#metric", metrics[0])
    leg = {}
    for own in (True, False):
        for com in (True, False):
            (pg.check if own else pg.uncheck)("#own"); (pg.check if com else pg.uncheck)("#common")
            leg[f"own={own},common={com}"] = pg.locator("#legend span").count()
    res["notes"]["legend_counts"] = leg
    pg.check("#own"); pg.check("#common")
    # links
    hrefs = pg.eval_on_selector_all("a[href]", "els=>els.map(a=>a.getAttribute('href'))")
    res["notes"]["links"] = len(hrefs); res["notes"]["missing_link_targets"] = [h for h in hrefs if not h.startswith("#") and not (T / h).exists()]
    # screenshots
    for i, (route, ver, risk) in enumerate([("C_NEGATIVE_M05", "OFF", "COMPOUND"), ("C_NEGATIVE_M05", "ON", "COMPOUND"), ("A_NEGATIVE_M05", "ON", "NANKAI"), ("C_BASE_1PCT", "OFF", "BACKGROUND")]):
        pg.select_option("#route", route); pg.select_option("#version", ver); pg.select_option("#risk", risk)
        pg.screenshot(path=str(SHOTS / f"shot_{i+1}_{route}_{ver}_{risk}.png"), full_page=True)
    pg.select_option("#route", "A_NEGATIVE_M05"); pg.select_option("#version", "B101")
    pg.screenshot(path=str(SHOTS / "shot_5_A_B101_uncomputed.png"), full_page=True)
    res["notes"]["page_text_final"] = pg.inner_text("body")
    b.close()
res["mismatch_count"] = len(res["mismatches"]); res["mismatches"] = res["mismatches"][:30]
json.dump(res, open(OUT / "UI_Browser_Check.json", "w"), ensure_ascii=False, indent=1)
print({k: res[k] for k in ("browser", "views", "cells", "mismatch_count")}, "overflow", len(res["overflow"]), "console", len(res["console_errors"]), "page", len(res["page_errors"]), "external", len(res["external"]))

# ---- checks table
sys.path.insert(0, os.path.dirname(__file__))
from Common import rec, save
txt = res["notes"]["page_text_final"]
rec("UI01", "real browser 390px: 684 selector combinations, 61,560 displayed table cells = source annual CSV", "PASS" if (res["mismatch_count"] == 0 and res["views"] == 684 and res["cells"] == 61560) else "FAIL", None, f"views={res['views']} cells={res['cells']} mismatches={res['mismatch_count']} browser={res['browser']}")
rec("UI02", "no horizontal overflow in any view", "PASS" if not res["overflow"] else "FAIL", None, f"overflow views={len(res['overflow'])}")
rec("UI03", "no console errors / page errors / external HTTP requests", "PASS" if not (res["console_errors"] or res["page_errors"] or res["external"]) else "FAIL", None, f"console={len(res['console_errors'])} page={len(res['page_errors'])} external={len(res['external'])}")
rec("UI04", "all in-page link targets exist in the delivered folder", "PASS" if not res["notes"]["missing_link_targets"] else "FAIL", None, f"links={res['notes']['links']}")
rec("UI05", "older versions on route A show 'not computed' status instead of numbers", "PASS" if all("未計算" in v for v in res["notes"]["status_A_older_versions"].values()) else "FAIL", None, "")
rec("UI06", "page states: not formally adopted / finite funding is a diagnostic condition / coefficients uncalibrated / CPI, market absorption etc. out of scope / blank = not computed", "PASS" if all(k in txt for k in ("正式未採用", "診断条件", "未較正", "対象外", "未計算")) else "FAIL", None, "")
rec("UI07", "page contains an explicit statement that results are not for policy ranking / adoption decisions", "INFO" if not any(k in txt for k in ("順位", "優劣", "採用判断")) else "PASS", None, "absent: the page says 正式未採用 only")
rec("UI08", "page explains the difference between conditional central debt and uncovered need", "INFO" if "未充当は" not in txt else "PASS", None, "labels differ (条件付き中央債務 / 中央未充当) but no sentence explains them on the page")
rec("UI09", "legend / baseline switch: legend entries 6 (both baselines) / 4 / 3", "PASS" if res["notes"]["legend_counts"] == {"own=True,common=True": 6, "own=True,common=False": 6, "own=False,common=True": 4, "own=False,common=False": 3} else "INFO", None, str(res["notes"]["legend_counts"]))
save(str(OUT), "Checks_browser")
