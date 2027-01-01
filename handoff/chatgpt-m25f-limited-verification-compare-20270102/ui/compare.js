"use strict";
const get = id => document.getElementById(id);
const policies = {SQ:"#155da4", F:"#a7431b", N3:"#137264"};
const policyNames = Object.keys(policies);
const years = Array.from({length:29}, (_,i) => 2027+i);
const metrics = FORMAL.metrics;
const fmt = new Intl.NumberFormat("ja-JP", {maximumFractionDigits:3});
const display = value => Number.isFinite(value) ? fmt.format(value) : "N/A";
const subtract = (a,b) => Number.isFinite(a) && Number.isFinite(b) ? a-b : null;
const headline = ["real_gdp","household_income_real","government_debt"];
const flows = headline.slice(0,2);
const selectors = [get("metric1"),get("metric2")];
for (const select of selectors) {
 for (const [key, meta] of Object.entries(metrics)) select.add(new Option(meta.label,key));
}
selectors[0].value = "real_gdp";
selectors[1].value = "household_income_real";
for (const input of [get("edition"),get("risk"),get("growth"),...selectors]) input.addEventListener("change",render);
function element(parent, type, attributes, content) {
 const node = document.createElementNS("http://www.w3.org/2000/svg", type);
 for (const [key,value] of Object.entries(attributes)) node.setAttribute(key,value);
 if (content !== undefined) node.textContent = content;
 parent.append(node);
}
function chart(svg, key, rows) {
 svg.replaceChildren();
 const {label,unit} = metrics[key];
 svg.setAttribute("aria-label", label + "の年次推移");
 const values = rows.map(r => r[key]).filter(Number.isFinite);
 if (!values.length) {
  element(svg,"text",{x:65,y:70},"表示できる数値がありません");
  return;
 }
 const low = Math.min(0,...values);
 const high = Math.max(0,...values) === low ? low + 1 : Math.max(0,...values);
 const x = year => 80 + (year - 2027) * 530 / 28;
 const y = value => 235 - (value - low) * 200 / (high - low);
 element(svg,"text",{x:12,y:18,"font-size":14},unit);
 for (let i=0;i<=4;i++) {
  const value = low + (high-low)*i/4;
  element(svg,"line",{x1:80,x2:610,y1:y(value),y2:y(value),stroke:"#dce3e8"});
  element(svg,"text",{x:72,y:y(value)+5,"text-anchor":"end","font-size":14},fmt.format(value));
 }
 for (const year of [2027,2035,2045,2055]) {
  element(svg,"text",{x:x(year),y:262,"text-anchor":"middle","font-size":14},year);
 }
 for (const [policy,color] of Object.entries(policies)) {
  let path = "";
  let previous = null;
  for (const row of rows.filter(r => r.policy === policy)) {
   if (!Number.isFinite(row[key])) { previous = null; continue; }
   path += (row.year === previous + 1 ? " L" : " M") + x(row.year) + " " + y(row[key]);
   previous = row.year;
  }
  if (path) element(svg,"path",{d:path,fill:"none",stroke:color,"stroke-width":3});
 }
}

const sourceRoot = "https://github.com/spe-flatvat/SPE/blob/";
const refs = {
 formal: sourceRoot+"e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4/public/compare/scenarios.js",
 work: sourceRoot+"adaa0fc4865e884f7945e6c31445e5524b60c7f0/handoff/chatgpt-m25f-final-integrated-verification-20270102/Annual_Comparison.csv",
 new: "../Verification.md"
};
function fill(target, values, heading = false) {
 const tr = target.insertRow();
 for (const value of values) {
  const cell=document.createElement(heading?"th":"td");
  if (heading) cell.scope="col";
  cell.textContent=value;
  tr.append(cell);
 }
}
function table(id, headings, rows) {
 const target=get(id);
 target.replaceChildren();
 fill(target.createTHead(),headings,true);
 const body=target.createTBody();
 rows.forEach(row=>fill(body,row));
}
function lookup(data,risk,growth) {
 const selected=data.rows.filter(r=>r.risk===risk && r.growth===growth);
 return new Map(selected.map(r=>[`${r.policy}/${r.year}`,r]));
}
function showSources(risk,growth) {
 const root=get("sources");
 root.replaceChildren();
 for(const policy of policyNames) {
  const tag=[risk==="COMPOUND"?"DF":"DFC",growth===0?"ZERO":"M05",policy].join("_");
  const p=document.createElement("p");
  const fresh=CANDIDATE.measured.includes(tag);
  const held=tag==="DF_M05_F"&&!fresh;
  for (const [label,href] of [
   [policy+" v7.0 "+(risk==="COMPOUND"?"正式複合・指定環境":"公開追加平穏・別Python環境"),refs.formal],
   ["v7.5候補 "+(held?"2038年度停止・通期保留":fresh?"今回の限定独立検算":"Business Workの既存完走値"),
    fresh?refs.new:refs.work]
  ]) {
   const a=document.createElement("a"); a.href=href; a.textContent=label; p.append(a,"　");
  }
  const detail=held ? "正式環境の従来解法の停止記録を保持。" :
   "候補の環境はPython 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。";
  p.append(detail); root.append(p);
 }
}
function seriesSum(values) {
 return values.every(Number.isFinite) ? values.reduce((s,v)=>s+v,0) : null;
}
function render() {
 const risk=get("risk").value, growth=Number(get("growth").value), edition=get("edition").value;
 const formal=lookup(FORMAL,risk,growth), candidate=lookup(CANDIDATE,risk,growth);
 const at=(data,policy,year,key)=>data.get(`${policy}/${year}`)?.[key];
 const value=(policy,year,key)=>edition==="delta" ?
   subtract(at(candidate,policy,year,key),at(formal,policy,year,key)) :
   at(edition==="v70"?formal:candidate,policy,year,key);
 const keys=selectors.map(select=>select.value);
 const plotted=policyNames.flatMap(policy=>years.map(year=>({policy,year,...Object.fromEntries(keys.map(key=>[key,value(policy,year,key)]))})));
 const count=edition==="v70"?formal.size:candidate.size;
 get("coverage").textContent=(edition==="v70"?"v7.0公開値":edition==="delta"?"同一条件の版間差（候補−v7.0）":"v7.5候補（未採用）")+" · 表示可能 "+count/29+" / 3ケース";
 keys.forEach((key,i)=>{
  const m=metrics[key], category={stock:"年度末残高",flow:"年度フロー",index:"指数",ratio:"比率"};
  get("definition"+(i+1)).textContent=[m.label,m.unit,m.price_basis,category[m.stock_flow]].join(" · ");
  chart(get("chart"+(i+1)),key,plotted);
 });
 table("totals",["施策","実質GDP","実質所得","政府債務","累計GDP対SQ差","累計所得対SQ差"],
  policyNames.map(policy=>[policy,...headline.map(key=>display(value(policy,2055,key))),...flows.map(key=>
   policy==="SQ"&&Number.isFinite(value("SQ",2055,key))?"基準":
   display(seriesSum(years.map(year=>subtract(value(policy,year,key),value("SQ",year,key))))))]));
 table("annual",["年度",...keys.flatMap(key=>policyNames.map(p=>metrics[key].label+" "+p))],
  years.map(year=>[year,...keys.flatMap(key=>policyNames.map(p=>display(value(p,year,key))))]));
 showSources(risk,growth);
}
render();
