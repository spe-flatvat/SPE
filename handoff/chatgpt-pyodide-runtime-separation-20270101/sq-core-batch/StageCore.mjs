const engine = "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74";
const table = new URL("./Core_Assets.json", import.meta.url);
const fixedDigest = "0a764002aebab8a152d5e0870eb69bcabb3146e2873159452fa818297ae7928c";
const source = `https://github.com/spe-flatvat/SPE/blob/${engine}/engine/m24_v7_candidate/Runtime/bank_cb/`;

async function verify(url, hash, size) {
  const res = await fetch(url, {redirect:"error",credentials:"omit"});
  if (!res.ok) throw Error("Missing fixed SQ core asset");
  const bytes = new Uint8Array(await res.arrayBuffer());
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),
    b => b.toString(16).padStart(2,"0")).join("");
  if (digest !== hash || (size !== undefined && bytes.length !== size)) {
    throw Error("SQ core asset integrity failure");
  }
  return bytes;
}

export async function stageCore(fs) {
  const {engine:version,assets} = JSON.parse(new TextDecoder().decode(
    await verify(table,fixedDigest)));
  const entries = Object.entries(assets);
  if (version !== engine || entries.length !== 143) throw Error("Wrong SQ core release");
  const pending = [];
  for (let offset=0; offset<entries.length; offset+=8) {
    pending.push(...await Promise.all(entries.slice(offset,offset+8).map(async ([id,e]) => {
      const name = e.path.slice("core/".length);
      if (id !== "v7.core."+name || !/^core\/[\w.-]+$/.test(e.path) ||
          e.source !== source+name || name === "." || name === "..") {
        throw Error("Invalid fixed SQ asset path");
      }
      return [name, await verify(new URL(e.path,table),e.sha256,e.bytes)];
    })));
  }
  const target="/spe/stages/bank_cb";
  fs.mkdirTree(target);
  for (const [name,bytes] of pending) fs.writeFile(target+"/"+name,bytes);
  return pending.length;
}
