"use strict";
importScripts("release.js");
const url = name => new URL(name, self.location.href).href;
let stage = "配信台帳の検証";
function progress(message) { postMessage({type: "progress", message}); }
function phase(message) { stage = message; progress(message); }
function safeName(name) {
  return typeof name === "string" && !name.startsWith("/") &&
    name.split("/").every(part => part && part !== "." && part !== "..");
}
const sourceUrl = (key, derived) =>
  url((Object.hasOwn(derived, key) ? "derived/" : "sources/") + key.slice("git-blobs/".length));

async function download(release, key, entry, derived) {
  const response = await fetch(sourceUrl(key, derived) + "?release=" + release.id,
    {cache: "no-cache", signal: AbortSignal.timeout(180000)});
  if (!response.ok) throw Error("固定入力を取得できません HTTP " + response.status + " " + key);
  const bytes = await response.arrayBuffer();
  if (bytes.byteLength !== entry.bytes || await SPERelease.digest(bytes) !== entry.sha256) {
    throw Error("固定入力の版または内容が一致しません " + key);
  }
  return new Uint8Array(bytes);
}

self.onmessage = async function ({data}) {
  if (data.type !== "run") return;
  const started = performance.now(), phases = {}, memory = {}, log = [], fetched = [];
  let py;
  function sample(label) {
    const bytes = py?._module?.HEAPU8?.buffer?.byteLength;
    memory[label] = Number.isFinite(bytes) ? bytes : null;
  }
  try {
    const release = await SPERelease.open(data.releaseId);
    const listed = (await SPERelease.json(release, "cases.json")).cases.find(c => c.id === data.caseId);
    if (!listed) throw Error("この公開版の対象外の条件です");
    const [ledger, derivedRaw, layout, launch, packages, adapter] = await Promise.all([
      SPERelease.read(release, "public-assets.json"), SPERelease.json(release, "derived.json"),
      SPERelease.json(release, "layout.json"), SPERelease.json(release, listed.spec),
      SPERelease.json(release, "packages.json"), SPERelease.read(release, "Browser.py")
    ]);
    const contract = JSON.parse(new TextDecoder().decode(ledger));
    const derived = derivedRaw.files;
    if (contract.engine !== release.engine || derivedRaw.engine !== release.engine ||
        layout.engine !== release.engine) throw Error("エンジンと配信台帳の固定版が一致しません");
    if (launch.env.SPE_NATIVE_TAX_POLICY !== listed.policy || launch.env.SPE_AC_GROWTH !== listed.growth ||
        launch.env.SPE_AC_ROUTE !== "C_NEGATIVE_M05" || launch.env.SPE_RISK_CASE !== "COMPOUND" ||
        launch.env.SPE_SS_PREMIUM_REVISION !== "R100") throw Error("実行設定が選択した条件と一致しません");

    const names = Object.keys(contract.files);
    if (!names.length || !names.every(n => n.startsWith("git-blobs/") && safeName(n)) ||
        !Object.keys(derived).every(n => Object.hasOwn(contract.files, n))) throw Error("配信台帳の形式が不正です");
    phase("固定入力を取得・検証中 0/" + names.length);
    const fetchStart = performance.now();
    const contents = new Map();
    let next = 0, failed;
    await Promise.all(Array.from({length: 6}, async () => {
      while (next < names.length && !failed) {
        const key = names[next++];
        try {
          contents.set(key, await download(release, key, contract.files[key], derived));
          fetched.push({key, bytes: contract.files[key].bytes, sha256: contract.files[key].sha256,
            from: Object.hasOwn(derived, key) ? "derived" : "sources"});
          if (contents.size % 25 === 0 || contents.size === names.length) {
            phase("固定入力を取得・検証中 " + contents.size + "/" + names.length);
          }
        } catch (error) { failed ||= error; }
      }
    }));
    if (failed) throw failed;
    phases.inputs_ms = performance.now() - fetchStart;

    const runtime = "runtime/" + release.files["runtime-lock.json"].sha256 + "/";
    phase("固定Python実行環境を取得・検証し初期化中");
    const bootStart = performance.now();
    importScripts(url(runtime + "pyodide.js"));
    py = await loadPyodide({indexURL: url(runtime),
      stdout: line => { log.push(line); sample("latest_stdout"); progress(line); },
      stderr: line => { log.push(line); }});
    await py.loadPackage(packages.locked);
    for (const wheel of packages.pure) {
      const response = await fetch(url(runtime + wheel), {signal: AbortSignal.timeout(130000)});
      if (!response.ok) throw Error(wheel + " HTTP " + response.status);
      py.FS.writeFile("/tmp/" + wheel, new Uint8Array(await response.arrayBuffer()));
      py.globals.set("wheel_name", wheel);
      py.runPython("import site, zipfile\nwith zipfile.ZipFile('/tmp/'+wheel_name) as z: z.extractall(site.getsitepackages()[0])");
      py.FS.unlink("/tmp/" + wheel);
    }
    phases.bootstrap_ms = performance.now() - bootStart;
    sample("after_packages");

    phase("固定入力を配置中");
    const placeStart = performance.now();
    const made = new Set();
    function write(path, bytes) {
      const dir = path.slice(0, path.lastIndexOf("/"));
      if (!made.has(dir)) { py.FS.mkdirTree(dir); made.add(dir); }
      py.FS.writeFile(path, bytes);
    }
    for (const [name, bytes] of contents) write("/spe/" + name, bytes);
    for (const [from, to] of layout.copies) {
      if (!safeName(to.replace(/\/$/, ""))) throw Error("配置規則が不正です " + to);
      const matched = from.endsWith("/") ? names.filter(n => n.startsWith(from)) : names.filter(n => n === from);
      if (!matched.length) throw Error("配置元が配信台帳にありません " + from);
      for (const name of matched) write("/spe/" + (from.endsWith("/") ? to + name.slice(from.length) : to), contents.get(name));
    }
    for (const [name, target] of layout.links) py.FS.symlink(target, "/spe/" + name);
    write("/spe/public-assets.json", new Uint8Array(ledger));
    self.spePublicManifestDigest = release.files["public-assets.json"].sha256;
    write("/spe/Browser.py", new Uint8Array(adapter));
    write("/spe/launch.json", new TextEncoder().encode(JSON.stringify(launch)));
    contents.clear();
    phases.placement_ms = performance.now() - placeStart;
    sample("before_computation");

    const calculationStart = performance.now();
    phase("30年の年次計算を実行中（数分かかります）");
    const raw = py.runPython("import sys, json\nsys.dont_write_bytecode=True\nsys.path.insert(0,'/spe')\nfrom Browser import run\njson.dumps(run(),allow_nan=False)");
    phases.computation_ms = performance.now() - calculationStart;
    sample("after_computation");

    phase("年次結果を取り出し中");
    const result = JSON.parse(raw);
    const files = {};
    for (const name of result.files) files[name] = py.FS.readFile("/spe/" + name);
    postMessage({type: "result", caseId: listed.id, engine: release.engine, release: release.id, launch,
      result, files, fetched, phases, memory, log, worker_total_ms: performance.now() - started},
      Object.values(files).map(bytes => bytes.buffer));
  } catch (error) {
    const message = error instanceof Error ? String(error) : "固定資産の取得または検証に失敗しました";
    postMessage({type: "error", stage, message, phases, memory, log, fetched});
  }
};
