"use strict";
importScripts("release.js");

const scope = new URL(self.registration.scope);
const prefix = scope.pathname + "runtime/";
const locks = new Map();
const releases = new Map();
const pending = new Map();
const types = {js: "application/javascript", wasm: "application/wasm", json: "application/json"};

self.addEventListener("install", event => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", event => {
  const request = new URL(event.request.url);
  if (request.origin !== scope.origin) return;
  if (request.pathname.startsWith(prefix)) {
    event.respondWith(serve(request.pathname.slice(prefix.length)));
  } else if (request.pathname.startsWith(scope.pathname + "inputs/")) {
    event.respondWith(serveInput(request, event.request.method));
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

async function serveInput(request, method) {
  try {
    const path = request.pathname.slice(scope.pathname.length);
    const match = /^inputs\/([a-f0-9]{2})\/([a-f0-9]{64})$/.exec(path);
    const id = request.searchParams.get("release");
    if (!match || match[1] !== match[2].slice(0, 2) || !/^[a-f0-9]{64}$/.test(id)) {
      throw Error("versioned input path required");
    }
    if (!releases.has(id)) {
      const task = SPERelease.open(id);
      releases.set(id, task);
      task.catch(() => releases.delete(id));
    }
    const release = await releases.get(id);
    const digest = match[2];
    const bytes = release.inputPayloads[digest];
    if (!Number.isSafeInteger(bytes) || bytes < 0) throw Error("input missing from delivery " + digest);
    const headers = {"Content-Length": String(bytes), "Content-Type": "application/octet-stream",
                     "Cache-Control": "no-store"};
    if (method === "HEAD") return new Response(null, {headers});
    if (method !== "GET") return new Response(null, {status: 405});
    const response = await fetch(new URL(path, scope), {
      cache: "no-cache", signal: AbortSignal.timeout(120000)
    });
    if (!response.ok) throw Error("input HTTP " + response.status);
    const body = await response.arrayBuffer();
    if (!await check(body, {bytes, sha256: digest})) throw Error("input size or SHA-256 mismatch");
    return new Response(body, {headers});
  } catch (error) {
    return new Response("Verified input unavailable: " + error.message, {status: 502});
  }
}
