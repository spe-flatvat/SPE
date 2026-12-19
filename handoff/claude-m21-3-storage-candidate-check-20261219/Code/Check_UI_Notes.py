#!/usr/bin/env python3
"""§4: 比較HTML埋め込みデータ（代表F×C−0.5%×複合）と今回の実計算出力の照合、Interpretation_Notes.mdの引継ぎ項目確認。
usage: Check_UI_Notes.py <main-test> <native_root> <M21-2 Interpretation_Notes.md> <B12-16 Report.md> <out csv>"""
import sys, re, json, gzip, base64, csv, math
mt, nat, notes, b1216, out = sys.argv[1:6]
rows = []
def rec(i, item, ok, detail): rows.append(dict(id=i, item=item, result="PASS" if ok else "FAIL", detail=detail))
def rd(p): return list(csv.DictReader(open(p, newline="", encoding="utf-8")))
T = "B113_reallocation__C_NEGATIVE_M05"
for k, (d, label, mode) in enumerate((("b12-12-policy-compliant-off", "B1212", "OFF"), ("b12-14-crisis-financing-on", "B1214_ON", "ON")), 1):
    html = open(f"{mt}/engine/rp024/{d}/ui/Comparison_Standalone.html", encoding="utf-8").read()
    packed = re.search(r'id="offline-data" type="application/octet-stream">([^<]+)', html)[1]
    payload = json.loads(gzip.decompress(base64.b64decode(packed)))
    fields = list(json.loads(re.search(r"const fields=(\{[^\n]+\});", html)[1]))
    idx = {n: fields.index(n) + 6 for n in ("real_gdp_trn", "nominal_gdp_trn")}
    ann = {(r["policy"], int(r["year"])): r for r in rd(f"{nat}/{mode}/native/{T}/Annual_BASE.csv")}
    n = 0; bad = 0
    # 行の列位置: [condition, path, risk_case, policy, year]（Preflightと同じ先頭5要素キー）
    for route, ser in payload["series"].items():
        for row in ser[label]:
            cond, path, risk, pol, yr = row[:5]
            if cond + "_" + path == "C_NEGATIVE_M05" and risk == "COMPOUND":
                a = ann[(pol, int(yr))]; n += 1
                for c, i in idx.items():
                    if not math.isclose(float(a[c]), row[i], rel_tol=1e-12, abs_tol=1e-9): bad += 1
    rec(f"U{k}", f"{label}: 収納済みHTMLの埋め込み値（C−0.5%×複合、3政策×30年={n}行）が今回のネイティブ実計算（実質・名目GDP）と一致", n == 90 and bad == 0, f"{n}行、不一致{bad}セル（2指標）")
nt = open(notes, encoding="utf-8").read(); r16 = open(b1216, encoding="utf-8").read()
for i, (name, keys) in enumerate((("B12-16注記1（枠10.39%→6.57%、約25〜45兆円、未較正）", ["10.39%", "6.57%", "25〜45兆円", "未較正"]),
                                  ("B12-16注記2（2054〜55年のON−OFF差は枠切替の時期が支配的）", ["2054〜55年", "枠切替"]),
                                  ("B12-16注記3＋B12-15補足（F A南海 OFF 2051→ON未達）", ["F A南海", "2051", "未達", "施工停止"]),
                                  ("B12-16注記4（ONは年4兆円・累計40兆円の診断枠）", ["年4兆円", "累計40兆円", "市場調達能力"]),
                                  ("既存Finding非Close（C5・F3-1・C8・B12-12丸め差）", ["B12-5 C5", "B12-6 F3-1", "B12-9 C8", "B12-12報告丸め", "−592.105395", "非Close"]),
                                  ("留保・HOLD（B12-7、RP-023／M19–25、RP-024 PENDING、M20、N/C3、R4、資金源・市場吸収・償還、旧需要コア、F VAT補助）", ["B12-7", "RP-023", "RP-024 PENDING", "M20固定基準", "N/C3", "R4", "資金源は未閉鎖", "償還", "旧需要コア", "F VAT補助"])), 3):
    miss = [k for k in keys if k not in nt]
    rec(f"N{i-2}", f"Interpretation_Notes.mdに引継ぎ: {name}", not miss, "欠落: " + ",".join(miss) if miss else "全キー語あり")
rec("N7", "B12-16 Report.mdの注記原文にも同キー数値が存在（出典との整合）", all(x in r16 for x in ("10.39%", "6.57%", "40兆円")), "")
with open(out, "x", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "item", "result", "detail"], lineterminator="\n"); w.writeheader(); w.writerows(rows)
for r in rows: print(r["id"], r["result"], r["item"][:70], "|", r["detail"])
