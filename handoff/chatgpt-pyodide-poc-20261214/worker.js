"use strict";
const url=name=>new URL(name,self.location.href).href;
function progress(message){postMessage({type:"progress",message});}
async function get(name){
  const response=await fetch(url(name));
  if(!response.ok)throw new Error(name+" HTTP "+response.status);
  return response;
}
self.onmessage=async function ({data}){
  if(data.type!=="run")return;
  const started=performance.now(), phases={}, memory={}, log=[];
  let py;
  function sample(label){
    const bytes=py?._module?.HEAPU8?.buffer?.byteLength;
    memory[label]=Number.isFinite(bytes)?bytes:null;
  }
  try {
    progress("Pythonランタイムを読み込み中");
    importScripts(url("runtime/pyodide.js"));
    py=await loadPyodide({indexURL:url("runtime/"),
      stdout:(line)=>{log.push(line);sample("latest_stdout");progress(line);},
      stderr:(line)=>{log.push(line);}});
    phases.bootstrap_ms=performance.now()-started;
    sample("after_bootstrap");
    progress("Python依存ライブラリを読み込み中");
    const packages=await (await get("packages.json")).json();
    const packageStart=performance.now();
    await py.loadPackage(packages.locked);
    for(const wheel of packages.pure){
      const response=await get("runtime/"+wheel);
      py.FS.writeFile("/tmp/"+wheel,new Uint8Array(await response.arrayBuffer()));
      py.globals.set("wheel_name",wheel);
      py.runPython("import site, zipfile\nwith zipfile.ZipFile('/tmp/'+wheel_name) as z: z.extractall(site.getsitepackages()[0])");
    }
    phases.packages_ms=performance.now()-packageStart;
    sample("after_packages");
    progress("固定モデル入力を配置中");
    const bundleStart=performance.now();
    const response=await get("inputs.deflate");
    const decompressed=response.body.pipeThrough(new DecompressionStream("deflate"));
    const files=await new Response(decompressed).json();
    for(const [name,encoded] of Object.entries(files)){
      const destination="/spe/"+name;
      py.FS.mkdirTree(destination.slice(0,destination.lastIndexOf("/")));
      const binary=atob(encoded);
      py.FS.writeFile(destination,Uint8Array.from(binary,c=>c.charCodeAt(0)));
    }
    phases.model_upload_ms=performance.now()-bundleStart;
    sample("before_computation");
    const calculationStart=performance.now();
    const raw=py.runPython("import sys, json\nsys.dont_write_bytecode=True\nsys.path.insert(0,'/spe')\nfrom Browser import run\njson.dumps(run('/spe'),allow_nan=False)");
    phases.computation_ms=performance.now()-calculationStart;
    sample("after_computation");
    const resources=performance.getEntriesByType("resource").map(r=>({
      name:new URL(r.name).pathname,transfer_bytes:r.transferSize,encoded_bytes:r.encodedBodySize,
      decoded_bytes:r.decodedBodySize,duration_ms:r.duration
    }));
    postMessage({type:"result",result:JSON.parse(raw),phases,memory,log,resources,worker_total_ms:performance.now()-started});
  } catch(error){
    postMessage({type:"error",message:String(error),phases,memory,log});
  }
};
