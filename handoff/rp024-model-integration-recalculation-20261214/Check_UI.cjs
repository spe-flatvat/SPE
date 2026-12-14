const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const root=process.argv[2];
const html=fs.readFileSync(root+"/index.html","utf8");
const parsed=JSON.parse(fs.readFileSync(root+"/data.json","utf8"));
assert(html.includes('name="viewport"'));
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)];
assert.deepEqual(JSON.parse(scripts[0][1]),parsed);
assert.equal(parsed.rows.length,1080);
assert.equal(new Set(parsed.rows.map(r=>r.slice(0,5).join("|"))).size,1080);
class Element{
 constructor(){this.children=[];this.style={setProperty(){}};this.clientWidth=320;this.clientHeight=290;}
 append(...items){this.children.push(...items);}
 replaceChildren(...items){this.children=items;}
 addEventListener(_,fn){this.change=fn;}
 add(item){this.children.push(item);if(!this.value)this.value=item.value;}
 insertRow(){const child=new Element();this.append(child);return child;}
}
const ids=Object.fromEntries(["fixed-data","chart","route","risk","metric","status","legend","annual","chart-title",
 "policy-source","model-source","version"].map(id=>[id,new Element()]));
ids["fixed-data"].textContent=scripts[0][1];
ids.route.value="C|NEGATIVE_M05";ids.risk.value="BACKGROUND";
ids.annual.tHead=new Element();ids.annual.tBodies=[new Element()];
ids.chart.getContext=()=>new Proxy({}, {get:()=>()=>{}});
const inputs=["SQ","F","N3"].map(value=>Object.assign(new Element(),{value,checked:true}));
const doc={getElementById:id=>ids[id],createElement:()=>new Element(),
 querySelectorAll:q=>q.includes(":checked")?inputs.filter(x=>x.checked):[ids.route,ids.risk,ids.metric,...inputs]};
const context={document:doc,window:{devicePixelRatio:1,addEventListener(){}},Option:function(text,value){this.text=text;this.value=value;}};
vm.runInNewContext(scripts[1][1],context);
for(const route of new Set(parsed.rows.map(r=>r.slice(0,2).join("|"))))
 for(const risk of new Set(parsed.rows.map(r=>r[2])))
  for(const metric of Object.keys(parsed.metrics)){
   ids.route.value=route;ids.risk.value=risk;ids.metric.value=metric;ids.metric.change();
   assert.equal(ids.annual.tBodies[0].children.length,30);
   assert.equal(ids.annual.tHead.children[0].children.length,4);
  }
ids.route.value="A|NEGATIVE_M05";ids.risk.value="COMPOUND";ids.risk.change();
assert.match(ids.status.textContent,/未収束/);
inputs[1].checked=false;inputs[1].change();
assert.equal(ids.annual.tHead.children[0].children.length,3);
assert(!ids.status.textContent.includes("施策 F"));
for(const i of inputs)i.checked=false;
inputs[0].change();
assert.equal(ids.annual.tBodies[0].children.length,0);
assert.match(ids.status.textContent,/選んでください/);
console.log("PASS: embedded JSON equality; 1080 unique keys; all condition/risk/metric switches, policy selection and warning; simulated 320px canvas.");
