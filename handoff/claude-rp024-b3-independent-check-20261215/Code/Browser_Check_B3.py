"""Real-browser (Chrome via Playwright) check of the fixed B3 static UI. Usage: python3 -I Browser_Check_B3.py B3_DIR OUT_DIR
Checks: JS data == fixed CSV (all rows), all model/route/risk/metric switches render table values equal to CSV (ja-JP 2-decimal format),
notes/warnings, 320px/1280px layout, console errors, external requests. No publication, no in-browser recalculation."""
import sys, json, csv, re
from pathlib import Path
from playwright.sync_api import sync_playwright
B3 = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
html = (B3 / "public/index.html").read_text(encoding="utf-8")
metrics = list(json.loads(re.search(r"const data=(\{.*?\});\n", html, re.S).group(1))["metrics"].keys())
CSV = {m: list(csv.DictReader(open(B3 / f"Annual_{m}.csv", encoding="utf-8"))) for m in ("BASE", "FACILITY", "FEEDBACK")}
def f(x):
    try: return float(x)
    except Exception: return None
log = {"checks": [], "console": {}, "external": {}}
def rec(i, d, ok, det=""):
    log["checks"].append(dict(id=i, desc=d, result="PASS" if ok else "FAIL", detail=str(det)[:500])); print(i, "PASS" if ok else "FAIL", d, "|", str(det)[:200])
JS_ALL = """() => { const out = []; const set=(id,v)=>{const e=document.getElementById(id); e.value=v; e.dispatchEvent(new Event('change',{bubbles:true}));};
 const models=['BASE','FACILITY','FEEDBACK'], routes=['C|NEGATIVE_M05','C|BASE_1PCT','A|NEGATIVE_M05'], risks=['BACKGROUND','TAIWAN','NANKAI','COMPOUND'];
 const metricsList=[...document.getElementById('metric').options].map(o=>o.value);
 for (const m of models) for (const r of routes) for (const k of risks) { set('version-select',m); set('route',r); set('risk',k);
  for (const mt of metricsList) { set('metric',mt);
   const rows=[...document.querySelectorAll('#annual tbody tr')].map(tr=>[...tr.children].map(c=>c.textContent));
   const head=[...document.querySelectorAll('#annual thead th')].map(c=>c.textContent);
   out.push([m,r,k,mt,head,rows,document.getElementById('status').hidden?'':document.getElementById('status').textContent,document.getElementById('model-note').textContent,document.getElementById('chart-title').textContent]); } }
 return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for name, w, h in (("desktop1280", 1280, 900), ("mobile320", 320, 640)):
        pg = b.new_page(viewport={"width": w, "height": h}); errs = []; reqs = []
        pg.on("console", lambda m, errs=errs: errs.append((m.type, m.text)) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e, errs=errs: errs.append(("pageerror", str(e))))
        pg.on("request", lambda r, reqs=reqs: reqs.append(r.url))
        pg.goto((B3 / "public/index.html").as_uri()); pg.wait_for_timeout(800)
        log["console"][name] = errs; log["external"][name] = [u for u in reqs if not u.startswith("file:")]
        rec(f"U01-{name}", f"{name}: 初期表示がBASE既定、コンソールエラー/警告0、外部リクエスト0", pg.input_value("#version-select") == "BASE" and not errs and not log["external"][name], dict(errs=errs, ext=log["external"][name]))
        sw = (pg.evaluate("document.documentElement.scrollWidth"), pg.evaluate("document.documentElement.clientWidth"))
        rec(f"U02-{name}", f"{name}: ページ全体の横オーバーフローなし（表は内部スクロール）", sw[0] <= sw[1], sw)
        pg.screenshot(path=str(OUT / f"{name}_BASE_default.png"), full_page=True)
        if name == "desktop1280":
            rows = pg.evaluate("() => ({BASE: SPE_ROWS.BASE, FACILITY: SPE_ROWS.FACILITY, FEEDBACK: SPE_ROWS.FEEDBACK})")
            tot = bad = 0
            for m, R in rows.items():
                C = {(r["condition"], r["path"], r["risk_case"], r["policy"], r["year"]): r for r in CSV[m]}
                assert len(R) == len(CSV[m]), (m, len(R))
                for r in R:
                    c = C[(r[0], r[1], r[2], r[3], str(r[4]))]
                    if (c["converged"] == "True") != r[5]: bad += 1
                    for i, key in enumerate(metrics):
                        v = r[6 + i]; x = f(c.get(key, ""))
                        tot += 1
                        if x is None: bad += v is not None
                        else: bad += not (v is not None and abs(v - x) <= 1e-6 + 1e-9 * abs(x))
            rec("D01", "ブラウザ内のJSデータ（BASE/FACILITY/FEEDBACK 2,520行×49指標＋収束フラグ）が固定年次CSVと一致", bad == 0 and tot == 2520 * 49, f"cells={tot} mismatch={bad}")
            allr = pg.evaluate(JS_ALL)
            n = bad = unconv = nrows = 0; samples = []; notes = {}; statuses = set(); cmp_na = 0
            idxcsv = {m: {(r["condition"], r["path"], r["risk_case"], r["policy"], r["year"]): r for r in CSV[m]} for m in CSV}
            fmt = lambda v: re.sub(r"[,\s]", "", v)
            for m, rt, rk, mt, head, trs, st, note, title in allr:
                c, pth = rt.split("|"); n += 1; notes[m] = note
                if len(trs) != 30: bad += 1; continue
                pols = [re.match(r"^(現状維持 SQ|F|N3)", h).group(1).replace("現状維持 SQ", "SQ") for h in head[1:]]
                for tr in trs:
                    year = tr[0]
                    for pol, cell in zip(pols, tr[1:]):
                        src = "BASE" if (m == "FACILITY" and pol != "F") else m
                        x = f(idxcsv[src][(c, pth, rk, pol, year)].get(mt, ""))
                        nrows += 1
                        if x is None:
                            cmp_na += 1; bad += cell != "N/A"
                        else:
                            shown = float(fmt(cell).replace("−", "-")) if cell != "N/A" else None
                            okc = shown is not None and abs(shown - x) <= 0.005 + 1e-7 + 1e-12 * abs(x)
                            bad += not okc
                            if not okc and len(samples) < 8: samples.append((m, rt, rk, mt, pol, year, cell, x))
                if st: statuses.add((m, rt, rk, st))
            rec("D02", "3モデル×3経路×4危機×49指標=1,764条件で表が30年分、表示値が固定CSV（FACILITYのSQ/N3はBASE参照）の2桁丸めと一致、空値はN/A", bad == 0, f"combos={n} cells={nrows} N/A cells={cmp_na} mismatch={bad} samples={samples}")
            unconv = sorted({(m, rt, rk) for m, rt, rk, st in statuses})
            ok_unc = {(m, "A|NEGATIVE_M05", rk) for m in ("BASE", "FACILITY", "FEEDBACK") for rk in ("NANKAI", "COMPOUND")}
            rec("D03", "未収束の警告表示が3モデルのA/−0.5%経路の南海・複合のみで出る（他条件では出ない）", set(unconv) == ok_unc, unconv)
            rec("D04", "モデル別注記：BASEはB1固定基準、FACILITYはSQ/N3をBASE参照、FEEDBACKは係数未較正・正式採用前を表示",
                "B1固定基準" in notes["BASE"] and "BASEを参照" in notes["FACILITY"] and "未較正" in notes["FEEDBACK"] and "正式採用前" in notes["FEEDBACK"], notes)
            body = pg.inner_text("body")
            need = ["事前計算", "再計算機能はありません", "N/A", "条件付き", "未収束", "参考値", "代理値", "R4は実装保留", "N・C3はN/A", "30%は税収規模の再検討基準", "社会保険料を別掲", "順位付けに使いません"]
            miss = [x for x in need if x not in body]
            rec("D05", "留保文言（事前計算のみ・N/A・条件付き債務・未収束参考値・代理値・R4保留・順位付け不使用）が画面に存在", not miss, miss)
            # UI wording gaps (observations, not failures)
            log["observations"] = dict(
                facility_note_mentions_uncalibrated="未較正" in notes["FACILITY"], base_note_mentions_uncalibrated="未較正" in notes["BASE"],
                page_mentions_uncalibrated_anywhere="未較正" in body, page_mentions_facility_A_deflator="実質化" in body)
            for mdl, route, risk, tag in (("FACILITY", "C|NEGATIVE_M05", "COMPOUND", "FACILITY_C_compound"), ("FEEDBACK", "A|NEGATIVE_M05", "COMPOUND", "FEEDBACK_A_unconverged")):
                pg.select_option("#version-select", mdl); pg.select_option("#route", route); pg.select_option("#risk", risk); pg.select_option("#metric", "risk_signed_cumulative"); pg.wait_for_timeout(300)
                pg.screenshot(path=str(OUT / f"{name}_{tag}.png"), full_page=True)
        else:
            for mdl, route, risk, tag in (("FACILITY", "A|NEGATIVE_M05", "COMPOUND", "FACILITY_A_unconverged"), ("FEEDBACK", "C|NEGATIVE_M05", "COMPOUND", "FEEDBACK_C_compound")):
                pg.select_option("#version-select", mdl); pg.select_option("#route", route); pg.select_option("#risk", risk); pg.select_option("#metric", "risk_signed_cumulative"); pg.wait_for_timeout(300)
                sw2 = (pg.evaluate("document.documentElement.scrollWidth"), pg.evaluate("document.documentElement.clientWidth"))
                rec(f"U03-{tag}", f"{name}: {tag} 切替後も横オーバーフローなし・エラーなし", sw2[0] <= sw2[1] and not errs, sw2)
                pg.screenshot(path=str(OUT / f"{name}_{tag}.png"), full_page=True)
            # canvas drawn (non-blank)
            nonblank = pg.evaluate("() => { const c=document.getElementById('chart'); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]) n++; return n; }")
            rec("U04-mobile320", "320px幅でグラフcanvasが描画されている（非空画素>0）", nonblank > 0, nonblank)
        pg.close()
    b.close()
(OUT / "Browser_Check_B3.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
print(len(log["checks"]), sum(c["result"] == "PASS" for c in log["checks"]), log.get("observations"))
