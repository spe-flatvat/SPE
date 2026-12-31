"use strict";
importScripts("release.js");

const scope = new URL(self.registration.scope);
const prefix = scope.pathname + "runtime/";
const locks = new Map();
const pending = new Map();
const types = {js: "application/javascript", wasm: "application/wasm", json: "application/json"};

self.addEventListener("install", event => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", event => {
  const request = new URL(event.request.url);
  if (request.origin !== scope.origin) return;
  if (request.pathname.startsWith(prefix)) {
    event.respondWith(serve(request.pathname.slice(prefix.length)));
  }
});

async function getLock(id) {
  if (!locks.has(id)) {
    const task = (async () => {
      const release = await SPERelease.open();
      if (release.files["runtime-lock.json"].sha256 !== id) throw Error("runtime lock mismatch");
      return SPERelease.json(release, "runtime-lock.json");
    })();
    locks.set(id, task);
    task.catch(() => locks.delete(id));
  }
  return locks.get(id);
}

async function check(bytes, entry) {
  return bytes.byteLength === entry.bytes && await SPERelease.digest(bytes) === entry.sha256;
}

async function verifiedBytes(entry) {
  const key = new URL(".verified-runtime/" + entry.sha256, scope).href;
  let cache;
  try {
    cache = await caches.open("spe-runtime-v1:" + scope.href);
    const cached = await cache.match(key);
    if (cached) {
      const bytes = await cached.arrayBuffer();
      if (await check(bytes, entry)) return bytes;
      await cache.delete(key);
    }
  } catch {
    cache = undefined;
  }

  const response = await fetch(entry.url, {
    mode: "cors", credentials: "omit", signal: AbortSignal.timeout(120000)
  });
  if (!response.ok) throw Error("upstream HTTP " + response.status);
  const bytes = await response.arrayBuffer();
  if (!await check(bytes, entry)) throw Error("size or SHA-256 mismatch");
  if (cache) {
    try { await cache.put(key, new Response(bytes)); } catch { /* Cache is optional. */ }
  }
  return bytes;
}

async function serve(path) {
  try {
    const match = /^([a-f0-9]{64})\/([\w.+-]+)$/.exec(path);
    if (!match) throw Error("versioned runtime path required");
    const [, id, name] = match;
    const lock = await getLock(id);
    const entry = Object.hasOwn(lock, name) && lock[name];
    if (!entry) throw Error("unlisted runtime asset " + name);
    const key = entry.sha256 + ":" + entry.bytes;
    if (!pending.has(key)) {
      pending.set(key, verifiedBytes(entry).finally(() => pending.delete(key)));
    }
    return new Response(await pending.get(key), {headers: {
      "Content-Type": types[name.split(".").at(-1)] || "application/octet-stream",
      "Cache-Control": "no-store"
    }});
  } catch (error) {
    return new Response("Verified runtime unavailable: " + error.message, {status: 502});
  }
}
