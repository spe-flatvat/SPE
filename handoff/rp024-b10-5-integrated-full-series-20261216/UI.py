"""Build the B10-5 static comparison from the B9 layout and chart code."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

FIELDS = {
    "real_gdp_trn":("実質GDP","実質兆円"),
    "nominal_gdp_trn":("名目GDP","名目兆円"),
    "price_index":("GDPデフレーター","2026年＝100"),
    "inflation_pct":("実現インフレ率","%"),
    "household_real_resources":("家計実質資源","実質兆円相当"),
    "production_capital":("生産資本","実質兆円"),
    "production_investment":("実現生産投資","実質兆円"),
    "tax_revenue_trn":("税収","名目兆円"),
    "gg_pb":("一般政府PB","名目兆円"),
    "central_interest_paid":("中央利払い","名目兆円"),
    "central_debt":("条件付き中央債務","名目兆円"),
    "central_debt_pct":("条件付き中央債務／GDP","%"),
    "central_uncovered_need":("中央未充当","名目兆円"),
    "supplemental_issue":("追加復旧純発行","名目兆円"),
    "resource_room_nominal_trn":("復旧資金枠","名目兆円"),
    "backlog_real_trn":("残工事","実質兆円"),
    "real_gdp_trn_vs_own_bg":("実質GDPの自系列平時差","実質兆円"),
    "real_gdp_trn_vs_sq_bg":("実質GDPの共通SQ平時差","実質兆円"),
    "real_gdp_trn_vs_b9":("実質GDPのB9絶対水準差","実質兆円"),
}
ROUTES=("A_NEGATIVE_M05","C_NEGATIVE_M05","C_BASE_1PCT")


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def pack(item):
    return json.dumps(item,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")


def numeric(value):
    return None if value in (None,"","N/A") else float(value)


def build(out,b9):
    template=(b9/"Comparison.html").read_text()
    style=template[template.index("<style>"):template.index("</style>")+len("</style>")]
    chart=template[template.index("  const width=chart.clientWidth"):template.index("\n}\nfor(const input")]

    for route in ROUTES:
        data=defaultdict(list)
        for mode in ("OFF","ON","B9"):
            for r in rows(out/f"Annual_{route}_{mode}.csv"):
                build_row(data,mode,r)
        for r in rows(out/"Representative.csv"):
            if route==r["condition"]+"_"+r["path"]:
                build_row(data,r["mode"],r)
        (out/f"Data_{route}.js").write_text("SPE["+pack(route)+"]="+pack(data)+";\n")
    summary=rows(out/"Series_Summary.csv")
    html='''<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SPE｜B10-5 政策比較</title>
''' + style + '''
<style>
section,fieldset{min-width:0}
#recovery-summary{white-space:pre-wrap;overflow-wrap:anywhere}
.scroll{max-width:100%}
</style></head>
<body>
<header><p>SUZUME PolicyCraft Engine</p><h1>政策シミュレーション比較</h1>
<p>RP-024 B10-5 · 2026〜2055年 · 正式未採用</p></header>
<main><section aria-labelledby="filter-title"><h2 id="filter-title">比較条件</h2>
<div class="filters">
<label>モデル<select id="version">
<option value="OFF">B10-5 政策準拠</option><option value="ON">B10-5 有限調達診断</option>
<option value="B9">B9 統合</option><option value="B101">B10-1 代表</option>
<option value="B102">B10-2 代表</option><option value="B103">B10-3 代表</option>
<option value="B104OFF">B10-4 政策準拠・代表</option><option value="B104ON">B10-4 有限調達・代表</option>
</select></label>
<label>共通条件・成長経路<select id="route"><option value="C_NEGATIVE_M05">C／−0.5%経路</option>
<option value="C_BASE_1PCT">C／+1%経路</option><option value="A_NEGATIVE_M05">A／−0.5%経路</option></select></label>
<label>危機条件<select id="risk"><option value="BACKGROUND">平時</option>
<option value="TAIWAN">台湾単独</option><option value="NANKAI">南海単独</option><option value="COMPOUND">複合危機</option></select></label>
<label>比較指標<select id="metric"></select></label>
</div>
<fieldset id="policies"><legend>施策</legend><label><input type="checkbox" value="SQ" checked>現状維持 SQ</label>
<label><input type="checkbox" value="F" checked>F</label><label><input type="checkbox" value="N3" checked>N3</label></fieldset>
<fieldset><legend>基準線</legend><label><input id="own" type="checkbox" checked>同施策の平時</label>
<label><input id="common" type="checkbox" checked>共通SQ平時</label></fieldset></section>
<section aria-labelledby="chart-title"><h2 id="chart-title">年次推移</h2>
<p id="status" class="warning" role="status" hidden></p><div id="legend" class="legend"></div>
<canvas id="chart" aria-label="選択した年次指標のグラフ" role="img"></canvas>
<pre id="recovery-summary"></pre>
<div class="scroll" tabindex="0" aria-label="年次値の表"><table id="annual"><thead></thead><tbody></tbody></table></div>
</section>
<section><h2>計算の範囲</h2><p>有限調達は追加発行枠の診断条件です。価格・資材アクセス・投資等の係数は未較正です。
実績CPI、実際の国債残高、市場消化・借換え・金融政策、家計・企業の流動性は対象外です。
空欄は未計算または適用外です。未収束の参考値は画面で表示します。</p>
<p><a id="csv">表示系列の年次CSV</a> ／ <a href="Series_Summary.csv">回復・累積差集計</a> ／
<a href="Sensitivity.csv">固定感度</a> ／ <a href="Report.md">報告</a></p>
</section></main>
<noscript>比較表示にはJavaScriptが必要です。</noscript>
<script>const SPE={};</script>
'''+"\n".join(f'<script src="Data_{route}.js"></script>' for route in ROUTES)+'''
<script>
"use strict";
const fields='''+pack(FIELDS)+''';
const summaries='''+pack(summary)+''';
const el=id=>document.getElementById(id);
const chart=el("chart");
const metric=el("metric");
const metrics=Object.keys(fields);
for(const n of metrics)metric.add(new Option(fields[n][0],n));
const format=new Intl.NumberFormat("ja-JP",{maximumFractionDigits:2});
const palette={SQ:"#30578a",F:"#126346",N3:"#9b461d"};
function textCell(row,tag,text,value){
  const c=document.createElement(tag); c.textContent=text;
  if(Number.isFinite(value))c.dataset.value=value;
  row.append(c);
}
function redraw(){
  const mode=el("version").value, route=el("route").value, risk=el("risk").value;
  const field=6+metrics.indexOf(metric.value);
  const selected=Array.from(document.querySelectorAll("#policies input:checked"),input=>input.value);
  const data=SPE[route][mode]||[];
  const series={}, labels={}, colors={}, dashes={};
  function add(id,policy,event,label,dash){
    const rr=data.filter(r=>r[2]===event&&r[3]===policy);
    if(rr.length){
      series[id]=rr; labels[id]=label; colors[id]=palette[policy];dashes[id]=dash;
    }
  }
  for(const p of selected)add(p,p,risk,p,[]);
  const shown=Object.keys(series).length;
  if(shown&&risk!=="BACKGROUND"&&el("own").checked)
    for(const p of selected)add(p+"-bg",p,"BACKGROUND",
      p==="SQ"&&el("common").checked?"共通SQ平時":p+" 平時",[6,4]);
  if(shown&&el("common").checked&&!(risk==="BACKGROUND"&&selected.includes("SQ"))&&
     !series["SQ-bg"])add("common","SQ","BACKGROUND","共通SQ平時",[2,4]);
  const policies=Object.keys(series);
  const [title,unit]=fields[metric.value];
  el("chart-title").textContent=title+"（"+unit+"）";
  const warning=policies.some(p=>series[p].some(r=>!r[5]));
  const status=el("status");
  status.textContent=warning?"未収束の参考値を含みます。":!selected.length?"表示施策を選択してください。":
    !shown?"選択した版・条件は未計算です。":!policies.some(p=>series[p].some(r=>Number.isFinite(r[field])))?
    "選択した指標は未計算または適用外です。":"";
  status.hidden=!status.textContent;
  el("legend").replaceChildren(...policies.map(p=>{
    const span=document.createElement("span");span.style.setProperty("--swatch",colors[p]);span.textContent=labels[p];return span;
  }));
  const matching=summaries.filter(r=>r.mode===mode&&r.condition+"_"+r.path===route&&
    r.risk_case===risk&&selected.includes(r.policy));
  const fmt=v=>v===""||v==null?"—":format.format(Number(v));
  el("recovery-summary").textContent=matching.map(r=>
    r.policy+"　累積GDP（兆円） 自系列平時差 "+fmt(r.signed_own_bg)+" ／ 損失のみ "+fmt(r.loss_only)+
    " ／ SQ平時差 "+fmt(r.signed_sq_bg)+"（平時水準差 "+fmt(r.signed_bg_level_vs_sq)+"）"+
    "\\n　B9絶対差 "+fmt(r.signed_level_vs_b9)+"（平時水準差 "+fmt(r.signed_bg_level_vs_b9)+
    " ＋ 危機差の変化 "+fmt(r.signed_crisis_gap_change_vs_b9)+"）"+
    "\\n　回復年 物理 "+(r.physical_clear_year||"—")+" ／ GDP "+(r.gdp_recovery_year||"—")+
    " ／ 家計 "+(r.household_recovery_year||"—")+" ／ 財政 "+(r.fiscal_recovery_year||"—")).join("\\n");
  el("csv").href=["OFF","ON","B9"].includes(mode)?"Annual_"+route+"_"+mode+".csv":"Representative.csv";
  const tab=el("annual");tab.tHead.replaceChildren();tab.tBodies[0].replaceChildren();
  const headings=tab.tHead.insertRow();textCell(headings,"th","年");
  for(const p of policies)textCell(headings,"th",labels[p]+"（"+unit+"）");
  if(shown)for(let year=2026;year<=2055;year++){
    const line=tab.tBodies[0].insertRow();textCell(line,"th",year);
    for(const p of policies){
      const v=series[p][year-2026]?.[field];
      textCell(line,"td",Number.isFinite(v)?format.format(v):"N/A",v);
    }
  }
''' + chart + '''
}
for(const input of document.querySelectorAll("select,input"))input.addEventListener("change",redraw);
window.addEventListener("resize",redraw);
redraw();
</script></body></html>
'''
    (out/"Comparison.html").write_text(html)


def build_row(data,mode,r):
    data[mode].append([r["condition"],r["path"],r["risk_case"],r["policy"],int(r["year"]),
                       r.get("converged")=="True",*[numeric(r.get(n)) for n in FIELDS]])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--b9",type=Path,required=True)
    args=parser.parse_args()
    build(args.output,args.b9)
