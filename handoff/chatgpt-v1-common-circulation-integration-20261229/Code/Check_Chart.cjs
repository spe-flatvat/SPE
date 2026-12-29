const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const assert = require("node:assert/strict");
const html = readFileSync(process.argv[2], "utf8");
const script = html.match(/<script>([\s\S]+)<\/script>/)[1];
const nodes = new Map();
let segments = 0;
function createElement() {
  return { value: "", style: {}, clientWidth: 720, clientHeight: 420,
    add(option) { if (!this.value) this.value=option.value; },
    replaceChildren() {}, getContext() { return new Proxy({}, {get: (_, key) => () => {
      if (key==="lineTo") segments++;
    }}); } };
}
function byId(id) {
  if (!nodes.has(id)) nodes.set(id,createElement());
  return nodes.get(id);
}
byId("policy").value="N3";
byId("end").value="2075";
byId("year").value="2055";
const document={getElementById:byId,createElement};
runInNewContext(script,{document,Option: function(label,value){this.value=value},window:{addEventListener() {}},devicePixelRatio:1});
byId("metric").value="real_firm_formation";
byId("metric").oninput();
assert(segments>50);
assert.match(byId("sample").textContent,/2055年.*正式V1 0.*統合30年 41.2/);
byId("year").value="2075";
byId("year").oninput();
assert.match(byId("sample").textContent,/2075年.*Claude V1延長 0/);
console.log("Chart script, policy/indicator/year selection and plotted segments verified with Node DOM harness");
