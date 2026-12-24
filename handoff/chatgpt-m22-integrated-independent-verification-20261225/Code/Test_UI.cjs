const fs=require("node:fs");
const vm=require("node:vm");
const assert=require("node:assert/strict");

const html=fs.readFileSync(process.argv[2],"utf8");
assert(!/<script[^>]+src=|<link[^>]+href=|fetch\(|XMLHttpRequest|WebSocket/i.test(html));
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
function element(name,width){
  return {
    textContent:"", children:[], handlers:{}, value:"", style:{}, dataset:{}, clientWidth:width, clientHeight:245,
    append(...items){this.children.push(...items); if(name==="metric"&&!this.value)this.value=items[0].value;},
    replaceChildren(){this.children=[];},
    addEventListener(k,f){this.handlers[k]=f;},
    createTHead(){return this.appendNew("head");},createTBody(){return this.appendNew("body");},
    insertRow(){return this.appendNew("row");},insertCell(){return this.appendNew("cell");},
    appendNew(kind){const e=element(kind,width);this.append(e);return e;},
    getContext(){ return new Proxy({}, {get:()=>()=>{}});}
  };
}
for(const width of [360,1000]){
  const ids=Object.fromEntries(["metric","version","cases","diagnostics","unit","status","legend","annual","chart"].map(id=>[id,element(id,width)]));
  const ctx={document:{getElementById:id=>ids[id],createElement:name=>element(name,width),
    createTextNode:String},window:{devicePixelRatio:1,addEventListener(){}},Intl};
  vm.createContext(ctx);vm.runInContext(script,ctx);
  const data=vm.runInContext("DATA",ctx);
  assert(data.cases.length>=2);
  const format=n=>Number.isFinite(n)?new Intl.NumberFormat("ja-JP",{maximumFractionDigits:6}).format(n):"—";
  const boxes=[...ids.cases.children,...ids.diagnostics.children];
  const checked=()=>boxes.map(c=>c.children[0]).flatMap((box,i)=>box.checked?[data.cases[i]]:[]);
  function compareTable(){
    const series=checked(), table=ids.annual.children[1].children, metric=ids.metric.value;
    for(const row of table){
      const year=row.children[0].textContent;
      for(let k=0;k<series.length;k++)assert.equal(row.children[k+1].textContent,
          format(series[k].annual.find(r=>r.year===year)?.[metric]));
    }
  }
  assert.equal(checked().length,data.cases.filter(c=>!c.diagnostic).length);compareTable();
  for(const c of boxes)c.children[0].checked=true;
  ids.cases.children[0].children[0].handlers.change();
  for(const option of ids.metric.children){ids.metric.value=option.value;ids.metric.handlers.change();compareTable();}
  for(const c of data.cases.filter(c=>c.stop))assert(ids.status.textContent.includes(c.stop+"年限定STOP"));
  assert.equal(ids.chart.width,width);
  // Exercise an explicitly missing year in a transient test-only copy of the displayed data.
  const m=ids.metric.value;
  const testCase=data.cases[1];
  if(testCase.annual.length>2){
    testCase.annual[1][m]=null;
    testCase.stop=testCase.last+1;
    ids.metric.handlers.change();
    compareTable();
    assert(ids.status.textContent.includes(testCase.stop+"年限定STOP"));
  }
}
console.log("Offline UI logic passes: two widths, multi-selection, all metrics, annual values and STOP messaging.");
