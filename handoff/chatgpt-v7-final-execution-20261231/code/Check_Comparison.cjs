const {readFileSync} = require("node:fs");
const assert = require("node:assert/strict");
const vm = require("node:vm");

class Element {
  constructor() { this.children = []; this.options = []; this.attrs = {}; this.listeners = {}; this.value = ""; }
  add(option) { this.options.push(option); }
  addEventListener(name, handler) { this.listeners[name] = handler; }
  append(child) { this.children.push(child); }
  insertRow() { const row = new Element(); this.append(row); return row; }
  insertCell() { const cell = new Element(); this.append(cell); return cell; }
  setAttribute(name, value) { this.attrs[name] = value; }
  replaceChildren() { this.children = []; }
}

const directory = process.argv[2];
const html = readFileSync(directory + "/Comparison.html", "utf8");
const [, payload, script] = html.match(/<script id="payload" type="application\/json">([\s\S]*?)<\/script>\s*<script>([\s\S]*?)<\/script>/);
const data = JSON.parse(payload);
assert.deepEqual(data, JSON.parse(readFileSync(directory + "/data/Comparison.json","utf8")));
const nodes = Object.fromEntries(["payload","growth","metric1","metric2","coverage","chart1","chart2","ranking"].map(key => [key,new Element()]));
nodes.payload.textContent = payload;
nodes.growth.options = [{value:"0"},{value:"-0.005"}];
const document = {
    getElementById: key => nodes[key],
    createElementNS: (_,tag) => Object.assign(new Element(), {tag}),
};
vm.runInNewContext(script,{document,Option: function (label,value) {this.label=label; this.value=value;}});
assert.equal(nodes.growth.value,"0");
assert.equal(nodes.metric1.value,"nominal_gdp");
assert.equal(nodes.metric2.value,"household_income");
assert.equal(nodes.ranking.children.length,3);
for (const growth of [0,-0.005]) {
    nodes.growth.value = String(growth);
    nodes.growth.listeners.change();
    const cases = data.cases.filter(c => c.growth === growth && c.available);
    assert.equal(nodes.chart1.children.filter(n => n.tag === "path").length,cases.length);
    assert.equal(nodes.chart2.children.filter(n => n.tag === "path").length,cases.length);
    assert.equal(cases.length,3);
}
nodes.metric2.value = "real_gdp_per_person_yen";
nodes.metric2.listeners.change();
assert.match(nodes.chart2.attrs["aria-label"],/一人当たり/);
const rp = vm.runInNewContext(readFileSync(directory+"/data/comparison-data.js","utf8")+"\nJSON.stringify({D,S})");
const {D,S} = JSON.parse(rp);
for (const test of data.cases) {
    const key = (test.growth === 0 ? "G0" : "GM")+"_CP_FINAL50_"+test.policy;
    assert.equal(S.runs[key].state,test.available ? "OK" : "FAILED");
    if (test.available) {
        const rows=data.annual.filter(r=>r.growth===test.growth && r.policy===test.policy);
        assert.deepEqual(D.runs[key].values.nominal_gdp,rows.map(r=>r.nominal_gdp));
        assert.deepEqual(D.runs[key].values.household_accrual_income,rows.map(r=>r.household_income));
    }
}
console.log("PASS: payload, 0% default, growth switch, both metrics, all cases, legacy mapping");
