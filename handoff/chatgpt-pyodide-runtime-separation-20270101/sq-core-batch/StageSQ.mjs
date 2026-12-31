import {stageCore} from "./StageCore.mjs";
import {stageSQInputs} from "../worker-boundary/SQInputs.mjs";
import {stageFiscalAsset} from "../fiscal-public-edge/FiscalAsset.mjs";

/** Prepare verified public assets in a fresh worker filesystem. */
export async function stageStandardSQ(fs, env) {
  const launch = await stageSQInputs(fs, env);
  await stageFiscalAsset(fs);
  await stageCore(fs);
  return launch;
}
