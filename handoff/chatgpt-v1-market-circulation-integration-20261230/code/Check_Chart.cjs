const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const html = readFileSync(process.argv[2], "utf8");
const script = html.match(/<script>([\s\S]+)<\/script>/)[1];
const nodes = new Map();
let segments = 0;
function createElement() {
  return {value: "", style: {}, clientWidth: 720, clientHeight: 420,
    add(option) { if (!this.value) this.value = option.value; },
    replaceChildren() {},
    getContext() {
      return new Proxy({}, {get: (_, key) => () => { if (key === "lineTo") segments++; }});
    }};
}
function byId(id) {
  if (!nodes.has(id)) nodes.set(id, createElement());
  return nodes.get(id);
}
byId("policy").value = "SQ";
byId("end").value = "2075";
byId("year").value = "2055";
runInNewContext(script, {
  document: {getElementById: byId, createElement},
  Option: function(label, value) { this.value = value; },
  window: {addEventListener() {}}, devicePixelRatio: 1,
});
assert(segments > 50);
for (const policy of ["SQ", "F", "N3"]) {
  byId("policy").value = policy;
  byId("metric").value = "real_firm_formation";
  byId("year").value = "2055";
  byId("year").oninput();
  assert.match(byId("sample").textContent, /2055年.*正式V1.*先行Work SAFE.*先行Claude.*今回統合50年.*今回統合30年/);
  byId("year").value = "2075";
  byId("year").oninput();
  assert.match(byId("sample").textContent, /2075年.*旧V1研究延長.*先行Claude.*今回統合50年.*資金化制約のみ.*外貨資産条件のみ/);
}
console.log("Chart JS, DOM controls and all three policies verified.");
