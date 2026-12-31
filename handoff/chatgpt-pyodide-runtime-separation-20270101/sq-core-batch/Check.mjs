import assert from "node:assert/strict";
const realFetch = fetch;
globalThis.fetch = (url,opts) =>
  realFetch(new URL(new URL(url).pathname.replace(/^.*\/(Core_Assets\.json|core\/[^/]+)$/,"/$1"),process.argv[2]),opts);
const {stageCore} = await import("./StageCore.mjs");
const written = new Map();
const fs = {mkdirTree(){},writeFile(name,data){written.set(name,data);}};
assert.equal(await stageCore(fs),143);
assert.equal(written.size,143);
assert.ok(written.has("/spe/stages/bank_cb/RunSelected.py"));
written.clear();
const valid = fetch;
globalThis.fetch = (url,opts) => String(url).endsWith("/RunSelected.py")
  ? Promise.resolve(new Response("tampered")) : valid(url,opts);
await assert.rejects(stageCore(fs),/integrity/);
assert.equal(written.size,0);
console.log("PASS 143 official runtime files staged; corrupt entry blocks all writes");
