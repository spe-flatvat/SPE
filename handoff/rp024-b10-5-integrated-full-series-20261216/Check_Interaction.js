/* Exercise the static application's event and rendering logic in a synthetic DOM.
 * This unit check does not measure layout or rasterize the chart. */
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");

class Element {
  constructor() {
    this.children = [];
    this.dataset = {};
    this.style = {setProperty(){}};
    this.events = {};
    this.value = "";
    this.textContent = "";
    this.clientWidth = 390;
    this.clientHeight = 270;
  }
  append(cell) {this.children.push(cell);}
  replaceChildren(...children) {this.children = children;}
  insertRow() {const row = new Element(); this.append(row); return row;}
  add(option) {if (!this.value) this.value = option.value;}
  addEventListener(type, handler) {this.events[type] = handler;}
}
class Option {
  constructor(label,value) {this.label = label; this.value = value;}
}
const root = process.argv[2];
const html = fs.readFileSync(path.join(root,"Comparison.html"),"utf8");
const els = Object.fromEntries(["version","route","risk","metric","own","common","chart",
  "chart-title","status","legend","recovery-summary","csv","annual"].map(id=>[id,new Element()]));
Object.assign(els.version,{value:"OFF"});
Object.assign(els.route,{value:"C_NEGATIVE_M05"});
Object.assign(els.risk,{value:"BACKGROUND"});
els.own.checked = els.common.checked = true;
els.annual.tHead = new Element();
els.annual.tBodies = [new Element()];
const chartFunctions = ["scale","fillText","beginPath","moveTo","lineTo","stroke","setLineDash"];
els.chart.getContext = ()=>Object.fromEntries(chartFunctions.map(name=>[name,()=>{}]));
const policies = ["SQ","F","N3"].map(value=>Object.assign(new Element(),{value,checked:true}));
const document = {
  getElementById:id=>els[id],
  createElement:()=>new Element(),
  querySelectorAll:selector=>selector==="select,input"?[...Object.values(els),...policies]:policies.filter(item=>item.checked),
};
const window = {devicePixelRatio:1,addEventListener(){}};
const context = vm.createContext({document,window,Option});
for(const match of html.matchAll(/<script(?: src="([^"]+)")?>([\s\S]*?)<\/script>/g)){
  const source = match[1]?fs.readFileSync(path.join(root,match[1]),"utf8"):match[2];
  vm.runInContext(source,context);
}

function select(id,value){
  els[id].value = value;
  els[id].events.change();
}

const fields = vm.runInContext("Object.keys(fields)",context);
const series = vm.runInContext("SPE",context);
let checks=0;
for(const [route,versions] of Object.entries(series)){
  select("route",route);
  els.own.checked=els.common.checked=false;
  for(const version of ["OFF","ON","B9"]){
    select("version",version);
    for(const risk of ["BACKGROUND","TAIWAN","NANKAI","COMPOUND"]){
      select("risk",risk);
      const data=versions[version].filter(row=>row[2]===risk);
      for(const [field,metric] of fields.entries()){
        select("metric",metric);
        const table=els.annual.tBodies[0].children;
        assert.equal(table.length,30);
        for(let i=0;i<table.length;i++){
          const row=table[i].children;
          for(const [j,policy] of policies.entries()){
            const expected=data.find(r=>r[3]===policy.value&&r[4]===2026+i)[6+field];
            if(expected===null) assert.equal(row[j+1].textContent,"N/A");
            else assert.equal(row[j+1].dataset.value,expected);
            checks++;
          }
        }
      }
    }
  }
}
select("route","A_NEGATIVE_M05");
select("version","B101");
assert.match(els.status.textContent,/未計算/);
select("version","ON");
els.own.checked=els.common.checked=true;
els.own.events.change();
assert.equal(els.legend.children.length,6);
policies.forEach(p=>{p.checked=false;});
policies[0].events.change();
assert.match(els.status.textContent,/表示施策/);
process.stdout.write(JSON.stringify({synthetic_dom_numeric_cells:checks,selectors:"PASS",baseline_switch:"PASS"}));
