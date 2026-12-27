"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
(async () => {
  const browser = await chromium.launch({executablePath:process.env.SPE_CHROME || "/usr/bin/chromium",
    headless:true,args:["--no-sandbox","--no-proxy-server"]});
  try {
    const page = await browser.newPage({viewport:{width:390,height:844}});
    const resources = [];
    page.context().on("request", request => resources.push(request.url()));
    await page.goto(process.argv[2]);
    assert(!resources.some(url => url.includes("/runtime/")));
    await page.click("#run");
    await page.waitForFunction(() => document.querySelector("#status").textContent.includes("読み込み中"));
    await page.click("#stop");
    assert.equal(await page.locator("#status").innerText(),"中断しました");
    assert(await page.locator("#run").isEnabled());
    assert.equal(await page.locator("#downloads a").count(),0);
    await page.context().route("**/runtime/pyodide.js", route => route.abort());
    await page.click("#run");
    await page.waitForFunction(() => document.querySelector("#status").textContent === "実行エラー");
    assert.equal(await page.locator("#downloads a").count(),0);
    assert(await page.locator("#run").isEnabled());
    console.log("PASS idle, worker start, cancellation, restart, runtime failure, no results on failure");
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error);process.exitCode=1;});
