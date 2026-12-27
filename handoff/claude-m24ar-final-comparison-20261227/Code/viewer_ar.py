"""Self-contained comparison viewer from Data/UI_Data_M24ar.json.  usage: python -I -B Code/viewer_ar.py"""
import json

data = open("Data/UI_Data_M24ar.json", encoding="utf-8").read().replace("</", "<\\/")
PAGE = r"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SPE M24ar 比較（未検算の候補値）</title>
<style>
:root{--bg:#fcfcfb;--ink:#1a1a19;--muted:#6b6a66;--grid:#e4e3df;--SQ:#2a78d6;--F:#eb6834;--N3:#1baf7a}
@media (prefers-color-scheme:dark){:root{--bg:#1a1a19;--ink:#f2f1ee;--muted:#a3a29c;--grid:#34342f;--SQ:#3987e5;--F:#d95926;--N3:#199e70}}
body{margin:0;padding:16px;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,sans-serif;max-width:860px;margin-inline:auto}
h1{font-size:19px;margin:0 0 4px}p{margin:4px 0;color:var(--muted)}
.f{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}label{display:flex;flex-direction:column;font-size:12px;color:var(--muted)}
select{font:inherit;padding:4px;background:var(--bg);color:var(--ink);border:1px solid var(--grid);border-radius:6px}
svg{width:100%;height:auto;touch-action:pan-y}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;margin-top:8px}
td,th{border-bottom:1px solid var(--grid);padding:4px 6px;text-align:right}td:first-child,th:first-child{text-align:left}
.k{display:inline-block;width:18px;height:0;border-top:3px solid;vertical-align:middle;margin:0 4px 0 12px}
</style></head><body>
<h1>SQ・F・N3 比較（M24ar）</h1>
<p><b>候補値です。</b>自己検査のみで、独立検算は未実施、正式採用・公開承認はしていません。政策の順位や採否は示しません。</p>
<p>N3の医療負担は窓口50%をそのまま負担率とする近似（高額療養費の軽減を含まない上限側）。55%の限度額算出基準は未接続です。</p>
<div class="f">
<label>成長条件<select id="g"></select></label><label>危機<select id="c"></select></label>
<label>条件<select id="d"></select></label><label>指標<select id="m"></select></label></div>
<div id="legend"></div><svg id="s" viewBox="0 0 600 320" role="img" aria-label="年次推移"></svg><div id="tip" style="min-height:1.6em"></div>
<table id="t"></table><p id="def"></p>
<script>
const D=__DATA__;
const G={"0.0":"非労働成長0%","-0.005":"非労働成長−0.5%"},C={NONE:"平時",TAIWAN:"台湾有事",NANKAI:"南海トラフ",COMPOUND:"複合"};
const K={P:"本線P（M＝医療介護改定を含む）",PS0:"S0 料率固定",PS1:"S1 年金改定（法改正診断）",PS2:"S2 国庫3割（法改正診断）",PS3:"S3 つなぎ債",PS4:"S4 積立金活用",PS5:"S5 組合せ",PV2:"感度 V2（元本返済順序）",PD20:"感度 法人税 実効20%",PSTAT:"感度 法人税 合算法定実効20%",PNAT:"感度 法人税 国税法定20%＋地方",PC50:"感度 N3 現行限度額据置き（下限側）",PFA:"感度 F 予算段階確保"};
const $=i=>document.getElementById(i),runs=Object.entries(D.runs),POL=["SQ","F","N3"],DASH={SQ:"",F:"7 3",N3:"2 3"};
const uniq=a=>[...new Set(a)];
function fill(el,vals,lab){const old=el.value;el.innerHTML=vals.map(v=>`<option value="${v}">${lab(v)}</option>`).join("");if(vals.includes(old))el.value=old}
fill($("g"),["-0.005","0.0"],v=>G[v]||v);fill($("c"),["NONE","TAIWAN","NANKAI","COMPOUND"],v=>C[v]);
fill($("m"),D.metrics.map(x=>x.metric),v=>D.metrics.find(x=>x.metric===v).label);
const fmt=v=>v==null?"—":Math.abs(v)>=1000?Math.round(v).toLocaleString():v.toFixed(1);
function pick(){const g=$("g").value,c=$("c").value;
 const av=runs.filter(([,r])=>+r.meta.growth===+g&&r.meta.scenario===c);
 fill($("d"),Object.keys(K).filter(k=>av.some(([,r])=>r.meta.condition===k)),v=>K[v]);
 const d=$("d").value,out={};
 for(const p of POL){let h=av.find(([,r])=>r.meta.condition===d&&r.meta.policy===p),base=false;
  if(!h){h=av.find(([,r])=>r.meta.condition==="P"&&r.meta.policy===p);base=true}
  if(h)out[p]={v:h[1].values,base:base&&d!=="P"}}
 return out}
function draw(){const sel=pick(),m=$("m").value,info=D.metrics.find(x=>x.metric===m),ys=D.years;
 const all=POL.filter(p=>sel[p]).flatMap(p=>sel[p].v[m]).filter(v=>v!=null);
 let lo=Math.min(...all),hi=Math.max(...all);if(lo===hi){lo-=1;hi+=1}const pad=(hi-lo)*.06;lo-=pad;hi+=pad;
 const X=i=>52+i*(600-92)/(ys.length-1),Y=v=>290-(v-lo)/(hi-lo)*270;
 let h="";for(let i=0;i<5;i++){const v=lo+(hi-lo)*i/4;h+=`<line x1="52" x2="560" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/><text x="48" y="${Y(v)+4}" text-anchor="end" font-size="11" fill="var(--muted)">${fmt(v)}</text>`}
 ys.forEach((y,i)=>{if(y%5===1||y===2055)h+=`<text x="${X(i)}" y="310" text-anchor="middle" font-size="11" fill="var(--muted)">${y}</text>`});
 const ends=[];
 for(const p of POL){if(!sel[p])continue;let path="",pen=false;sel[p].v[m].forEach((v,i)=>{if(v==null){pen=false;return}path+=(pen?"L":"M")+X(i)+" "+Y(v);pen=true});
  h+=`<path d="${path}" fill="none" stroke="var(--${p})" stroke-width="2" stroke-dasharray="${DASH[p]}"/>`;const e=sel[p].v[m][ys.length-1];if(e!=null)ends.push([Y(e),p])}
 ends.sort((a,b)=>a[0]-b[0]);let last=-99;for(const[y,p]of ends){const yy=Math.max(y,last+13);last=yy;h+=`<text x="565" y="${yy+4}" font-size="12" fill="var(--ink)">${p}</text>`}
 h+=`<line id="x" y1="20" y2="290" stroke="var(--muted)" visibility="hidden"/>`;$("s").innerHTML=h;
 $("legend").innerHTML=POL.filter(p=>sel[p]).map(p=>`<span class="k" style="border-color:var(--${p});border-top-style:${p==="SQ"?"solid":p==="F"?"dashed":"dotted"}"></span>${p}${sel[p].base?"（この条件は対象外：本線Pを表示）":""}`).join("");
 const flow=info.kind==="flow";
 $("t").innerHTML=`<tr><th>政策</th><th>${flow?"2027–2055累計":"—"}</th><th>2055年</th></tr>`+POL.filter(p=>sel[p]).map(p=>{const a=sel[p].v[m];return`<tr><td>${p}</td><td>${flow?fmt(a.slice(1).reduce((s,v)=>s+(v||0),0)):"—"}</td><td>${fmt(a[ys.length-1])}</td></tr>`}).join("");
 $("def").textContent=`${info.label}（${info.unit}）：${info.definition}`;$("tip").textContent="グラフに触れると各年の値を表示します。";
 $("s").onpointermove=$("s").onpointerdown=e=>{const r=$("s").getBoundingClientRect(),px=(e.clientX-r.left)*600/r.width,i=Math.max(0,Math.min(ys.length-1,Math.round((px-52)/(508/(ys.length-1)))));
  const x=$("x");x.setAttribute("x1",X(i));x.setAttribute("x2",X(i));x.setAttribute("visibility","visible");
  $("tip").textContent=ys[i]+"年　"+POL.filter(p=>sel[p]).map(p=>p+" "+fmt(sel[p].v[m][i])).join("　")}}
["g","c","d","m"].forEach(i=>$(i).onchange=draw);draw();
</script></body></html>
"""
open("UI/Comparison_M24ar.html", "w", encoding="utf-8").write(PAGE.replace("__DATA__", data))
print("viewer written")
