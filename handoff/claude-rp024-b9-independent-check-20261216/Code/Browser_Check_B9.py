"""Real-browser (Chrome via Playwright, 390px) check of the fixed B9 Comparison.html. Independent of B9 Check_UI.py/Build.py.
Usage: python3 -I Browser_Check_B9.py B9_DIR OUT_DIR
Checks all route x risk x version x metric displays against the CSV originals (rounding: |shown-raw| <= 0.005 + 1e-7 relative 1e-12),
N/A handling for uncomputed versions/years, recovery summary vs Series_Summary, notes/limits text, layout overflow, console, external requests."""
import csv, json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
B9 = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
def rd(p): return list(csv.DictReader(open(p, encoding="utf-8")))
CMP = {}
for f in B9.glob("B3_B9_Comparison_*.csv"):
    for r in rd(f): CMP[(r["condition"], r["path"], r["risk_case"], r["policy"], r["year"])] = r
REP = {(r["condition"], r["path"], r["risk_case"], r["policy"], r["year"]): r for r in rd(B9 / "Representative_Comparison.csv")}
SS = rd(B9 / "Series_Summary.csv")
def num(x):
    try: return float(x)
    except Exception: return None
log = {"checks": [], "console": [], "external": []}
def rec(i, d, ok, det=""):
    log["checks"].append(dict(id=i, desc=d, result=(ok if isinstance(ok, str) else ("PASS" if ok else "FAIL")), detail=str(det)[:600])); print(i, (ok if isinstance(ok, str) else ("PASS" if ok else "FAIL")), d, "|", str(det)[:240])
JS = """() => { const out=[]; const set=(id,v)=>{const e=document.getElementById(id); e.value=v; e.dispatchEvent(new Event('change',{bubbles:true}));};
 const routes=[...document.querySelectorAll('#route option')].map(o=>o.value), risks=[...document.querySelectorAll('#risk option')].map(o=>o.value),
  vers=[...document.querySelectorAll('#version-select option')].map(o=>o.value), mets=[...document.querySelectorAll('#metric option')].map(o=>o.value);
 for (const r of routes) for (const k of risks) for (const v of vers) { set('route',r); set('risk',k); set('version-select',v);
  for (const m of mets) { set('metric',m);
   out.push([r,k,v,m,[...document.querySelectorAll('#annual thead th')].map(c=>c.textContent),
     [...document.querySelectorAll('#annual tbody tr')].map(tr=>[...tr.cells].map(c=>c.textContent)),
     document.getElementById('coverage').textContent, document.getElementById('status').textContent, document.getElementById('model-note').textContent,
     document.getElementById('recovery-summary').textContent, document.documentElement.scrollWidth<=innerWidth]); } }
 return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 390, "height": 844}, locale="ja-JP")
    errs = []; reqs = []
    pg.on("console", lambda m: errs.append((m.type, m.text)) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
    pg.on("request", lambda r: reqs.append(r.url))
    pg.goto((B9 / "Comparison.html").as_uri()); pg.wait_for_timeout(800)
    ver = b.version
    rec("U01", "Chrome %s, 390px: 初期表示でコンソールエラー/警告0・外部リクエスト0" % ver, not errs and not [u for u in reqs if not u.startswith("file:")], f"errors={errs} external={[u for u in reqs if not u.startswith('file:')]}")
    rec("U02", "横方向のページ全体オーバーフローなし（初期）", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), pg.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
    pg.screenshot(path=str(OUT / "UI_390_initial.png"), full_page=True)
    opts = {i: pg.eval_on_selector_all(f"#{i} option", "o=>o.map(x=>x.value)") for i in ("route", "risk", "version-select", "metric")}
    rec("U03", "条件12（3経路×4危機）と指標14、モデル選択8（重ね表示+B3..B9）が揃う", len(opts["route"]) * len(opts["risk"]) == 12 and len(opts["metric"]) == 14 and len(opts["version-select"]) == 8, opts)
    allr = pg.evaluate(JS)
    n = bad = nr = nanbad = zero_rows = 0; samples = []; cnt_cells = 0; ov_bad = 0; keyset = set()
    cov = {}; stat = {}
    lab = {"B3": "b3", "B4": "b4", "B5": "b5", "B6": "b6", "B7": "b7", "B8": "b8", "B9": "b9"}
    for r, k, v, m, head, rows, coverage, status, note, rsum, noov in allr:
        c, path = r.split("|"); n += 1; ov_bad += (not noov)
        cov[(r, k, v)] = coverage; stat[(r, k, v)] = status
        cols = []
        for h in head[1:]:
            mo = re.match(r"^(現状維持 SQ|F|N3) (B\d)", h); pol = "SQ" if mo.group(1).startswith("現状") else mo.group(1); cols.append((pol, lab[mo.group(2)]))
        if not rows:
            zero_rows += 1; continue
        if len(rows) != 30: bad += 1; continue
        for tr in rows:
            y = tr[0]
            for (pol, mod), cell in zip(cols, tr[1:]):
                key = (c, path, k, pol, y)
                raw = (CMP[key] if mod in ("b3", "b9") else REP.get(key, {})).get(f"{mod}_{m}", "")
                x = num(raw); nr += 1
                if x is None:
                    nanbad += cell != "N/A"; bad += cell != "N/A"
                else:
                    try: shown = float(re.sub(r"[,\s]", "", cell).replace("−", "-"))
                    except Exception: shown = None
                    okc = shown is not None and abs(shown - x) <= 0.005 + 1e-7 + 1e-12 * abs(x)
                    bad += not okc
                    if not okc and len(samples) < 8: samples.append((r, k, v, m, pol, mod, y, cell, x))
    rec("D01", f"全 {n} 表示（3経路×4危機×8モデル選択×14指標）で表示値が固定CSVの2桁丸めと一致・空値はN/A（比較セル {nr:,}）", bad == 0 and n == 1344, f"displays={n}, cells={nr}, mismatches={bad}, empty-table displays={zero_rows}, samples={samples}")
    rec("D02", "全表示でページ横オーバーフローなし", ov_bad == 0, f"overflow displays={ov_bad}")
    # which (route,risk,version) produce empty tables, and coverage text
    empties = sorted({(r, k, v) for (r, k, v) in cov if all(True for _ in [0])})
    emp = [(r, k, v) for r, k, v, m, head, rows, coverage, status, note, rsum, noov in allr if not rows and m == "real_gdp_trn"]
    exp_emp = [(f"{c}|{p}", k, v) for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")) for k in ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND") for v in ("b4", "b5", "b6", "b7", "b8")
               if not any((c, p, k, "SQ", "2026") == kk[:5] for kk in REP)]
    rec("D03", "B4〜B8は代表9系列のみ表示。代表外の経路・危機では空表（未計算）として扱われ、B3/B9は全12条件で表示", sorted(emp) == sorted(exp_emp) and all((r, k, v) not in emp for r in opts["route"] for k in opts["risk"] for v in ("b3", "b9")), f"empty={len(emp)} expected={len(exp_emp)}")
    nc = sorted({(r, k, v, s[:80]) for (r, k, v), s in stat.items() if s})
    rec("D04", "状態表示（未計算／未収束等）の内容を記録", True, nc[:12])
    covs = sorted({v for v in cov.values() if v})[:6]
    rec("D05", "対象外・未計算の説明表示（coverage）", True, covs)
    # recovery summary vs Series_Summary
    ssi = {(r["condition"], r["path"], r["risk_case"], r["policy"], r["model"]): r for r in SS}
    badr = tot = 0; sampr = []
    seen = {}
    for r, k, v, m, head, rows, coverage, status, note, rsum, noov in allr:
        seen[(r, k, v)] = rsum
    f2 = lambda x: f"{float(x):.2f}" if x not in ("", None) else ""
    for (r, k, v), txt in seen.items():
        c, path = r.split("|")
        for line in txt.split("\n") if "\n" in txt else re.findall(r"B\d [A-Z0-9]+.*?(?=B\d [A-Z0-9]+|$)", txt):
            mo = re.match(r"\s*(B\d) (SQ|F|N3)\s+累積GDP差 (\S+)\s+損失のみ (\S+)\s+物理 (\S+)\s+GDP (\S+)\s+家計 (\S+)\s+財政 (\S+)", line.strip())
            if not mo: continue
            mod, pol = mo.group(1).lower(), mo.group(2); s = ssi.get((c, path, k, pol, mod))
            tot += 1
            if not s: badr += 1; continue
            exp = [f2(s["cumulative_signed_gdp_gap"]), f2(s["cumulative_gdp_losses_only"])] + [("—" if s[x] in ("", None) else str(int(float(s[x])))) for x in ("physical_clear_year", "gdp_recovery_year", "household_recovery_year", "fiscal_flow_recovery_year")]
            got = [mo.group(3), mo.group(4), mo.group(5), mo.group(6), mo.group(7), mo.group(8)]
            norm = lambda z: z.replace(",", "").replace("−", "-")
            ok_ = all(norm(a) == norm(b) or (num(norm(a)) is not None and num(norm(b)) is not None and abs(num(norm(a)) - num(norm(b))) <= 0.0051) for a, b in zip(got, exp))
            if not ok_:
                badr += 1
                if len(sampr) < 5: sampr.append((r, k, v, line.strip()[:120], exp))
    rec("D06", f"回復サマリー（累積GDP差・損失のみ・物理/GDP/家計/財政の回復年）が Series_Summary と一致（{tot} 行）", badr == 0 and tot > 0, f"mismatch={badr} samples={sampr}")
    # limits / notes text
    pg.select_option("#route", "C|NEGATIVE_M05"); pg.select_option("#version-select", "both")
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    lim = pg.locator("#limits").evaluate("e=>e.parentElement.innerText")
    pol = pg.locator("#policies").evaluate("e=>e.parentElement.innerText") if pg.locator("#policies").count() else ""
    full = pg.inner_text("body")
    for key, need in (("U04", ["未較正", "N/A"]), ):
        pass
    need = {"未較正/試験値": any(w in full for w in ("未較正", "試験")), "N/A項目（CPI・実債務・就業人数等）": all(w in full for w in ("CPI", "実債務", "就業人数", "N/A")), "未収束は参考値": "未収束" in full and "参考値" in full}
    rec("U04", "画面内の制約表示：未較正・試験値、N/A（CPI・実債務・就業人数等）、未収束は参考値", all(need.values()), need)
    listed = {w: (w in full) for w in ("家計流動性", "企業流動性", "建設部門の転用", "総資本", "就業時間", "金融政策")}
    rec("U06", "画面内に個別列挙されないN/A項目（Report/Validationには記載）：画面は「等」で包括", "INFO", listed)
    rec("U07", "画面内に『政策優劣・正式採用の判断に使用しない』旨の明示文言", "INFO" , {w: (w in full) for w in ("政策順位", "優劣", "正式採用", "採用判断", "判断に使用しない")})
    open(OUT / "UI_Page_Text_390.txt", "w", encoding="utf-8").write(full)
    pg.screenshot(path=str(OUT / "UI_390_both_C_NEG_full.png"), full_page=True)
    pg.select_option("#risk", "COMPOUND"); pg.select_option("#metric", "crisis_delta"); pg.select_option("#version-select", "b9")
    pg.screenshot(path=str(OUT / "UI_390_B9_compound_crisis_delta.png"), full_page=True)
    pg.select_option("#route", "A|NEGATIVE_M05"); pg.select_option("#version-select", "b3"); pg.select_option("#risk", "NANKAI"); pg.select_option("#metric", "real_gdp_trn")
    pg.screenshot(path=str(OUT / "UI_390_B3_A_Nankai.png"), full_page=True)
    log["a_nankai_b3_status"] = pg.locator("#status").inner_text(); log["a_nankai_b3_coverage"] = pg.locator("#coverage").inner_text()
    pg.select_option("#version-select", "b8"); log["a_b8_coverage"] = pg.locator("#coverage").inner_text()
    pg.screenshot(path=str(OUT / "UI_390_B8_A_uncomputed.png"), full_page=True)
    rec("U05", "最終コンソール/外部リクエスト/横オーバーフロー（操作後）", not errs and not [u for u in reqs if not u.startswith("file:")] and pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), f"errors={errs}; external={[u for u in reqs if not u.startswith('file:')]}")
    log["console"] = errs; log["external"] = [u for u in reqs if not u.startswith("file:")]
    b.close()
json.dump(dict(chromium=ver, viewport_px=390, displays=n, cells=nr, **log), open(OUT / "UI_Check_B9.json", "w"), ensure_ascii=False, indent=1)
print("UI done:", sum(c["result"] == "PASS" for c in log["checks"]), "PASS", sum(c["result"] == "FAIL" for c in log["checks"]), "FAIL")
