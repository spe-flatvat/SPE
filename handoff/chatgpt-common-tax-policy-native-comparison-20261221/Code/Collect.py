import sys,json
from pathlib import Path
import pandas as pd
root,out=map(Path,sys.argv[1:3])
out.mkdir(exist_ok=True,parents=True)
blocks=[]
for name in ('SQ','F','N3'):
 p=root/name
 if not (p/'Kernel_ON_Annual.csv').exists():continue
 a=pd.read_csv(p/'Kernel_ON_Annual.csv')
 assert list(a.year)==list(range(2026,2026+len(a)))
 assert (a.iloc[0].gdp_nominal,a.iloc[0].real_gdp)==(600,580)
 assert (a.real_gdp<=a.capacity+1e-8).all()
 a=a[['year','real_gdp','gdp_nominal','capacity','HH_cash_resource','cash_delivery_household_consumption','formation_real','gg_pb','gg_debt','AP_GOV','AP_SS']]
 a['HH_cash_less_consumption']=a.HH_cash_resource-a.cash_delivery_household_consumption
 c=pd.read_csv(p/'Cash_Annual.csv').set_index('year')
 j=pd.read_csv(p/'accounting_journal.csv')
 j=j[(j.year>2026)&(j.sector!='SS')].copy()
 j['residual']=[c.at[y,'dep_'+s]-c.at[y-1,'dep_'+s]-net-old-fin for y,s,net,old,fin in zip(j.year,j.sector,j.cash_net,j.repayment_net,j.financing_net)]
 assert j.residual.abs().max()<=1e-6
 j.to_csv(out/f'{name}_Cash_Check.csv',index=False)
 t=pd.read_csv(p/'Policy_Tax.csv')
 tax=pd.read_csv(p/'Tax_Sources.csv')
 for source,k in tax.groupby('source'):
  for field in ['accrued','cash','unpaid','old_cash']:
   t=t.merge(k.groupby('year')[field].sum().rename(source+'_'+field),how='left',on='year')
 assert ((t.identified_vat+t.remainder_held-t.consumption_tax_accrued).abs()<1e-7).all()
 a=a.merge(t,how='left',on='year')
 for file, cols in [('Government_Market',['settled','unraised']),('Credit_Annual',['reserves_close','executed_total','signed_liquidity_at_screen']),('BOJ_Annual',['confirmed_reserves'])]:
  a=a.merge(pd.read_csv(p/(file+'.csv'))[['year',*cols]],how='left',on='year')
 profit=pd.read_csv(p/'enterprise_profit.csv').groupby('year').entrepreneurial_profit.sum()
 a=a.merge(profit,how='left',on='year')
 f=pd.read_csv(p/'Kernel_ON_Fiscal.csv')
 f=f.loc[f.scope.eq('GENERAL_GOVERNMENT'),['year','uncovered_need','interest_paid','interest_received']]
 a=a.merge(f,how='left',on='year')
 a['gg_accrual_deficit']=-a.gg_pb+a.interest_paid-a.interest_received
 raw=pd.read_csv(p/'Kernel_ON_Annual.csv')
 a['enterprise_investment_gross_order']=raw.I_firm
 a['reserve_proxy_minus_boj']=a.reserves_close-a.confirmed_reserves
 x=pd.read_csv(p/'Trade_Invoices.csv')
 assert x.invoice_id.is_unique
 assert (x.order-x.cash-x.credit-x.undelivered).abs().max()<=1e-8
 assert (t.consumption_tax_accrued-t.cash-t.unpaid).abs().max()<=1e-8
 if name=='N3':
  assert (t.rate_standard<=t.n3_planned+1e-12).all()
 if name=='F':
  assert (t.loc[t.year>=2033,'rate_standard']==.05).all()
  assert (t.loc[t.year.between(2030,2032),'rate_standard']==.08).all()
 print(name,len(a),j.residual.abs().max())
 cols=[k for k in ('cash','credit','undelivered','unidentified_deferral') if k in x]
 a=a.merge(x.groupby('year')[cols].sum().add_prefix('fulfilment_'),how='left',on='year')
 a.insert(0,'series',name)
 blocks.append(a)
if not blocks:raise SystemExit('no committed runs')
data=pd.concat(blocks,ignore_index=True)
sq=data[data.series.eq('SQ')].set_index('year')
idx=data.year.map(sq.real_gdp)
data['real_gdp_minus_SQ']=data.real_gdp-idx
data['cumulative_real_gdp_minus_SQ']=data.groupby('series').real_gdp_minus_SQ.cumsum()
if {'F','SQ'}<=set(data.series):
 f=data.series.eq('F')&data.year.ge(2036)
 diff=(data.loc[f,'year'].sub(1).map(data[data.series.eq('F')].set_index('year').cash)-data.loc[f,'year'].sub(1).map(sq.cash)).clip(lower=0)
 data.loc[f,'F_prior_cash_pool_diagnostic']=diff
 data.loc[f,'F_rebate_diagnostic']=diff/2
 data.loc[f,'F_debt_repay_diagnostic']=diff/2
data.to_csv(out/'Annual.csv',index=False)
payload=data.to_json(orient='records',double_precision=15)
html='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SPE 限定政策比較</title>
<style>body{font:16px system-ui;color:#172836;background:#f3f7f9;max-width:1100px;margin:auto;padding:1rem}header,section{background:white;border:1px solid #d9e3e9;border-radius:12px;padding:1rem;margin-bottom:1rem}select{padding:.5rem;margin:.25rem}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:.4rem;border-bottom:1px solid #ddd;text-align:right}canvas{width:100%;height:auto}.scroll{overflow:auto}</style>
<header><h1>SPE 限定政策比較</h1><p>2026–2055年、C−0.5%平時、C1。金額は兆円。確定年のみ表示。</p><details><summary>接続範囲と診断仮定</summary><p>共通履行台帳、識別済み家計消費税、F税率、N3確定所得判定を接続。食品比率25%は診断値。未同定残余は固定SQの年次値を共通据置。教育・土地・不動産、輸入・製品税、事業者別仕入控除と追加税制は未接続。F配分欄は前年確定現金から求めた診断値。</p></details></header>
<section><label>系列 <select id="series"></select></label><label>指標 <select id="metric"></select></label><canvas id="chart" width="850" height="300" aria-label="年次グラフ"></canvas><div class="scroll"><table id="table"></table></div></section>
<script>const data=PAYLOAD;
const sel=document.querySelector('#series'),met=document.querySelector('#metric'),table=document.querySelector('#table'),cv=document.querySelector('#chart');
for(const p of [...new Set(data.map(r=>r.series))])sel.add(new Option(p,p));
const names={real_gdp:'実質GDP',gdp_nominal:'名目GDP',capacity:'供給能力',HH_cash_resource:'家計現金所得',cash_delivery_household_consumption:'家計消費',formation_real:'総資本形成',identified_vat:'識別済みVAT',cash:'VAT納付',unpaid:'VAT未払',gg_pb:'基礎的財政収支',settled:'国債実行',unraised:'未調達',executed_total:'銀行信用',reserve_proxy_minus_boj:'準備代理と日銀の差',real_gdp_minus_SQ:'実質GDPのSQ差',cumulative_real_gdp_minus_SQ:'実質GDPの累積SQ差'};
for(const k of Object.keys(data[0]).filter(k=>!['series','year'].includes(k)))met.add(new Option(names[k]||k,k));
met.value='real_gdp';
const fmt=v=>typeof v==='number'?v.toLocaleString('ja-JP',{maximumFractionDigits:6}):v??'—';
function render(){const k=met.value,r=data.filter(x=>x.series===sel.value),sq=new Map(data.filter(x=>x.series==='SQ').map(x=>[x.year,x[k]]));let cum=0;
table.replaceChildren();const tr=table.insertRow();for(const label of ['年',names[k]||k,'SQ差','累積差']){const th=document.createElement('th');th.textContent=label;tr.append(th)}
let xs=[];for(const x of r){const v=x[k],b=sq.get(x.year),d=typeof v==='number'&&typeof b==='number'?v-b:null;if(d!==null)cum+=d;const row=table.insertRow();for(const val of [x.year,v,d,d===null?null:cum])row.insertCell().textContent=fmt(val);if(typeof v==='number')xs.push([x.year,v]);}
const g=cv.getContext('2d');g.clearRect(0,0,850,300);if(!xs.length)return;const lo=Math.min(...xs.map(x=>x[1])),hi=Math.max(...xs.map(x=>x[1]));g.strokeStyle='#147e86';g.lineWidth=3;g.beginPath();xs.forEach(([y,v],i)=>{const a=70+(y-2026)*760/29,b=260-(v-lo)*225/(hi-lo||1);i?g.lineTo(a,b):g.moveTo(a,b)});g.stroke();g.fillStyle='#172836';g.font='15px sans-serif';g.fillText(fmt(hi),4,36);g.fillText(fmt(lo),4,265);g.fillText('2026',70,290);g.fillText('2055',790,290);}
sel.onchange=met.onchange=render;render();</script></html>'''
(out/'Comparison_Standalone.html').write_text(html.replace('PAYLOAD',payload))
assert len(json.loads(payload))==len(pd.read_csv(out/'Annual.csv'))
