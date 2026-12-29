"""Self-contained comparison page (inline SVG, no external resources) from deliver/Annual.csv and Summary.csv."""
import json, math
from pathlib import Path
import pandas as pd
OUT=Path('/home/claude/h4/deliver')
data=pd.read_csv(OUT/'data/Annual.csv'); summ=pd.read_csv(OUT/'data/Summary.csv')
metrics=json.loads((OUT.parent/'tmp/metrics.json').read_text())
series={}
for p in ('SQ','F','N3'):
    series[p]={}
    for v in ('OLD','WORK','NEW'):
        g=data[(data.policy==p)&(data.version==v)].set_index('year')
        series[p][v]={k:[None if (y not in g.index or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),2) for y in range(2026,2076)] for k,_ in metrics}
stops={p:{v:{} for v in ('OLD','WORK','NEW')} for p in ('SQ','F','N3')}
for _,r in summ.iterrows():
    if r.version in ('OLD','WORK','NEW'):
        stops[r.policy][r.version]=dict(part=None if pd.isna(r.first_partial_approval) else int(r.first_partial_approval),
          stop=None if pd.isna(r.first_stop) else int(r.first_stop),n=int(r.stop_years),
          restart=None if pd.isna(r.restart_years) else str(r.restart_years))
payload=json.dumps(dict(m=metrics,s=series,t=stops),ensure_ascii=False,separators=(',',':'))
html='''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SPE 信用回復機構研究 新旧比較 2026–2075</title>
<style>
:root{color-scheme:light;--bg:#ffffff;--ink:#1c1c1a;--sub:#5d5c57;--grid:#e7e6e2;--axis:#b9b7b0;--c0:#257de0;--c1:#f47230;--c2:#00b894}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#191919;--ink:#f2f1ee;--sub:#b3b1aa;--grid:#2e2e2c;--axis:#55544f;--c0:#338ced;--c1:#e76624;--c2:#00a888}}
body{margin:0;padding:16px;background:var(--bg);color:var(--ink);font:14px/1.6 system-ui,-apple-system,"Noto Sans JP",sans-serif}
main{max-width:1100px;margin:0 auto}h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:0}p{margin:6px 0;color:var(--sub)}
.bar{position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:2;display:flex;gap:14px;flex-wrap:wrap;align-items:center;border-bottom:1px solid var(--grid)}
button{font:inherit;padding:4px 16px;border:1px solid var(--axis);background:transparent;color:var(--ink);border-radius:6px;cursor:pointer}
button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.key{display:inline-flex;align-items:center;gap:6px;margin-right:12px}.key svg{width:22px;height:8px}
table{border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:12.5px}th,td{white-space:nowrap;padding:3px 8px;border-bottom:1px solid var(--grid);text-align:right}th:first-child,td:first-child{text-align:left}
.scroll{overflow:auto;max-height:280px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:22px;margin-top:14px}
.card svg.plot{width:100%;height:auto;display:block;touch-action:pan-y}
.tick{font-size:10px;fill:var(--sub)}.read{min-height:22px;font-size:12px;color:var(--sub);font-variant-numeric:tabular-nums}
details summary{cursor:pointer;font-size:12px;color:var(--sub)}
</style></head><body><main>
<h1>信用回復機構研究 新旧比較（2026–2075年度）</h1>
<p>条件：非労働成長−0.5%・複合リスク・追加需要 日本側支払50%・R100・FINAL50_GM_CP_P。研究計算であり正式結果ではありません。単位：兆円（実質は2026年価格系列のモデル単位）。グラフの上をなぞると年度ごとの値が出ます。</p>
<p>「旧正式」の2056年度以降は、正式コードを研究用に延長した非公式値です（破線）。欠けている線はその版に記録がない年度です。</p>
<div class="bar"><span id="tabs"></span><span id="legend"></span></div>
<h2 style="margin-top:14px">信用停止の年度</h2><div class="scroll"><table id="stops"></table></div>
<div class="grid" id="charts"></div>
</main>
<script>
const D=__DATA__;
const V=[["OLD","旧正式"],["WORK","Work統合研究"],["NEW","今回"]];
const Y=Array.from({length:50},(_,i)=>2026+i);
let P="N3";
const el=(t,a={},p)=>{const n=document.createElementNS(t[0]==="~"?"http://www.w3.org/2000/svg":"http://www.w3.org/1999/xhtml",t.replace("~",""));for(const k in a)n.setAttribute(k,a[k]);if(p)p.appendChild(n);return n};
const f=v=>v==null?"—":v.toLocaleString("ja-JP",{maximumFractionDigits:Math.abs(v)<100?1:0});
function nice(max){const e=Math.pow(10,Math.floor(Math.log10(max/4)));const m=max/4/e;const s=(m<=1?1:m<=2?2:m<=2.5?2.5:m<=5?5:10)*e;return[s,Math.ceil(max/s)*s]}
function draw(){
  document.querySelectorAll("#tabs button").forEach(b=>b.setAttribute("aria-pressed",b.textContent===P));
  const t=document.getElementById("stops");t.textContent="";
  const hr=el("tr",{},t);["版","初の一部承認","初の停止","停止した年数","再開"].forEach(h=>el("th",{},hr).textContent=h);
  V.forEach(([v,name])=>{const s=D.t[P][v];const r=el("tr",{},t);[name,s.part??"なし",s.stop??"なし",s.n,s.restart??(s.n?"なし":"—")].forEach(c=>el("td",{},r).textContent=c)});
  const box=document.getElementById("charts");box.textContent="";
  D.m.forEach(([k,label])=>{
    const card=el("div",{class:"card"},box);el("h2",{},card).textContent=label;
    const read=el("div",{class:"read"},card);
    const W=360,H=190,L=44,R=8,T=8,B=20;
    const svg=el("~svg",{viewBox:`0 0 ${W} ${H}`,class:"plot",role:"img","aria-label":label},card);
    const all=V.flatMap(([v])=>D.s[P][v][k]).filter(x=>x!=null);
    let lo=Math.min(0,...all),hi=Math.max(...all,0);if(hi-lo<1e-9)hi=1;
    const [step,top]=nice(Math.max(hi,-lo,1e-9));const ymin=lo<-1e-6?-Math.ceil(-lo/step)*step:0,ymax=Math.max(step,Math.ceil(hi/step)*step);
    const x=i=>L+(W-L-R)*i/49,y=v=>T+(H-T-B)*(1-(v-ymin)/(ymax-ymin));
    for(let g=ymin;g<=ymax+step/2;g+=step){el("~line",{x1:L,x2:W-R,y1:y(g),y2:y(g),stroke:g===0?"var(--axis)":"var(--grid)","stroke-width":1},svg);el("~text",{x:L-5,y:y(g)+3,"text-anchor":"end",class:"tick"},svg).textContent=f(g)}
    [2026,2035,2045,2055,2065,2075].forEach(yr=>el("~text",{x:x(yr-2026),y:H-6,"text-anchor":yr===2075?"end":yr===2026?"start":"middle",class:"tick"},svg).textContent=yr);
    V.forEach(([v],j)=>{
      const path=(from,to,dash)=>{let d="",pen=false;for(let i=from;i<=to;i++){const val=D.s[P][v][k][i];if(val==null){pen=false;continue}d+=(pen?"L":"M")+x(i).toFixed(1)+" "+y(val).toFixed(1);pen=true}
        if(d)el("~path",{d,fill:"none",stroke:`var(--c${j})`,"stroke-width":2,"stroke-linejoin":"round",...(dash?{"stroke-dasharray":"5 3"}:{})},svg)};
      if(v==="OLD"){path(0,29,false);path(29,49,true)}else path(0,49,false)});
    const cross=el("~line",{y1:T,y2:H-B,stroke:"var(--sub)","stroke-width":1,visibility:"hidden"},svg);
    const show=e=>{const r=svg.getBoundingClientRect();const i=Math.max(0,Math.min(49,Math.round(((e.clientX-r.left)*W/r.width-L)/(W-L-R)*49)));
      cross.setAttribute("x1",x(i));cross.setAttribute("x2",x(i));cross.setAttribute("visibility","visible");
      read.textContent=Y[i]+"年度　"+V.map(([v,n])=>n+" "+f(D.s[P][v][k][i])).join("　")};
    svg.addEventListener("pointermove",show);svg.addEventListener("pointerdown",show);
    const det=el("details",{},card);el("summary",{},det).textContent="表で見る";
    const sc=el("div",{class:"scroll"},det),tb=el("table",{},sc);
    det.addEventListener("toggle",()=>{if(!det.open||tb.childNodes.length)return;const h=el("tr",{},tb);["年度",...V.map(v=>v[1]),"今回−旧","今回−Work"].forEach(c=>el("th",{},h).textContent=c);
      Y.forEach((yr,i)=>{const a=D.s[P].OLD[k][i],b=D.s[P].WORK[k][i],c=D.s[P].NEW[k][i];const r=el("tr",{},tb);[yr,f(a),f(b),f(c),f(a==null||c==null?null:c-a),f(b==null||c==null?null:c-b)].forEach(z=>el("td",{},r).textContent=z)})});
  });
}
["SQ","F","N3"].forEach(p=>{const b=el("button",{type:"button"},document.getElementById("tabs"));b.textContent=p;b.onclick=()=>{P=p;draw()}});
V.forEach(([v,n],j)=>{const s=el("span",{class:"key"},document.getElementById("legend"));const g=el("~svg",{viewBox:"0 0 22 8"},s);el("~line",{x1:0,x2:22,y1:4,y2:4,stroke:`var(--c${j})`,"stroke-width":3},g);s.appendChild(document.createTextNode(n))});
draw();
</script></body></html>
'''.replace('__DATA__',payload)
(OUT/'Comparison.html').write_text(html)
print(len(html))
