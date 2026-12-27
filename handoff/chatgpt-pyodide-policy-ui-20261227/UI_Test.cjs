"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs/promises");
const path=require("node:path");
const {chromium}=require("playwright");
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.SPE_CHROME||"/usr/bin/chromium",
    headless:true,args:["--no-sandbox","--no-proxy-server"]});
  try {
    const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
    const page=await context.newPage();
    const requests=[];
    context.on("request",request=>requests.push(request.url()));
    await page.goto(process.argv[2]);
    await page.waitForFunction(()=>!document.getElementById("run").disabled);
    assert(!requests.some(url=>url.includes("/runtime/")));
    assert.equal(await page.locator("#condition option").count(),1);
    assert.equal(await page.locator("#risk option").count(),5);
    await page.selectOption("#policy","N3");
    await page.selectOption("#risk","NANKAI");
    await page.waitForFunction(()=>document.getElementById("selection").textContent.includes("K_NA_N3"));
    await page.waitForFunction(()=>document.getElementById("config").textContent.includes('"SPE_RISK_CASE": "NANKAI"'));
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
    if(process.env.SPE_SCREENSHOT)await page.screenshot({path:process.env.SPE_SCREENSHOT});
    await page.click("#run");
    await page.waitForFunction(()=>document.getElementById("status").textContent.includes("読み込み中"));
    assert(await page.locator("#policy").isDisabled());
    await page.click("#stop");
    assert.equal(await page.locator("#status").innerText(),"中断しました。");
    assert(await page.locator("#run").isEnabled());
    assert(await page.locator("#out").isHidden());
    await context.route("**/runtime/pyodide.js",route=>route.abort());
    await page.click("#run");
    await page.waitForFunction(()=>document.getElementById("status").textContent.startsWith("実行エラー"));
    assert(await page.locator("#out").isHidden());
    assert(await page.locator("#run").isEnabled());
    const invalid=await page.evaluate(()=>new Promise(resolve=>{
      const worker=new Worker("worker.js");
      worker.onmessage=event=>{worker.terminate();resolve(event.data);};
      worker.postMessage({type:"run",caseId:"S_NA_SQ"});
    }));
    assert.equal(invalid.type,"error");
    assert.match(invalid.message,/固定ケース/);
    const wasm=await page.request.head(new URL("runtime/pyodide.asm.wasm",page.url()).href);
    assert.equal(wasm.status(),200);
    assert.equal(wasm.headers()["content-type"],"application/wasm");
    assert(Number(wasm.headers()["content-length"])>0);
    const checks=["no runtime on initial view","compatible static subpath","policy and risk selection",
      "no horizontal overflow","locked selections during run","cancel","restart","runtime error","no result on error"];
    if(process.argv[3]){
      // Rendering smoke check only. Payload comes from the separately completed real run.
      const root=process.argv[3];
      const result=JSON.parse(await fs.readFile(path.join(root,"Browser_Measurement.json"),"utf8"));
      const raw=await fs.readFile(path.join(root,"browser/Volume_Measure_Annual.csv"));
      await page.selectOption("#risk","BACKGROUND");
      await page.evaluate(({result,raw})=>{
        window.Worker=class {
          terminate(){}
          postMessage(message){
            if(message.caseId!==result.caseId)throw Error("test case mismatch");
            queueMicrotask(()=>this.onmessage({data:{...result,files:{"Volume_Measure_Annual.csv":new Uint8Array(raw)}}}));
          }
        };
      },{result,raw:[...raw]});
      await page.click("#run");
      assert.equal(await page.locator("#rows tr").count(),30);
      assert(await page.locator("#out").isVisible());
      assert.match(await page.locator("#final-value").innerText(),/497\.462/);
      assert(await page.locator("#chart").evaluate(canvas=>canvas.getContext("2d")
        .getImageData(0,0,canvas.width,canvas.height).data.some(value=>value>0)));
      const download=page.waitForEvent("download");
      await page.locator("#annual-download").click();
      const generated=await download;
      assert.equal(generated.suggestedFilename(),"K_BG_N3-annual.csv");
      assert.equal((await fs.readFile(await generated.path(),"utf8")).trimEnd().split("\n").length,31);
      assert.equal(await page.locator("#config-download").getAttribute("download"),"K_BG_N3-settings.json");
      checks.push("render real completed N3 payload in isolated presentation test",
        "30 annual table rows","rendered GDP graph","annual CSV download","settings download link");
    }
    console.log(JSON.stringify({status:"PASS",viewport:page.viewportSize(),mobileEmulation:true,
      selection:"K_NA_N3",unknownRejected:"S_NA_SQ",wasmHTTP:wasm.headers(),checks},null,2));
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
