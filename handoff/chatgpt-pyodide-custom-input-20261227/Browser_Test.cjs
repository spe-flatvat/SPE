"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require("playwright");
(async () => {
  const browser = await chromium.launch({executablePath:process.env.SPE_CHROME || "/usr/bin/chromium",headless:true,args:["--no-sandbox","--no-proxy-server"]});
  try {
    const context = await browser.newContext({viewport:{width:390,height:844}});
    const page = await context.newPage();
    const requests = [];
    context.on("requestfinished", request => requests.push(request.sizes().then(size => ({
      path:new URL(request.url()).pathname,...size
    })).catch(error => ({error:String(error)}))));
    await page.addInitScript(()=>{
      window.Worker=class extends Worker {
        constructor(...args){
          super(...args);
          const started=performance.now();
          this.addEventListener("message",({data})=>{
            if(data.type==="result"||data.type==="error")window.speResult={...data,page_total_ms:performance.now()-started};
          });
        }
      };
    });
    await page.goto(process.argv[2]);
    await page.waitForFunction(()=>!document.querySelector("#run").disabled);
    const [policy,risk,growth,share]=process.argv.slice(4);
    if(policy)await page.selectOption("#policy",policy);
    if(risk)await page.selectOption("#risk",risk);
    if(growth)await page.fill("#growth",growth);
    if(share)await page.selectOption("#share",share);
    await page.waitForFunction(()=>!document.querySelector("#run").disabled);
    await page.click("#run");
    let last;
    const deadline=Date.now()+30*60*1000;
    while (!(await page.evaluate(() => Boolean(window.speResult)))) {
      if(Date.now()>deadline)throw Error("Browser run exceeded 30 minutes");
      const current = await page.locator("#status").innerText();
      if (last !== current) console.log(current);
      if (current.startsWith("実行エラー")) throw Error(current);
      last = current;
      await new Promise(resolve => setTimeout(resolve,1000));
    }
    const result = await page.evaluate(() => {
      const {files,...metadata} = window.speResult;
      return metadata;
    });
    const out = process.argv[3];
    fs.mkdirSync(out,{recursive:true});
    for (const name of result.result?.files ?? []) {
      const bytes = await page.evaluate(name => btoa(Array.from(window.speResult.files[name], byte => String.fromCharCode(byte)).join("")),name);
      const destination = path.join(out,"raw",name);
      fs.mkdirSync(path.dirname(destination),{recursive:true});
      fs.writeFileSync(destination,Buffer.from(bytes,"base64"));
    }
    if(result.result?.complete){
      if(await page.locator("#rows tr").count()!==30)throw Error("Missing annual UI rows");
      if(await page.locator("#delta-rows tr").count()!==30)throw Error("Missing comparison UI rows");
      result.ui={rows:30,comparison_rows:30,comparison:await page.locator("#comparison").innerText(),
        settings_file:await page.locator("#config-download").getAttribute("download")};
    }
    const cdp = await context.newCDPSession(page);
    result.browser = browser.version();
    result.viewport = page.viewportSize();
    result.user_agent = await page.evaluate(() => navigator.userAgent);
    result.page_heap = await cdp.send("Runtime.getHeapUsage");
    result.requests = await Promise.all(requests);
    fs.writeFileSync(path.join(out,"measurement.json"),JSON.stringify(result,null,2)+"\n");
    console.log(result.type,result.result?.returncode,result.message ?? "");
    if (result.type !== "result" || !result.result.complete) process.exitCode = 1;
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error);process.exitCode=1;});
