/* Execute the fixed viewer logic against a small DOM adapter and the delivered CSV. */
const fs = require("node:fs");
const vm = require("node:vm");
const root = process.argv[2];
const html = fs.readFileSync(root + "/Comparison_M24at.html", "utf8");
const js = html.match(/<script>([\s\S]*?)<\/script>/)[1];
class Element {
  value = "";
  textContent = "";
  set innerHTML(value) {
    this.html = value;
    const option = value.match(/<option value="([^"]+)">/);
    if (option) this.value = option[1];
  }
  get innerHTML() { return this.html; }
}
const names = ["g", "c", "d", "m1", "m2", "legend", "status", "s1", "s2", "t1", "t2",
               "annual1","annual2","x1", "x2", "def1", "def2", "tip1", "tip2"];
const nodes = Object.fromEntries(names.map(name => [name, new Element()]));
const vmContext = vm.createContext({document: {getElementById: name => nodes[name]}});
vm.runInContext(js, vmContext);
const data = vm.runInContext("D", vmContext);
const statuses = vm.runInContext("S.runs", vmContext);
const lines = fs.readFileSync(root + "/Public_Baseline_Annual.csv", "utf8").trimEnd().split(/\r?\n/);
const header = lines.shift().split(",");
let points = 0;
for (const line of lines) {
  const row = Object.fromEntries(line.split(",").map((item, i) => [header[i], item]));
  for (const {metric} of data.metrics) {
    const actual = data.runs[row.case].values[metric][Number(row.year) - 2026];
    const expected = row[metric] === "" ? null : Number(row[metric]);
    if (expected !== actual) throw new Error("Point mismatch " + row.case + "/" + row.year + "/" + metric);
    points++;
  }
}
const groups = new Set(Object.keys(statuses).map(key => key.split("_").slice(0, 3).join("_")));
const growth = {GM:"-0.005",G0:"0.0"};
const crises = {PZ:"NONE",CP:"COMPOUND",TW:"TAIWAN",NA:"NANKAI"};
let views = 0;
for (const group of groups) {
  const [g, c, d] = group.split("_");
  nodes.g.value = growth[g];
  nodes.c.value = crises[c];
  nodes.d.value = d;
  for (const gdp of ["real_gdp", "nominal_gdp"]) {
    nodes.m1.value = gdp;
    let before;
    for (const {metric} of data.metrics.filter(m => !["real_gdp", "nominal_gdp"].includes(m.metric))) {
      nodes.m2.value = metric;
      nodes.m2.onchange();
      const ids = Object.keys(statuses).filter(key => key.startsWith(group+"_") && statuses[key].state === "OK").sort();
      for (const panel of [nodes.s1, nodes.s2]) {
        const chartIds = [...panel.innerHTML.matchAll(/data-run="([^"]+)"/g)].map(x=>x[1]).sort();
        if (JSON.stringify(chartIds) !== JSON.stringify(ids)) throw new Error("Case substitution "+group);
      }
      if (before !== undefined && before !== nodes.s1.innerHTML) throw new Error("GDP changed with the second selector");
      before = nodes.s1.innerHTML;
      views++;
    }
  }
}
nodes.g.value = "-0.005";
nodes.c.value = "NONE";
nodes.d.value = "P";
nodes.m1.value = "real_gdp";
nodes.m2.value = "government_debt";
nodes.m1.onchange();
const other = nodes.s2.innerHTML;
nodes.m1.value = "nominal_gdp";
nodes.m1.onchange();
if (other !== nodes.s2.innerHTML) throw new Error("The second chart changed with GDP");
if (!/@media\(max-width:800px\).*grid-template-columns:1fr/.test(html)) throw new Error("Missing mobile layout");
if (/<script\s+src=|<link[^>]*href=|\bfetch\(/.test(html)) throw new Error("Requires external resources");
console.log(JSON.stringify({points,views,groups:groups.size,caseSubstitutions:0,independentControls:true,
                            offlineDependencies:0,mobileRule:"CSS @media max-width 800px",
                            browser:"Node VM with DOM adapter; actual browser pending"},null,2));
