import {openPublicAssets} from "../public-boundary/PublicAssets.mjs";

const manifest = new URL("../public-boundary/Public_Assets.json", import.meta.url);
const manifestSha = "0b1a2c1a635d5791f1a270e596245219942a49590a77ccd7580edd75c6fa9d7c";

/** Stage the two model inputs in a public namespace before launching fixed SQ. */
export async function stageSQInputs(fs, env) {
  if (env.SPE_NATIVE_TAX_POLICY !== "SQ" || env.SPE_AC_GROWTH !== "0" ||
      env.SPE_RISK_CASE !== "COMPOUND" || env.SPE_SS_PREMIUM_REVISION !== "R100") {
    throw new Error("Unsupported SQ launch conditions");
  }
  const assets = await openPublicAssets(manifest, manifestSha);
  const [commonBase, exportPath] = await Promise.all([
    assets.read("model.common-base"),
    assets.read("model.sq-export-path"),
  ]);
  const root = "/spe/public-inputs";
  fs.mkdirTree(root);
  const common = root + "/common-base.csv";
  const exports = root + "/sq-export-path.csv";
  fs.writeFile(common, new Uint8Array(commonBase));
  fs.writeFile(exports, new Uint8Array(exportPath));
  return {...env,SPE_COMMON_BASE_CSV:common,SPE_EXPORT_PATH_CSV:exports};
}
