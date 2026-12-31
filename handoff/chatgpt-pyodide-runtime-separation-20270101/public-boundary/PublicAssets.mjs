const engine = "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74";
const sha = /^[a-f0-9]{64}$/;
const publicPath = /^(assets|runtime)\/[A-Za-z0-9_.-]+$/;

async function checked(url, expected) {
  const response = await fetch(url, {credentials: "omit", redirect: "error"});
  if (!response.ok) throw new Error("Public asset unavailable");
  const bytes = await response.arrayBuffer();
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    value => value.toString(16).padStart(2, "0")).join("");
  if (digest !== expected.sha256 ||
      (expected.bytes !== undefined && bytes.byteLength !== expected.bytes)) {
    throw new Error("Public asset integrity check failed");
  }
  return bytes;
}

export async function openPublicAssets(manifestURL, expectedDigest) {
  if (!sha.test(expectedDigest)) throw new Error("A fixed manifest digest is required");
  const url = new URL(manifestURL);
  const raw = await checked(url, {sha256: expectedDigest});
  const manifest = JSON.parse(new TextDecoder().decode(raw));
  if (manifest.schema !== 1 || manifest.engine !== engine) throw new Error("Wrong public release");
  const seen = new Set();
  for (const [id, e] of Object.entries(manifest.assets)) {
    const isModel = id.startsWith("model.") && e.path.startsWith("assets/") &&
      e.source.startsWith(`https://github.com/spe-flatvat/SPE/blob/${engine}/engine/m24_v7_candidate/inputs/`);
    const filename = e.path.slice(8);
    const wheel = /^https:\/\/files\.pythonhosted\.org\/packages\/[a-f0-9]{2}\/[a-f0-9]{2}\/[a-f0-9]{60}\/(openpyxl-3\.1\.5|et_xmlfile-2\.0\.0)-py[23](\.py[23])?-none-any\.whl$/;
    const isRuntime = id.startsWith("pyodide.") && e.path.startsWith("runtime/") &&
      (e.source === "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/" + filename ||
       (wheel.test(e.source) && e.source.endsWith("/" + filename)));
    if ((!isModel && !isRuntime) || !publicPath.test(e.path) ||
        e.path.endsWith("/.") || e.path.endsWith("/..") || seen.has(e.path) ||
        !sha.test(e.sha256) || !Number.isSafeInteger(e.bytes) || e.bytes < 0) {
      throw new Error("Invalid public asset descriptor");
    }
    seen.add(e.path);
  }
  return {
    async read(id) {
      if (!Object.hasOwn(manifest.assets, id)) throw new Error("Unknown public asset ID");
      const e = manifest.assets[id];
      return checked(id.startsWith("pyodide.") ? e.source : new URL(e.path, url), e);
    },
  };
}
