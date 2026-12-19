"""B12-12 比較UI(Comparison_Standalone.html)の独立検証（自作。納品Check_UI.py/Build_UI.pyは使わない）。UIは一切変更しない。
使い方: python3 -I Check_UI12.py <入力ルート> <出力ディレクトリ> <chromiumヘッドレス実行ファイル>
入力ルート: T(B12-12納品原本) B115(B11-5補正統合) 。ブラウザ: Chromium headless shell、390 CSS px、オフライン。
事前宣言: 画面の数値(data-value)とCSV再計算は相対・絶対1e-9。Android実機・他ブラウザは未検証。"""
import sys, os, re, io, csv, gzip, json, math, time
from base64 import b64decode
from urllib.parse import unquote
import numpy as np, pandas as pd
from playwright.sync_api import sync_playwright

ROOT, OUTD, CHROME = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUTD, exist_ok=True)
HTML = P("T", "Comparison_Standalone.html"); TOL = 1e-9
ROUTES = ("A_NEGATIVE_M05", "C_NEGATIVE_M05", "C_BASE_1PCT"); RISKS = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"); POLS = ("SQ", "F", "N3")
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def close(a, b): return (a is None and (b is None or (isinstance(b, float) and math.isnan(b)))) or (a is not None and b is not None and not (isinstance(b, float) and math.isnan(b)) and math.isclose(float(a), float(b), rel_tol=TOL, abs_tol=TOL))

html = open(HTML, encoding="utf-8").read()
FIELDS = list(json.loads(re.search(r'const fields=(\{[^\n]+\});', html)[1]).keys())
payload = json.loads(gzip.decompress(b64decode(re.search(r'<script id="offline-data" type="application/octet-stream">([^<]+)</script>', html)[1])))
SER = payload["series"]
AN = pd.read_csv(P("T", "Annual.csv")); AN["route"] = AN.condition + "_" + AN.path
B5F = {}
for f in sorted(os.listdir(P("B115", "Annual"))):
    m = re.match(r"(.+_(?:M05|1PCT))__(.+)__(BACKGROUND|TAIWAN|NANKAI|COMPOUND)\.csv$", f)
    if m: B5F[(m[1], m[2], m[3])] = pd.read_csv(P("B115", "Annual", f))
for _k, _d in B5F.items():
    for _f in FIELDS:
        if _f not in _d.columns: _d[_f] = np.nan
# ---- A: 内部データ ⇔ CSV の独立照合 ----
def cmp_rows(data, df, label):
    """data: UIの行リスト、df: CSV。キー(危機,政策,年)で28指標を照合。返値=(セル数, 不一致数)"""
    n = bad = 0; idx = {(r.risk_case, r.policy, int(r.year)): r for r in df.itertuples()}
    for row in data:
        k = (row[2], row[3], int(row[4])); r = idx.get(k)
        if r is None: bad += 1; continue
        for j, f in enumerate(FIELDS):
            n += 1; v = row[6 + j]; b = getattr(r, f, np.nan)
            if not close(v, float(b) if b is not None else None): bad += 1
        n += 1; bad += int(bool(row[5]) != (str(getattr(r, "converged", "True")) == "True"))
    return n, bad
tot = {}
for r in ROUTES:
    d = AN[AN.route == r]; n, bad = cmp_rows(SER[r]["B1212"], d, "B1212"); tot["B1212"] = (tot.get("B1212", (0, 0))[0] + n, tot.get("B1212", (0, 0))[1] + bad)
    assert len(SER[r]["B1212"]) == 360
    for ver in ("B113_reallocation", "B113_uniform", "B10", "B10ON", "B9"):
        frames = [B5F[(r, ver, k)] for k in RISKS if (r, ver, k) in B5F]
        if not frames: continue
        df = pd.concat(frames); n, bad = cmp_rows(SER[r][ver], df, ver); tot[ver] = (tot.get(ver, (0, 0))[0] + n, tot.get(ver, (0, 0))[1] + bad)
chk("U-DATA", "UI(データ)", "PASS" if all(b == 0 for _, b in tot.values()) else "FAIL", "HTML内蔵データ(gzip復号)を自前で展開し、B12-12・B11-5更新優先/一律・B10・B10ON・B9の各版を元CSV(台帳・B11-5補正統合)と28指標＋収束旗で全セル照合", json.dumps({k: {"cells": v[0], "mismatch": v[1]} for k, v in tot.items()}))
lim = {v: sum(len(SER[r].get(v, [])) for r in ROUTES) for v in ("B112", "B113", "B1212_FINITE")}
chk("U-DATA-LIMITED", "INFO", "INFO", "B11-2/B11-3(限定範囲)の内蔵行数と、B12-12有限追加発行(未計算)の内蔵行数。限定範囲・未計算は元CSV照合の対象外（固定参考）", json.dumps(lim))
S = pd.read_csv(P("T", "Series_Summary.csv")); S["route"] = S.condition + "_" + S.path
chk("U-SUM", "UI(データ)", "PASS" if sum(1 for x in payload["summaries"] if x.get("mode") == "B1212") == 36 else "FAIL", "内蔵の回復・累積差集計にB12-12の36系列が追加されている", f"summaries={len(payload['summaries'])}")
# ---- 参考リンク ----
links = re.findall(r'<a href="(data:[^"]+)" download="([^"]+)"', html); lk = {}
for url, name in links:
    head, b64 = url.split(",", 1); lk[name] = b64decode(b64)
same_links = {n: (lk.get(n) == open(P("T", n), "rb").read()) for n in ("Series_Summary.csv", "Provenance.csv", "Report.md")}
chk("U-LINKS", "UI(参照)", "PASS" if all(same_links.values()) and len(links) == 3 else "FAIL", "画面の参考リンク3件(データURL)の内容が納品のSeries_Summary.csv・Provenance.csv・Report.mdと実バイト一致", json.dumps(same_links))
# ---- B: ブラウザ操作 ----
ops = {"select": 0, "views_checked": 0, "cells": 0, "exports": 0, "export_cells": 0, "chart": 0, "recovery_lines": 0}
failures = []; requests = []; mism = []
def ref_series(route, risk, pol, ver="B1212"):
    if ver == "B1212": d = AN[(AN.route == route) & (AN.risk_case == risk) & (AN.policy == pol)]
    else: d = B5F[(route, ver, risk)]; d = d[d.policy == pol]
    return d.sort_values("year").set_index("year")
cache = {}
def ref(route, risk, pol, ver="B1212"):
    k = (route, risk, pol, ver)
    if k not in cache: cache[k] = ref_series(route, risk, pol, ver)
    return cache[k]
def expected(route, risk, pol, metric, basis, cumulative):
    v = ref(route, risk, pol)[metric]
    if basis == "level": return [None if pd.isna(x) else float(x) for x in v.values]
    if basis == "own": b = ref(route, "BACKGROUND", pol)[metric]
    elif basis == "sq": b = ref(route, "BACKGROUND", "SQ")[metric]
    else: b = ref(route, risk, pol, "B113_reallocation")[metric]
    out = []; total = 0.; complete = True
    for x, y in zip(v.values, b.values):
        if pd.isna(x) or pd.isna(y): complete = False; out.append(None); continue
        total += float(x) - float(y); out.append(total if (cumulative and complete) else (None if cumulative else float(x) - float(y)))
    return out
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    pg = br.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True); pg.context.set_offline(True)
    pg.on("request", lambda r: requests.append(r.url)); pg.on("pageerror", lambda e: failures.append(str(e)))
    pg.on("console", lambda m: failures.append(m.text) if m.type == "error" else None)
    pg.goto("file://" + os.path.realpath(HTML)); pg.locator("#annual tbody tr").first.wait_for()
    ops["initial_title"] = pg.title(); ops["initial_version"] = pg.input_value("#version")
    pg.uncheck("#own"); pg.uncheck("#common")
    routes = pg.eval_on_selector_all("#route option", "e=>e.map(x=>x.value)"); risks = pg.eval_on_selector_all("#risk option", "e=>e.map(x=>x.value)"); metrics = pg.eval_on_selector_all("#metric option", "e=>e.map(x=>x.value)")
    bases = pg.eval_on_selector_all("#basis option", "e=>e.map(x=>x.value)")
    assert sorted(routes) == sorted(ROUTES) and sorted(risks) == sorted(RISKS) and metrics == FIELDS and len(metrics) == 28
    grab = "els=>els.map(r=>[...r.querySelectorAll('td')].slice(0,3).map(c=>c.dataset.value??null))"
    over = lambda: pg.evaluate("innerWidth===390 && document.documentElement.scrollWidth===390")
    overflow_bad = 0; t0 = time.time()
    for basis in ("level", "own", "sq", "b115"):
        pg.select_option("#basis", basis); ops["select"] += 1
        for cum in ((False,) if basis == "level" else (False, True)):
            if basis != "level":
                (pg.check if cum else pg.uncheck)("#cumulative"); ops["select"] += 1
            for route in routes:
                pg.select_option("#route", route); ops["select"] += 1
                for risk in risks:
                    pg.select_option("#risk", risk); ops["select"] += 1
                    if basis in ("own",) and risk == "BACKGROUND": pass
                    for metric in metrics:
                        pg.select_option("#metric", metric); ops["select"] += 1
                        got = pg.eval_on_selector_all("#annual tbody tr", grab); assert len(got) == 30
                        for pi, pol in enumerate(POLS):
                            exp = expected(route, risk, pol, metric, basis, cum)
                            for yi in range(30):
                                g = got[yi][pi]; g = None if g is None else float(g); ops["cells"] += 1
                                if not close(g, exp[yi]): mism.append((basis, cum, route, risk, metric, pol, 2026 + yi, g, exp[yi]))
                        ops["views_checked"] += 1
                        if not over(): overflow_bad += 1
    ops["table_seconds"] = round(time.time() - t0, 1)
    chk("U-TABLE", "UI(実機相当)", "PASS" if not mism else "FAIL", "390 CSS px・オフラインChromiumで、版=B12-12の年次表(施策3列×30年)を 絶対水準／自系列平時差／共通SQ平時差／B11-5更新優先差（各差は年次・累積）× 3経路×4危機×28指標 のすべての表示で読取り、CSVからの独立再計算(1e-9)と全セル照合", f"表示{ops['views_checked']}件・セル{ops['cells']}件・不一致{len(mism)} " + (str(mism[:3]) if mism else ""))
    chk("U-OVERFLOW", "UI(実機相当)", "PASS" if overflow_bad == 0 else "FAIL", "上記全表示で横スクロール（ページ幅の溢れ）なし（innerWidth=scrollWidth=390）", f"違反={overflow_bad}/{ops['views_checked']}")
    # 回復・累積差の要約表示（recovery-summary）
    pg.select_option("#basis", "own"); pg.uncheck("#cumulative"); pg.select_option("#basis", "level"); pg.check("#own"); pg.check("#common")
    rec_bad = []; S2 = S.set_index(["route", "risk_case", "policy"])
    for route in routes:
        pg.select_option("#route", route)
        for risk in risks:
            pg.select_option("#risk", risk); txt = pg.inner_text("#recovery-summary")
            if risk == "BACKGROUND": continue
            for pol in POLS:
                m = re.search(pol + r"　累積GDP（兆円） 自系列平時差 (-?[\d,.]+) ／ 損失のみ ([\d,.]+) ／ SQ平時差 (-?[\d,.]+)（平時水準差 (-?[\d,.]+)）(.*?)回復年 物理 (\S+) ／ GDP (\S+) ／ 家計 (\S+) ／ 財政 (\S+)", txt, re.S)
                ops["recovery_lines"] += 1
                if not m: rec_bad.append((route, risk, pol, "解析不能")); continue
                s = S2.loc[(route, risk, pol)]; yy = lambda x: np.nan if x == "—" else float(x)
                num = lambda x: float(x.replace(",", ""))
                pairs = [(num(m[1]), s.signed_own_bg), (num(m[2]), s.loss_only), (num(m[3]), s.signed_sq_bg), (yy(m[6]), s.physical_clear_year), (yy(m[7]), s.gdp_recovery_year), (yy(m[8]), s.household_recovery_year), (yy(m[9]), s.fiscal_recovery_year)]
                for k, (a, b) in enumerate(pairs):
                    if not ((np.isnan(a) and np.isnan(b)) or (not np.isnan(a) and not np.isnan(b) and abs(a - b) <= ((0.0051 if abs(b) < 1000 else 0.51) if k < 3 else 0))): rec_bad.append((route, risk, pol, k, a, b))
    chk("U-RECOVERY", "UI(実機相当)", "PASS" if not rec_bad else "FAIL", "危機9系列×3経路の要約表示（自系列平時差・損失のみ・SQ平時差・回復年4種）を画面から読取り、納品Series_Summary.csv（再集計T1/T3で台帳と一致済）と照合（金額は表示の2桁±0.0051（千以上は表示が整数丸めのため±0.51）、年は完全一致）", f"{ops['recovery_lines']}行・不一致{len(rec_bad)} {rec_bad[:3]}")
    # CSVエクスポート（絶対値、12条件×28指標×3施策×30年）
    exp_bad = 0
    pg.select_option("#basis", "level")
    for route in routes:
        pg.select_option("#route", route)
        for risk in risks:
            pg.select_option("#risk", risk); href = pg.get_attribute("#csv", "href"); ops["exports"] += 1
            rd = list(csv.DictReader(io.StringIO(unquote(href.split(",", 1)[1])))); assert len(rd) == 90
            for r_ in rd:
                d = ref(route, risk, r_["policy"]).loc[int(r_["year"])]
                for f in FIELDS:
                    ops["export_cells"] += 1; a = r_.get(f, ""); a = None if a in ("", "N/A", "nan") else float(a)
                    if not close(a, float(d[f]) if not pd.isna(d[f]) else None): exp_bad += 1
    chk("U-EXPORT", "UI(実機相当)", "PASS" if exp_bad == 0 else "FAIL", "『表示用指標の年次CSV』のエクスポート(12条件×90行)を画面から取得し、28指標×全行をCSVと全セル照合", f"出力{ops['exports']}件・セル{ops['export_cells']}・不一致{exp_bad}")
    # グラフ
    pg.select_option("#route", "C_NEGATIVE_M05"); pg.select_option("#risk", "COMPOUND"); pg.select_option("#metric", "real_gdp_trn")
    shot = lambda: pg.eval_on_selector("#chart", "c=>c.toDataURL()")
    nonblank = lambda: pg.evaluate("()=>{const c=document.getElementById('chart');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4){if(d[i+3]>0&&(d[i]<250||d[i+1]<250||d[i+2]<250))n++}return n}")
    imgs = []; nb = []
    for basis, cum in (("level", False), ("own", False), ("own", True), ("sq", False), ("b115", False)):
        pg.select_option("#basis", basis)
        if basis != "level": (pg.check if cum else pg.uncheck)("#cumulative")
        imgs.append(shot()); nb.append(nonblank()); ops["chart"] += 1
    pg.select_option("#metric", "central_debt"); imgs.append(shot()); nb.append(nonblank()); ops["chart"] += 1
    pg.select_option("#basis", "level"); leg_all = pg.eval_on_selector_all("#legend > *", "e=>e.length")
    pg.uncheck("#policies input[value=F]"); pg.uncheck("#policies input[value=N3]"); leg_sq = pg.eval_on_selector_all("#legend > *", "e=>e.length"); rows_sq = pg.eval_on_selector_all("#annual thead th", "e=>e.length")
    chk("U-CHART", "UI(実機相当)", "PASS" if len(set(imgs)) == len(imgs) and all(n > 500 for n in nb) and leg_sq < leg_all and rows_sq < 7 else "FAIL", "グラフ(canvas): 表示値・累積・指標を切り替えるたびに描画が変わり（全6画像が相異）、各画像が空白でなく、施策を絞ると凡例・列が減る", f"画像6件 非空白画素={nb} 凡例 全施策{leg_all}→SQのみ{leg_sq}")
    pg.check("#policies input[value=F]"); pg.check("#policies input[value=N3]")
    # 未計算・適用外
    pg.select_option("#route", "C_NEGATIVE_M05"); pg.select_option("#risk", "COMPOUND"); pg.select_option("#version", "B1212_FINITE")
    unc = ("未計算" in pg.inner_text("#status")) and pg.locator("#annual tbody tr").count() == 0
    pg.select_option("#version", "B113"); lim_rows = pg.locator("#annual tbody tr").count(); pg.select_option("#metric", "inflation_pct"); lim_txt = pg.eval_on_selector_all("#annual tbody td", "e=>e.map(x=>x.textContent)")
    chk("U-UNCALC", "UI(実機相当)", "PASS" if unc else "FAIL", "『B12-12 有限追加発行（未計算）』を選ぶと『未計算です』と表示され、数値表は出さない（数値の捏造なし）", f"status表示={unc}")
    chk("U-LIMITED", "INFO", "INFO", "限定範囲の固定参考版(B11-3)の表示行と未計算セル表記", f"行={lim_rows} 'N/A'表記セル数={sum(1 for t in lim_txt if t.strip() in ('N/A','—','-'))}")
    # 版の全切替で溢れなし
    vers = pg.eval_on_selector_all("#version option", "e=>e.map(x=>x.value)"); vo = 0
    for v in vers:
        pg.select_option("#version", v)
        for basis in bases:
            pg.select_option("#basis", basis); ops["select"] += 1; vo += int(not over())
    chk("U-OVERFLOW2", "UI(実機相当)", "PASS" if vo == 0 else "FAIL", "全9版×全7表示値(絶対水準＋6種の差)の組合せで横スクロールなし", f"違反={vo}/{len(vers) * len(bases)}")
    chk("U-ERRORS", "UI(実機相当)", "PASS" if not failures else "FAIL", "ページエラー・コンソールエラーなし", f"{failures[:3]}")
    chk("U-OFFLINE", "UI(実機相当)", "PASS" if requests == ["file://" + os.path.realpath(HTML)] else "FAIL", "オフライン実行で外部通信なし（要求は読み込んだHTML自身のみ）", f"{requests[:3]}")
    ver_str = br.version; br.close()
chk("U-OPS", "INFO", "INFO", "実操作数と機械照合セル数の区別", f"UI操作(選択・切替)={ops['select']}回、表示検査{ops['views_checked']}画面、機械照合セル{ops['cells']}（表）＋{ops['export_cells']}（CSV出力）＋内蔵データ{sum(v[0] for v in tot.values())}（元CSV）、グラフ画像{ops['chart']}、要約表示{ops['recovery_lines']}行")
chk("U-UNVER", "未検証", "未検証", "Android実機・iOS・Chrome以外のブラウザ・画面の見た目の美観/可読性の主観評価・長時間操作の安定性は未検証（Chromium headless shell 390 CSS pxのエミュレーションのみ）", "")
pd.DataFrame(rows).to_csv(os.path.join(OUTD, "UI_Checks.csv"), index=False)
open(os.path.join(OUTD, "UI_Run.json"), "w").write(json.dumps(dict(browser=ver_str, viewport_css_px=390, offline=True, html_bytes=os.path.getsize(HTML), **{k: v for k, v in ops.items()}), ensure_ascii=False, indent=2) + "\n")
print(pd.DataFrame(rows).groupby("status").size()); print([r["id"] for r in rows if r["status"] == "FAIL"])
