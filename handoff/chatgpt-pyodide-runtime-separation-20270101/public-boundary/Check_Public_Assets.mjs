import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import {openPublicAssets} from "./PublicAssets.mjs";

const url = process.argv[2];
const digest = createHash("sha256").update(
  await readFile(new URL("./Public_Assets.json", import.meta.url))).digest("hex");
const assets = await openPublicAssets(url, digest);
for (const id of ["model.common-base", "model.sq-export-path"]) {
  assert.ok((await assets.read(id)).byteLength > 0);
}
await assert.rejects(assets.read("legacy/workspace"), /Unknown public asset/);
await assert.rejects(openPublicAssets(url, "0".repeat(64)), /integrity/);

const realFetch = globalThis.fetch;
try {
  globalThis.fetch = (input, ...args) => {
    if (String(input).endsWith("/assets/common-base.csv")) {
      return Promise.resolve(new Response("tampered"));
    }
    return realFetch(input, ...args);
  };
  await assert.rejects(assets.read("model.common-base"), /integrity/);
} finally {
  globalThis.fetch = realFetch;
}
console.log("PASS: 2 official assets via HTTP; unknown ID, wrong manifest pin and tampered asset rejected");
