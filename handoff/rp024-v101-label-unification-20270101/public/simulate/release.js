"use strict";

const SPERelease = (() => {
  async function digest(bytes) {
    const hash = await crypto.subtle.digest("SHA-256", bytes);
    return [...new Uint8Array(hash)].map(byte => byte.toString(16).padStart(2, "0")).join("");
  }

  async function bytes(path) {
    const response = await fetch(path, {cache: "no-cache", signal: AbortSignal.timeout(30000)});
    if (!response.ok) throw Error(path + " HTTP " + response.status);
    return response.arrayBuffer();
  }

  const decode = data => JSON.parse(new TextDecoder().decode(data));

  async function open(expected) {
    const data = await bytes("release.json");
    const id = await digest(data);
    const manifest = decode(data);
    if (manifest.schema !== 1 || (expected && expected !== id)) {
      throw Error("配信版が一致しません。ページを再読込してください。");
    }
    return {...manifest, id};
  }

  async function read(release, path) {
    const entry = release.files[path];
    if (!entry) throw Error("配信台帳にありません " + path);
    const data = await bytes(path);
    if (data.byteLength !== entry.bytes || await digest(data) !== entry.sha256) {
      throw Error("配信資産の版または内容が一致しません " + path);
    }
    return data;
  }

  return {digest, open, read, json: async (release, path) => decode(await read(release, path))};
})();
