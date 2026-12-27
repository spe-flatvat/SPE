const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync(process.argv[2], "utf8");
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
class Element {
  value = "";
  textContent = "";
  set innerHTML(text) {
    this.html = text;
    const first = text.match(/<option value="([^"]+)">/);
    if (first) this.value = first[1];
  }
  get innerHTML() {
    return this.html;
  }
}
const elements = Object.fromEntries(
  ["g", "c", "d", "m", "legend", "s", "t", "def", "tip"].map(name => [name, new Element()])
);
vm.runInNewContext(script, {document: {getElementById: name => elements[name]}});
const result = {};
for (const condition of ["P", "PS4"]) {
  elements.d.value = condition;
  for (const metric of ["real_gdp", "household_accrual_income", "household_consumption_cash_income"]) {
    elements.m.value = metric;
    elements.m.onchange();
    result[condition + "/" + metric] = {
      table: elements.t.innerHTML, legend: elements.legend.innerHTML, definition: elements.def.textContent
    };
  }
}
console.log(JSON.stringify(result, null, 2));
