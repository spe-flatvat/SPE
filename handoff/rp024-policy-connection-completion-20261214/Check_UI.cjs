const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

(async () => {
  const root = path.resolve(process.argv[2]);
  const source = JSON.parse(fs.readFileSync(path.join(root,"data.json"),"utf8"));
  for (const data of [source.rows, source.fixed_rows]) {
    assert.equal(data.length,1080);
    assert.equal(new Set(data.map(r=>r.slice(0,5).join("|"))).size,1080);
  }
  const browser = await chromium.launch({headless:true,executablePath:process.env.SPE_CHROMIUM || "/usr/bin/chromium",
    args:["--no-sandbox"]});
  try {
    for (const width of [320,1280]) {
      const page = await browser.newPage({viewport:{width,height:820}});
      const errors=[];
      page.on("pageerror",error=>errors.push(error.message));
      await page.goto(pathToFileURL(path.join(root,"index.html")).href);
      assert.deepEqual(await page.locator("#fixed-data").evaluate(e=>JSON.parse(e.textContent)),source);
      const table=page.locator("#annual tbody tr");
      assert.equal(await table.count(),30);
      await page.selectOption("#metric","n3_trial_rate");
      assert.equal(await table.last().locator("td").last().textContent(),"20");
      await page.selectOption("#risk","COMPOUND");
      assert.notEqual(await table.last().locator("td").last().textContent(),"20");
      await page.selectOption("#version-select","fixed_rows");
      assert.equal(await table.last().locator("td").last().textContent(),"N/A");
      await page.selectOption("#route","A|NEGATIVE_M05");
      assert.match(await page.locator("#status").textContent(),/未収束/);
      await page.locator('input[value="F"]').uncheck();
      assert.equal(await page.locator("#status").isVisible(),false);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      assert.deepEqual(errors,[]);
      console.log(`PASS Chromium ${width}px: 30 annual rows, version/risk/route/policy switching, N/A, unresolved warning, no page errors`);
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
