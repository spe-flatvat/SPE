"use strict";
// Minimal host for the fixed computation base. Load release.js first; serve from the simulate/ directory itself.
const SPE = (() => {
  async function ready() {
    await navigator.serviceWorker.register("verified-runtime.js", {updateViaCache: "none"});
    await navigator.serviceWorker.ready;
    if (navigator.serviceWorker.controller) return;
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(Error("service worker timeout; reload the page")), 15000);
      navigator.serviceWorker.addEventListener("controllerchange", () => { clearTimeout(timer); resolve(); }, {once: true});
      if (navigator.serviceWorker.controller) { clearTimeout(timer); resolve(); }
    });
  }
  // Selectable cases and the formal values, both verified against the release.
  async function catalog() {
    const release = await SPERelease.open();
    const [cases, reference] = await Promise.all([
      SPERelease.json(release, "cases.json"), SPERelease.json(release, "reference.json")]);
    return {release, cases: cases.cases, reference: reference.cases};
  }
  // One run = one worker. cancel() stops it; the promise then stays unsettled.
  function run(caseId, releaseId, onProgress) {
    let worker, cancelled = false;
    const done = ready().then(() => new Promise((resolve, reject) => {
      if (cancelled) return;
      worker = new Worker("worker.js?release=" + releaseId);
      const end = () => worker.terminate();
      worker.onerror = event => { end(); reject(Error(event.message || "worker failed to start")); };
      worker.onmessage = ({data}) => {
        if (data.type === "progress") return onProgress?.(data.message);
        end();
        if (data.type === "error") return reject(Error(data.stage + ": " + data.message));
        const r = data.result;
        if (!r.complete) return reject(Error("STOP " + (r.stop || r.error || "incomplete output")));
        resolve(data);
      };
      worker.postMessage({type: "run", caseId, releaseId});
    }));
    return {done, cancel() { cancelled = true; worker?.terminate(); }};
  }
  return {catalog, run};
})();
