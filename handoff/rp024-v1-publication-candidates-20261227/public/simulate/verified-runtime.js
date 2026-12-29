"use strict";

const scope = new URL(self.registration.scope);
self.addEventListener("install", event => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", event => {
  const request = new URL(event.request.url);
  const prefix = scope.pathname + "runtime/";
  if (request.origin !== scope.origin || !request.pathname.startsWith(prefix)) return;
  event.respondWith(verified(request.pathname.slice(prefix.length)));
});

let lock;
async function verified(name) {
  try {
    lock ??= fetch(new URL("runtime-lock.json", scope)).then(response => {
      if (!response.ok) throw Error("runtime lock HTTP " + response.status);
      return response.json();
    });
    const entry = Object.hasOwn(await lock, name) && (await lock)[name];
    if (!entry) throw Error("unlisted runtime asset: " + name);
    const response = await fetch(entry.url, {mode: "cors", credentials: "omit", signal: AbortSignal.timeout(120000)});
    if (!response.ok) throw Error("upstream HTTP " + response.status);
    const bytes = await response.arrayBuffer();
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
      byte => byte.toString(16).padStart(2, "0")).join("");
    if (bytes.byteLength !== entry.bytes || digest !== entry.sha256) throw Error("size or SHA-256 mismatch");
    const type = name.endsWith(".js") ? "application/javascript" :
      name.endsWith(".wasm") ? "application/wasm" :
      name.endsWith(".json") ? "application/json" : "application/octet-stream";
    return new Response(bytes, {headers: {"Content-Type": type, "Cache-Control": "no-store"}});
  } catch (error) {
    return new Response("Verified runtime unavailable: " + error.message, {status: 502});
  }
}
