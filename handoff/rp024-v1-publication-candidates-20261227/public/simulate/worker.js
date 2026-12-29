"use strict";
importScripts("experiment.js");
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
  performance.setResourceTimingBufferSize(3000);
  let py;
  function sample(label){
    const bytes=py?._module?.HEAPU8?.buffer?.byteLength;
    memory[label]=Number.isFinite(bytes)?bytes:null;
  }
  try {
    const catalog=await (await get("cases.json")).json();
    const chosen=catalog.cases.find(item=>item.id===data.caseId);
    if(!chosen)throw new Error("固定ケースに存在しない選択です");
    const base=await (await get("specs/"+chosen.id+".json")).json();
    if(base.env.SPE_NATIVE_TAX_POLICY!==chosen.policy || base.env.SPE_AC_ROUTE!==chosen.condition ||
       (base.env.SPE_RISK_CASE || "NONE")!==chosen.risk)throw new Error("ケース台帳と実行設定が一致しません");
    const {launch,overrides,altered}=Experiment.apply(chosen,base,data.inputs);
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
    const manifest=await (await get("inputs.json")).json();
    if(manifest.engine!==catalog.engine||manifest.storage!=="sha256"){
      throw Error("固定モデル資産台帳が実行ケースと一致しません");
    }
    const payloads = new Map(manifest.files.map(([name, , digest])=>[name,digest]));
    const lazy = new Map();
    const treeFiles = new Map();
    for (const [name] of manifest.files) {
      const match = /^workspace\/runtime\/trees\/([^/]+)\/(.+)$/.exec(name);
      if (!match) continue;
      const [, pin, relative] = match;
      if (!treeFiles.has(pin)) treeFiles.set(pin, []);
      treeFiles.get(pin).push([name, relative]);
    }
    function place(source,destination){
      const dir=destination.slice(0,destination.lastIndexOf("/"));
      py.FS.mkdirTree(dir);
      const digest = payloads.get(source);
      if(!/^[a-f0-9]{64}$/.test(digest))throw Error("Invalid asset digest: "+source);
      py.FS.createLazyFile(dir,destination.slice(dir.length+1),
        url("inputs/"+digest.slice(0,2)+"/"+digest),true,true);
      lazy.set(destination,source);
    }
    for(const [name] of manifest.files)place(name,"/spe/"+name);
    const open=py.FS.open.bind(py.FS);
    py.FS.open=(path,flags,...rest)=>{
      const reading=typeof flags==="number" ? (flags & 3)===0 : flags==="r";
      if(!reading && typeof path==="string"){
        let resolved;
        try {resolved=py.FS.lookupPath(path,{follow:true}).path;} catch {}
        if(lazy.has(resolved)){
          const original=py.FS.readFile(resolved);
          py.FS.unlink(resolved);
          lazy.delete(resolved);
          py.FS.writeFile(resolved,original);
        }
      }
      return open(path,flags,...rest);
    };
    self.speCopyTree=(pin,destination)=>{
      const files=treeFiles.get(pin);
      if(!files)throw Error("Missing fixed worktree "+pin);
      for(const [name,relative] of files)place(name,destination+"/"+relative);
    };
    for(const [name,target] of manifest.links)py.FS.symlink(target,"/spe/"+name);
    for(const name of ["Browser.py"]){
      const response=await get(name);
      py.FS.writeFile("/spe/"+name,new Uint8Array(await response.arrayBuffer()));
    }
    py.FS.writeFile("/spe/launch.json",new TextEncoder().encode(JSON.stringify(launch)));
    phases.model_upload_ms=performance.now()-bundleStart;
    sample("before_computation");
    const calculationStart=performance.now();
    const raw=py.runPython("import sys, json\nsys.dont_write_bytecode=True\nsys.path.insert(0,'/spe')\nfrom Browser import run\njson.dumps(run(),allow_nan=False)");
    phases.computation_ms=performance.now()-calculationStart;
    sample("after_computation");
    const resources=performance.getEntriesByType("resource").map(r=>({
      name:new URL(r.name).pathname,transfer_bytes:r.transferSize,encoded_bytes:r.encodedBodySize,
      decoded_bytes:r.decodedBodySize,duration_ms:r.duration
    }));
    const outputStart=performance.now();
    const result=JSON.parse(raw);
    const files={};
    for(const name of result.files){
      const bytes=py.FS.readFile("/spe/"+name);
      files[name]=bytes;
    }
    phases.output_read_ms=performance.now()-outputStart;
    postMessage({type:"result",caseId:chosen.id,engine:catalog.engine,overrides,altered,launch,result,files,phases,memory,log,resources,
      worker_total_ms:performance.now()-started},Object.values(files).map(bytes=>bytes.buffer));
  } catch(error){
    postMessage({type:"error",message:String(error),phases,memory,log});
  }
};
