import {stageSQInputs} from "./SQInputs.mjs";

self.onmessage = async ({data}) => {
  try {
    const files = {};
    const env = await stageSQInputs({
      mkdirTree() {},
      writeFile(path, bytes) { files[path] = bytes; },
    }, data.env);
    self.postMessage({type:"official-inputs",env,files}, Object.values(files).map(x => x.buffer));
  } catch (error) {
    self.postMessage({type:"error",message:String(error)});
  }
};
