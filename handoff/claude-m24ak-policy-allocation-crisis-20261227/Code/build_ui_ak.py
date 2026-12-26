#!/usr/bin/env python3
"""build_ui_ak.py DELIVERY_DIR M24AJ_UI_HTML -> DELIVERY_DIR/UI/Comparison_M24ak_Standalone.html (single file, no network).
Run with python3 -I -B.  M24AJ_UI_HTML is the fixed delivery 2aa1e965 .../UI/Comparison_M24aj_Standalone.html.  Its layout,
fixed tables and the 75% public-share sensitivity (not re-run) are reused; every other series comes from Data/ of this delivery."""
import json
import sys
from pathlib import Path

import pandas as pd

root, old_html = Path(sys.argv[1]), Path(sys.argv[2])
tpl = old_html.read_text(encoding="utf-8")
i = tpl.index("const D=") + len("const D=")
D, end = json.JSONDecoder().raw_decode(tpl[i:])
head, tail = tpl[:i], tpl[i + end:]
A = pd.read_csv(root / "Data/Annual_Comparison.csv")
AL = pd.read_csv(root / "Data/F_Allocation_Annual.csv")
TOT = pd.read_csv(root / "Data/F_Allocation_Totals.csv").fillna("")
YEARS, P = D["years"], ("SQ", "F", "N3")

NEW = [("f_pool", "F：広基化の増収（配分の原資・前年分）", "pool"),
       ("f_rebate_booked", "F：中間層還元の計上額", "rebate_booked"),
       ("f_rebate_paid", "F：中間層還元の現金支払", "rebate_cash_paid"),
       ("f_repaid", "F：追加の国債償還の実行額", "repayment_paid"),
       ("f_deferred", "F：停止で繰り延べた配分の残高", "deferred_balance")]
D["metrics"] += [dict(key=k, label=l, unit="兆円", kind="stock" if k == "f_deferred" else "flow", digits=2) for k, l, _ in NEW]
MULT = {"consumption_deflator": 100, "employed_persons": 1e-4}
keys = [m["key"] for m in D["metrics"] if not m["key"].startswith("f_")]


def clean(s, mult=1):
    return [None if pd.isna(v) else round(float(v) * mult, 6) for v in s]


def series(scenario, variant, policy):
    g = A[(A.scenario == scenario) & (A.variant == variant) & (A.policy == policy)].set_index("year").reindex(YEARS)
    if g.real_gdp.isna().any():
        raise ValueError(("missing run", scenario, variant, policy))
    out = {k: clean(g[k], MULT.get(k, 1)) for k in keys}
    h = AL[(AL.scenario == scenario) & (AL.variant == variant)].set_index("year")
    for k, _, c in NEW:
        out[k] = clean(h[c].reindex(YEARS)) if policy == "F" and len(h) else [None] * len(YEARS)
    return out


old_series = D["series"]
S = {}
LAB = {"NONE": "平時（イベントなし）", "BG": "背景ショック（災害・気候）", "TW": "台湾有事2027", "NK": "南海トラフ2031", "CP": "複合（台湾＋南海）"}
old_sc = {s["key"]: s for s in D["scenarios"]}
BASE_NOTE = {k: old_sc[k]["note"] for k in LAB if k != "NONE"}
BASE_NOTE["NONE"] = "リスクイベントなし。"
BAND = {k: old_sc[k]["bands"] for k in LAB}
CASHNOTE = "Fの増収配分は現金の範囲で接続（Fは手元現金がなく、実行額0。経済の数値はM24ajと同じ）。"
scen = []


def add(key, label, group, scenario, variant, note, policies, ref=None):
    for p in policies:
        S[f"{key}_{p}"] = series(scenario, variant, p)
    scen.append(dict(key=key, label=label, group=group, bands=BAND.get(scenario, []), note=note, ref=ref,
                     cases={p: f"{key}_{p}" for p in policies}))


for s in LAB:
    add(s, LAB[s], "peace" if s == "NONE" else "main", s, "M", BASE_NOTE[s] + " " + CASHNOTE, P)
for s in LAB:
    add("AC_" + s, LAB[s] + "：還元を政府の義務として計上", "var", s, "AC",
        "F。中間層還元を現金がなくても計上し、払えない分は家計の政府への請求権（未払）にする感度。償還は現金がある時だけ。", ("F",), s)
for s in ("TW", "NK", "CP"):
    add("ACS_" + s, LAB[s] + "：義務計上＋危機時は配分を停止", "var", s, "ACS",
        "F。未復旧の資本がある年は配分を停止して繰り延べ、再開後は1年に1年分ずつ追加で執行する感度。差は「義務計上」との比較。", ("F",), "AC_" + s)
for s in ("NK", "CP"):
    add("CS_" + s, LAB[s] + "：現金の範囲＋危機時は配分を停止", "var", s, "CS", "F。本線の規則に危機時の停止を加えた感度。", ("F",), s)
for s in ("TW", "NK", "CP"):
    add("FZ_" + s, LAB[s] + "：N3の消費税を復旧中は凍結", "var", s, "FZ",
        "N3のみ。未復旧の資本がある年は引上げを延期し、再開後は1年に1段まで。発動条件は正式本文で未定義のため感度。", ("N3",), s)
    add("FZE_" + s, LAB[s] + "：N3の消費税をイベント翌年だけ凍結", "var", s, "FZE",
        "N3のみ。イベントの翌年だけ延期する感度。発動条件は正式本文で未定義。", ("N3",), s)
add("PS031_CP", "複合：復旧の公費を31%", "var", "CP", "PS031",
    "阪神の当初5年の復旧活動の官民内訳に近い割合を置いた感度。定義がそろわないため較正値ではない。", P, "CP")
for p in P:
    k = f"PS_CP_{p}"
    S[k] = dict(old_series[k], **{n: [None] * len(YEARS) for n, _, _ in NEW})
scen.append(dict(old_sc["PS_CP"], group="var", ref="CP", label="複合：復旧の公費を75%（M24aj実走）", cases={p: f"PS_CP_{p}" for p in P}))
D["series"], D["scenarios"] = S, scen

effects = {k: v for k, v in D["effects"].items() if k in LAB}
D["effects"] = effects


def span(ys):
    ys = sorted(int(y) for y in ys)
    if not ys:
        return "なし"
    out = [[ys[0], ys[0]]]
    for y in ys[1:]:
        if y == out[-1][1] + 1:
            out[-1][1] = y
        else:
            out.append([y, y])
    return "、".join(str(u) if u == v else f"{u}–{v}" for u, v in out) + "年"


cons = {}
for sc in scen:
    labels = ["政府の未払がある年", "政府の未払 2055年（兆円）", "金融部門の現金の最小（兆円）", "金融部門の未払配当がある年", "未復旧の資本がある年"]
    values = {}
    for p, k in sc["cases"].items():
        x = pd.DataFrame(S[k], index=YEARS).astype(float)
        values[p] = [span(x.index[x.government_unpaid > 1e-6]), f"{x.government_unpaid.loc[2055]:,.1f}",
                     f"{x.fin_sector_cash.min() + 0.0:,.1f}".replace("-0.0", "0.0"), span(x.index[x.fin_dividend_unpaid > 1e-6]),
                     span(x.index[x.recovery_backlog_real > 1e-6])]
    cons[sc["key"]] = dict(labels=labels, values=values)
D["constraints"] = cons

RULE = {"M": "本線：現金の範囲", "AC": "感度：義務計上", "ACS": "感度：義務計上＋停止", "CS": "感度：現金の範囲＋停止"}
fa = []
for _, r in TOT.iterrows():
    fa.append([LAB[r.scenario] + "／" + RULE[r.variant], f"{r.pool:,.1f}", f"{r.planned_rebate:,.1f}", f"{r.rebate_booked:,.1f}",
               f"{r.rebate_cash_paid + r.rebate_old_arrears_paid:,.1f}", f"{r.rebate_claim_end:,.1f}", f"{r.repayment_paid:,.1f}",
               f"{r.deferred_balance_end:,.1f}", span(int(y) for y in str(r.suspended_years).split(";") if y)])
D["strict"] = fa

D["activation"].append(dict(label="F：広基化の増収の50:50配分（予定）", values=["なし", "2036年から（本線は現金がなく実行0）", "なし"]))
for row in D["notConnected"]:
    if row[0] == "F：危機時の50:50配分の一時停止":
        row[1] = "正式な発動基準は未定義。復旧中の停止を感度として実装（本線は未接続）"
    if row[0] == "F：増収の50:50配分と発動基準":
        row[:] = ["F：50:50配分の残る未定義点", "「中間層」は家計1部門のため識別不能。「追加国債」の完済条件は未定義（期間内は未完了扱い）"]
    if row[0] == "復旧費の公費・民間の割合":
        row[1] = "公的資料は定義がそろわず較正不能。50:50を未較正のまま維持（31%・75%は感度）"


def sub(text, a, b, count=1):
    if text.count(a) != count:
        raise ValueError(("template text not found", a, text.count(a)))
    return text.replace(a, b)


head = sub(head, "SPE M24aj 危機時の資金制約と復旧負担（診断）", "SPE M24ak F増収配分・危機時対応・復旧負担（診断）")
head = sub(head, "<h1>SPE M24aj 危機時の資金制約と復旧負担</h1>", "<h1>SPE M24ak F増収配分・危機時対応・復旧負担</h1>")
head = sub(head, "「M24aj」は今回の新候補（既定OFFの切替）、「M24ai構成」は前回の本線です。", "今回の追加はFの増収配分と危機時の感度です（既定OFF）。M24ai構成との比較はM24ajの画面を参照してください。")
head = sub(head, '<option value="4">背景ショックとの差</option>', '<option value="4">背景ショックとの差</option><option value="5">比較元との差（感度の寄与）</option>')
a = head.index("<div class=\"card\"><h2>ROW債購入の補完を入れない場合")
b = head.index("<div class=\"card\">", a + 10)
head = head[:a] + ('<div class="card"><h2>Fの増収配分（2036–55年の累計、兆円・名目）</h2>\n<div class="scroll"><table class="text" id="strict"></table></div>\n'
                   '<p class="small">原資は前年の広基化（医療・教育・住宅賃貸）の純増収のうち現金回収分。予定は償還と還元に50%ずつ。「未払残」は2055年末の家計の政府への請求権、「繰延残」は停止で先送りした配分で、どちらも消していません。本線で実行0なのは、Fの政府に手元現金がないためです。</p></div>\n\n') + head[b:]
head = sub(head, "計算期間2026–2055年。依頼固定コミット <code>21f652fd358725ab6f052de5fc7816a642b92eae</code>。",
           "計算期間2026–2055年。依頼固定コミット <code>5b276b45e045644b1f5500a092fea1f5fce136d3</code>。")
a = head.index("M24ai構成の実走は固定納品")
b = head.index("復旧費の公費50%・民間50%は未較正", a)
head = head[:a] + "本線の経済の数値はM24aj固定納品 <code>2aa1e96575d3ddc7dc542f056c4dfae9fd1df028</code> と一致します。本UIは同じ納品の <code>Data/</code> と、M24ajの比較画面の固定表から生成しています。" + head[b:]
tail = sub(tail, 'const bgKey=()=>scen().group==="prev"?"BG_AI":"BG";', 'const bgKey=()=>"BG";')
tail = sub(tail, 'const isBg=()=>scen().key==="BG"||scen().key==="BG_AI";', 'const isBg=()=>scen().key==="BG";')
tail = sub(tail, 'const ref=base(st.dif==="4"?bgKey():"NONE");', 'const ref=base(st.dif==="4"?bgKey():st.dif==="5"?scen().ref:"NONE");')
tail = sub(tail, 'value(base(st.dif==="4"?bgKey():"NONE"),p,m,st.per)', 'value(base(st.dif==="4"?bgKey():st.dif==="5"?scen().ref:"NONE"),p,m,st.per)')
tail = sub(tail, 's.group==="main"||s.group==="sens"||s.group==="prev";$("evcard")', 's.group==="main";$("evcard")')
tail = sub(tail, 'if(!c){$("cons").textContent="";$("cons").append(row(["この条件の制約の表は、M24ahの比較画面を参照してください。"],false));return;}\n  ', "")
tail = sub(tail, 'table("strict",["条件",...POL],D.strict);',
           'table("strict",["条件／規則","原資","予定還元","計上","現金支払","未払残","償還","繰延残","停止年"],D.strict);')
tail = sub(tail, 'event=s.group==="main"||s.group==="sens"||s.group==="prev";', 'event=s.group==="main";')
tail = sub(tail, 'for(const o of $("dif").options){o.disabled=(o.value==="2"||o.value==="3"||o.value==="4")&&(!event||(o.value==="4"&&isBg()));}',
           'for(const o of $("dif").options){o.disabled=o.value==="5"?!s.ref:(o.value==="2"||o.value==="3"||o.value==="4")&&(!event||(o.value==="4"&&isBg()));}')
a = tail.index("const groups={")
b = tail.index("};", a) + 2
tail = tail[:a] + 'const groups={peace:"平時",main:"危機イベント（本線）",var:"今回の感度"};' + tail[b:]
data = json.dumps(D, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
html = head + data + tail
(root / "UI").mkdir(exist_ok=True)
(root / "UI/Comparison_M24ak_Standalone.html").write_text(html, encoding="utf-8")
print(len(html), len(S), len(scen))
