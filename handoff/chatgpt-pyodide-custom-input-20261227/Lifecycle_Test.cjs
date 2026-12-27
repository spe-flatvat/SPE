"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {chromium}=require("playwright");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.SPE_CHROME||"/usr/bin/chromium",headless:true,args:["--no-sandbox","--no-proxy-server"]});
 try{
  const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  const page=await context.newPage();
  const methods=new Set();context.on("request",request=>methods.add(request.method()));
  await page.addInitScript(()=>{
   const active=new Set(),blobs=new Set();
   const create=URL.createObjectURL.bind(URL),revoke=URL.revokeObjectURL.bind(URL);
   URL.createObjectURL=blob=>{const url=create(blob);blobs.add(url);return url;};
   URL.revokeObjectURL=url=>{blobs.delete(url);revoke(url);};
   window.Worker=class extends Worker {
    constructor(...args){super(...args);active.add(this);}
    terminate(){active.delete(this);super.terminate();}
   };
   window.liveResources=()=>({workers:active.size,urls:blobs.size,retainsRawGlobal:"speResult" in window});
  });
  await page.goto(process.argv[2]);
  await page.waitForFunction(()=>!document.getElementById("run").disabled);
  const defaults=await page.evaluate(async()=>{
   const catalog=await (await fetch("cases.json")).json();
   return (await Promise.all(catalog.cases.map(async item=>{
    const base=await (await fetch("specs/"+item.id+".json")).json();
    const verified=Experiment.apply(item,base,{growth:"0",share:""});
    return verified.launch===base&&!verified.altered;
   }))).every(Boolean);
  });
  assert(defaults);
  await page.fill("#growth","8");
  await page.waitForFunction(()=>document.getElementById("run").disabled);
  await page.click("#restore");
  await page.waitForFunction(()=>!document.getElementById("run").disabled);
  assert.equal(await page.locator("#growth").inputValue(),"");
  assert(await page.locator("#share").isDisabled());
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const cdp=await context.newCDPSession(page);
  const before=await cdp.send("Runtime.getHeapUsage");
  const empty={workers:0,urls:0,retainsRawGlobal:false};
  await page.click("#run");
  await page.waitForFunction(()=>document.getElementById("status").textContent.includes("読み込み中"));
  assert.equal((await page.evaluate(()=>liveResources())).workers,1);
  await page.click("#stop");
  assert.deepEqual(await page.evaluate(()=>liveResources()),empty);
  assert(await page.locator("#out").isHidden());
  await context.route("**/runtime/pyodide.js",route=>route.abort());
  await page.click("#run");
  await page.waitForFunction(()=>document.getElementById("status").textContent.startsWith("実行エラー"));
  assert.deepEqual(await page.evaluate(()=>liveResources()),empty);
  const counts=[];
  if(process.argv[3]){
   // Separate presentation/lifecycle replay of a real completed receipt.
   const payload=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));
   await page.evaluate(payload=>{
    window.Worker=class {
     terminate(){}
     postMessage(message){
      if(message.caseId!==payload.caseId)throw Error("fixture baseline differs");
      queueMicrotask(()=>this.onmessage({data:{...payload,files:{"Annual.csv":new Uint8Array([65])}}}));
     }
    };
   },payload);
   for(let repeat=0;repeat<3;repeat++){
    await page.click("#run");
    await page.waitForFunction(()=>document.querySelectorAll("#rows tr").length===30);
    assert.equal(await page.locator("#delta-rows tr").count(),30);
    assert.equal(await page.locator("#downloads button").count(),1);
    const live=await page.evaluate(()=>liveResources());
    assert.equal(live.urls,3);
    assert.equal(live.retainsRawGlobal,false);
    counts.push(live.urls);
   }
   const download=page.waitForEvent("download");
   await page.locator("#downloads").locator("..").locator("summary").click();
   await page.locator("#downloads button").click();
   assert.equal((await download).suggestedFilename(),"Annual.csv");
   await page.waitForFunction(()=>liveResources().urls===3);
   await page.evaluate(()=>dispatchEvent(new Event("pagehide")));
   assert.deepEqual(await page.evaluate(()=>liveResources()),empty);
  }
  assert([...methods].every(method=>method==="GET"||method==="HEAD"));
  await cdp.send("HeapProfiler.collectGarbage");
  const after=await cdp.send("Runtime.getHeapUsage");
  console.log(JSON.stringify({status:"PASS",browser:browser.version(),viewport:page.viewportSize(),mobileEmulation:true,
    defaultLaunches:15,actualWorkerCancel:true,actualWorkerError:true,completedRenderReplayCounts:counts,
    networkMethods:[...methods],heapBefore:before,heapAfter:after},null,2));
 } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
