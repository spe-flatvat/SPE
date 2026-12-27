"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const kit = process.argv[2];
const read = name => JSON.parse(fs.readFileSync(path.join(kit, name)));
const experiment = vm.runInNewContext(fs.readFileSync(path.join(__dirname, "experiment.js"), "utf8") + "\nExperiment");
const catalog = read("cases.json");
for (const item of catalog.cases) {
  const spec = read("specs/" + item.id + ".json");
  assert.equal(experiment.apply(item, spec).launch, spec);
  assert.equal(experiment.apply(item, spec).altered, false);
  if (item.policy === "F") {
    assert.equal(experiment.apply(item, spec, {fRelief: "T30"}).launch.env.SPE_F_PREMIUM_RELIEF, "T30");
    assert.equal(spec.env.SPE_F_PREMIUM_RELIEF, "T40");
  } else {
    assert.throws(() => experiment.apply(item, spec, {fRelief: "T30"}));
  }
  if (item.policy === "N3") {
    for (const mode of ["DIRECT20", "STAT_RATIO"]) {
      assert.equal(experiment.apply(item, spec, {n3Corporate: mode}).launch.env.SPE_N3_CORP_RATE, mode);
    }
    assert.equal(spec.env.SPE_N3_CORP_RATE, undefined);
  } else {
    assert.throws(() => experiment.apply(item, spec, {n3Corporate: "DIRECT20"}));
  }
  assert.equal(experiment.apply(item, spec, {growth: "0.01"}).launch.env.SPE_AC_GROWTH, "0.00010");
  if (["TAIWAN", "NANKAI", "COMPOUND"].includes(item.risk)) {
    assert.equal(experiment.apply(item, spec, {share: "75"}).launch.env.SPE_RISK_PUBLIC_SHARE, "0.75");
  } else {
    assert.throws(() => experiment.apply(item, spec, {share: "75"}));
  }
}
console.log(`PASS ${catalog.cases.length} fixed cases: defaults, route guards, restoration and effective overrides`);
