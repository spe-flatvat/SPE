export const fiscalAsset = Object.freeze({
  id: "sq.fiscal-ledger",
  path: "assets/fiscal-kernel.py",
  source: "https://github.com/spe-flatvat/SPE/blob/a6387536959966f1e5a027286065fcb9355439e5/handoff/chatgpt-sq-common-fiscal-20261126/Runtime.py",
  bytes: 7640,
  sha256: "b39252ba0eb4e51faccf1496eaec77953053629abfa8b2101a4eba71e6345472",
});

export async function stageFiscalAsset(fs) {
  const response = await fetch(new URL(fiscalAsset.path, import.meta.url), {
    redirect: "error", credentials: "omit",
  });
  if (!response.ok) throw new Error("Fixed public fiscal ledger could not be acquired");
  const data = await response.arrayBuffer();
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", data)),
    value => value.toString(16).padStart(2, "0")).join("");
  if (data.byteLength !== fiscalAsset.bytes || digest !== fiscalAsset.sha256) {
    throw new Error("Public fiscal ledger integrity check failed");
  }
  fs.mkdirTree("/spe/public-code");
  fs.writeFile("/spe/public-code/fiscal-kernel.py", new Uint8Array(data));
}
