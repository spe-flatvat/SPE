"""Self-contained comparison page.  Usage: build.py <out dir> <Comparison.html>"""
import json
import sys
from pathlib import Path
import pandas as pd

O, DEST = Path(sys.argv[1]), Path(sys.argv[2])
a = pd.read_csv(O / 'Annual.csv')
M = dict(export_claim='輸出未収（兆円）', credit_refused='否認された融資額', nfc_operating_cash='企業の営業現金収支', firm_investment_real='企業の実質投資',
         real_gdp='実質GDP', capacity='生産能力', consumption_real='実質消費', price_level='物価水準', bank_fx_securities='銀行が持つ外貨建て証券',
         bank_assets='銀行の総資産', bank_capital_ratio_pct='銀行の自己資本比率（%）', bank_liquidity_ratio_pct='銀行の流動性比率（%）',
         bank_reserve_only_liquidity='準備預金だけで見た流動性余力', government_debt='政府債務（名目）', fx_converted='当年の外貨買取',
         export_recovered_yen='円で回収した過去の未収', row_principal_paid='海外側の元本返済', loans_nfc='企業向け貸出残高',
         arrears_nfc='企業の延滞', writeoff_nfc='貸倒償却', household_deposits='家計預金')
data = {}
for (v, g, p), t in a.groupby(['version', 'growth', 'policy']):
    t = t.set_index('year')
    data[f'{p}|{g}|{v}'] = {k: [None if pd.isna(t[k].get(y)) else round(float(t[k][y]), 3) for y in range(2027, 2076)] for k in M}
page = r'''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SPE N3対外決済の限定研究 比較</title>
<style>:root{--bg:#fff;--fg:#1a1a19;--mut:#66655f;--line:#dddcd6;--b:#8a897f;--f:#2a6fdb;--s:#c4671f}
@media(prefers-color-scheme:dark){:root{--bg:#161615;--fg:#eeeee8;--mut:#a3a298;--line:#34342f;--b:#8f8e84;--f:#6ea2ff;--s:#e2925a}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 system-ui,sans-serif;padding:14px;max-width:760px;margin:auto}
h1{font-size:19px;margin:0 0 8px}h2{font-size:14px;margin:18px 0 2px}button{font:inherit;border:1px solid var(--line);background:none;color:var(--fg);border-radius:16px;padding:4px 12px;margin:2px}
button.on{background:var(--fg);color:var(--bg)}.mut{color:var(--mut);font-size:12.5px}svg{width:100%;height:auto;touch-action:pan-y}text{fill:var(--mut);font-size:11px}</style>
<h1>N3の対外決済と信用停止（研究比較）</h1>
<p><b>外貨の戻りを記帳すると、非労働成長0%のN3では融資否認が17年から0年になります。ただし銀行の対外証券が大きく膨らみ、流動性の余裕は細ります。正式採用はしていない研究結果です。</b></p>
<div id="p"></div><div id="g"></div><div id="e"></div><div id="leg" class="mut"></div><div id="c"></div>
<p class="mut">基準はPlus統合版の研究設定、修正は SPE_RESEARCH_FX_RECYCLE=ON。Fは追加償還の研究条件（未裁定）。金額は兆円、実質値はモデル単位。グラフに触れると年度と値を表示します。</p>
<script>const D=__DATA__,M=__M__,S={p:'N3',g:'z',e:2075};
const V=[['BASE','基準','--b',''],['FIX','修正','--f',''],['STOCK1200','枠を1200に拡大（参考）','--s','5 4']];
function btn(id,list){const el=document.getElementById(id);el.innerHTML='';for(const[k,l]of list){const b=document.createElement('button');b.textContent=l;if(S[id]==k)b.className='on';b.onclick=()=>{S[id]=k;draw()};el.appendChild(b)}}
const f=v=>v==null?'–':Math.abs(v)>=100?Math.round(v).toLocaleString():v.toFixed(Math.abs(v)<10?2:1);
function draw(){btn('p',[['N3','N3'],['SQ','SQ'],['F','F']]);const gs=S.p=='F'?[['z','非労働成長0%']]:[['z','非労働成長0%'],['m05','−0.5%']];if(S.p=='F')S.g='z';btn('g',gs);btn('e',[[2055,'2027〜2055'],[2075,'2027〜2075']]);
const vs=V.filter(v=>D[S.p+'|'+S.g+'|'+v[0]]),n=S.e-2026;
document.getElementById('leg').innerHTML=vs.map(v=>`<span style="color:var(${v[2]})">${v[3]?'┄':'━'}</span> ${v[1]}`).join('　');
const c=document.getElementById('c');c.innerHTML='';for(const k in M){const s=vs.map(v=>D[S.p+'|'+S.g+'|'+v[0]][k].slice(0,n)),all=s.flat().filter(x=>x!=null);let lo=Math.min(0,...all),hi=Math.max(...all);if(hi==lo)hi=lo+1;
const W=360,H=150,x=i=>44+i*(W-52)/(n-1),y=v=>8+(hi-v)*(H-28)/(hi-lo);
let g=[lo,(lo+hi)/2,hi].map(t=>`<line x1="44" x2="${W-8}" y1="${y(t)}" y2="${y(t)}" stroke="var(--line)"/><text x="40" y="${y(t)+4}" text-anchor="end">${f(t)}</text>`).join('');
g+=`<text x="44" y="${H-4}">2027</text><text x="${W-8}" y="${H-4}" text-anchor="end">${S.e}</text>`;
s.forEach((a,j)=>g+=`<polyline fill="none" stroke="var(${vs[j][2]})" stroke-width="2" stroke-dasharray="${vs[j][3]}" points="${a.map((v,i)=>v==null?'':x(i)+','+y(v)).join(' ')}"/>`);
const h=document.createElement('h2'),r=document.createElement('div'),d=document.createElement('div');h.textContent=M[k];r.className='mut';
const show=i=>r.textContent=(2027+i)+'年度　'+s.map((a,j)=>vs[j][1].split('（')[0]+' '+f(a[i])).join('　');show(n-1);
d.innerHTML=`<svg viewBox="0 0 ${W} ${H}">${g}</svg>`;const sv=d.firstChild;sv.onpointermove=sv.onpointerdown=ev=>{const b=sv.getBoundingClientRect(),i=Math.round(((ev.clientX-b.left)/b.width*W-44)/(W-52)*(n-1));show(Math.max(0,Math.min(n-1,i)))};
c.append(h,r,d)}}draw();</script></html>'''
DEST.write_text(page.replace('__DATA__', json.dumps(data, separators=(',', ':'))).replace('__M__', json.dumps(M, ensure_ascii=False)), encoding='utf-8')
print(DEST.stat().st_size)
