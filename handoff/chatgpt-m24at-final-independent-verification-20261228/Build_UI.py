"""Generate the two-panel viewer from the pinned M24at viewer."""
import json
import sys
from pathlib import Path
import pandas as pd

fixed, out = map(Path, sys.argv[1:])
html = (fixed / "UI/Comparison_M24at.html").read_text()
frame = pd.read_csv(out / "Public_Baseline_Annual.csv", float_precision="round_trip")
metrics = json.loads((out / "Metrics.json").read_text())
prior = json.loads((fixed / "Data/UI_Status.json").read_text())["runs"]
years = list(range(2026, 2056))
statuses, runs = {}, {}
for row in pd.read_csv(out / "Case_Ledger.csv", keep_default_na=False).itertuples():
    status = {"READY":"OK","STOP":"STOP","UNEXECUTED":"未計算"}[row.status]
    historical = prior.get(row.case, {}).get("fails", [])
    if row.case == "GM_PZ_PS4_N3":
        historical = historical + ["M24ar 2049年STOP"]
    fail = []
    check = out / "Checks" / (row.case + ".json")
    if check.exists():
        fail = [k for k, v in json.loads(check.read_text())["checks"].items()
                if v["status"] == "FAIL" and k != "C13"]
    note = row.basis if status == "OK" else "基準環境の系列なし"
    statuses[row.case] = dict(state=status, note=note, fails=fail, history=historical)
    if status == "OK":
        selected = frame[frame.case == row.case].set_index("year").reindex(years)
        runs[row.case] = dict(values={key: [None if pd.isna(v) else float(v) for v in selected[key]]
                                     for key in metrics})
definitions = {
    "household_consumption_cash_income": "消費式参照の当年現金。帰属家賃を除き、家計国債利息を含む。",
    "household_accrual_income": "発生主義の家計可処分所得。",
    "household_receivable_stock": "期末の未収債権残高。",
}
data = dict(years=years, runs=runs, metrics=[dict(metric=k, label=v[0], unit=v[1], kind=v[2],
            definition=definitions.get(k, "年次フロー。" if v[2]=="flow" else "年末残高。")) for k,v in metrics.items()])
def packed(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</","<\\/")
a,b = html.index("const D="),html.index("const G=")
html = html[:a]+"const D="+packed(data)+";\nconst S="+packed(dict(runs=statuses))+";\n"+html[b:]
a,b = html.index("<p><b>"),html.index('<div class="f">')
html = html[:a]+"""<p><b>公開基準値候補・Owner最終選定待ち</b>。Python 3.12.16／NumPy 2.3.5／pandas 2.2.3／SciPy 1.17.0。基礎出典 9266075115c45552bc2f370f5f7e429e30007606。</p>
<p>企業借入上限は前年確定の発生主義収益指標の6倍。N3後半の投資停止はモデルの信用・維持更新制約を含みます。2026年は初期年です。</p>
<p>N3の医療自己負担は高額療養費の軽減を含まない窓口50%近似です。</p>
"""+html[b:]
html = html.replace("未検算の候補値","公開基準値候補")
html = html.replace('<label>指標<select id="m"></select></label>','')
a,b = html.index('<div id="status">'),html.index("<script>")
def panel(i,title):
    return (f'<section><h2>{title}</h2><label>指標<select id="m{i}"></select></label>'
            f'<svg id="s{i}" viewBox="0 0 600 320" role="img" aria-label="{title}"></svg>'
            f'<p id="tip{i}"></p><div class="scroll"><table id="t{i}"></table></div><p id="def{i}"></p>'
            f'<details><summary>年次表</summary><div class="scroll"><table id="annual{i}"></table></div></details></section>')
html=html[:a]+'<div id="status"></div><div id="legend"></div><div class="panels">'+panel(1,"GDP")+panel(2,"比較指標")+'</div>\n'+html[b:]
html=html.replace("</style>",'''body{max-width:1250px}h2{font-size:1rem;margin:0 0 8px}
.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-top:12px}
section{padding:12px;border:1px solid var(--grid);border-radius:8px;min-width:0}
.scroll{overflow-x:auto}select{max-width:100%}@media(max-width:800px){.panels{grid-template-columns:1fr}}
</style>''')
html=html.replace('const K={P:', 'const K={M:"旧M（診断）",P:')
html=html.replace('el.value=vals.includes(old)?old:vals[0]', 'el.value=vals.includes(old)?old:vals.includes("P")?"P":vals[0]')
line=next(x for x in html.splitlines() if x.startswith('fill($("m")'))
html=html.replace(line,'''const label=k=>{const x=D.metrics.find(m=>m.metric===k);return x.label+"（"+x.unit+"）"};
fill($("m1"),["real_gdp","nominal_gdp"],label);
fill($("m2"),D.metrics.map(x=>x.metric).filter(k=>!["real_gdp","nominal_gdp"].includes(k)),label);''')
html=html.replace('v:D.runs[id].values,fails:st.fails||[]','v:D.runs[id].values,fails:st.fails||[],note:st.note,history:st.history||[]')
html=html.replace('function draw(){const sel=pick(),m=$("m").value,info=', 'function chart(sel,suffix){const m=$("m"+suffix).value,info=')
status=next(x for x in html.splitlines() if '$("status").innerHTML' in x)
legend=next(x for x in html.splitlines() if '$("legend").innerHTML' in x)
html=html.replace(status,"").replace(legend,"")
dollar=chr(36)
status=status.replace('x.state+"　"+x.note}</div>', 'x.state+"　"+x.note}'+dollar+'{x.state==="OK"?"｜"+x.note+(x.history.length?"｜履歴 "+x.history.join("、"):""):""}</div>')
for key in ["s","tip","t","def","x"]:
    html=html.replace(f'$("'+key+'")', '$("'+key+'"+suffix)')
html=html.replace('id="x" y1=', 'id="x'+dollar+'{suffix}" y1=')
annual = """ $("annual"+suffix).innerHTML="<tr><th>年</th>"+POL.map(p=>"<th>"+p+"</th>").join("")+"</tr>"+
 ys.map((year,i)=>"<tr><td>"+year+"</td>"+POL.map(p=>"<td>"+(sel[p].state==="OK"?fmt(sel[p].v[m][i]):"—")+"</td>").join("")+"</tr>").join("");
"""
html=html.replace(' $("def"+suffix).textContent=', annual+' $("def"+suffix).textContent=')
html=html.replace('["g","c","d","m"].forEach(i=>$(i).onchange=draw);draw();',
    'function draw(){const sel=pick(),ok=POL.filter(p=>sel[p].state==="OK");\n'+status+'\n'+legend+
    '\nchart(sel,"1");chart(sel,"2")}\n["g","c","d","m1","m2"].forEach(i=>$(i).onchange=draw);draw();')
(out / "Comparison_M24at.html").write_text(html)
