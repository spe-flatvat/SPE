/* Exercise the delivered offline file in headless Chromium. */
const assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const {resolve} = require("node:path");
const {chromium} = require("playwright");

(async () => {
  const engine = require(resolve(process.argv[3]));
  const chromiumPackage = engine.default || engine;
  const executablePath = await chromiumPackage.executablePath();
  const browser = await chromium.launch({executablePath, args:chromiumPackage.args, headless:true});
  const results = [];
  for (const width of [390, 1280]) {
    const context = await browser.newContext({offline:true, viewport:{width,height:900}});
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.goto(pathToFileURL(resolve(process.argv[2])).href);
    assert.equal(await page.locator("#s1 path[data-run]").count(), 3);
    assert.equal(await page.locator("#annual1 tr").count(),31);
    assert.equal(await page.locator("#annual2 tr").count(),31);
    const second = await page.locator("#s2").innerHTML();
    await page.selectOption("#m1", "nominal_gdp");
    assert.equal(await page.locator("#s2").innerHTML(), second);
    const first = await page.locator("#s1").innerHTML();
    await page.selectOption("#m2", "government_debt");
    assert.equal(await page.locator("#s1").innerHTML(), first);
    await page.selectOption("#d", "PS1");
    assert.match(await page.locator("#status").innerText(), /未計算/);
    assert.equal(await page.locator("#s1 path[data-run]").count(), 0);
    await page.selectOption("#d","P");
    await page.evaluate(() => { S.runs.GM_PZ_P_N3.state="STOP"; draw(); });
    assert.match(await page.locator("#status").innerText(), /STOP/);
    assert.deepEqual(await page.locator("#s1 path[data-run]").evaluateAll(el=>el.map(x=>x.dataset.run)),
                     ["GM_PZ_P_SQ","GM_PZ_P_F"]);
    assert.deepEqual(errors, []);
    const layout = await page.locator("section").evaluateAll(els=>els.map(x=>({
      left:x.getBoundingClientRect().left, top:x.getBoundingClientRect().top, width:x.getBoundingClientRect().width
    })));
    assert.equal(layout[0].top < layout[1].top, width === 390);
    assert.ok(layout[0].width <= width);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth), true);
    let enumerated = 0;
    if (width === 1280) {
      enumerated = await page.evaluate(() => {
        S.runs.GM_PZ_P_N3.state = "OK";
        const groups = new Set(Object.keys(S.runs).map(k=>k.split("_").slice(0,3).join("_")));
        const gv={G0:"0.0",GM:"-0.005"}, cv={PZ:"NONE",CP:"COMPOUND",TW:"TAIWAN",NA:"NANKAI"};
        let selected = 0;
        for (const group of groups) {
          const [g,c,d]=group.split("_");
          $("g").value=gv[g]; $("c").value=cv[c]; draw(); $("d").value=d;
          for (const gdp of ["real_gdp","nominal_gdp"]) {
            $("m1").value=gdp;
            for (const metric of D.metrics.filter(m=>!["real_gdp","nominal_gdp"].includes(m.metric))) {
              $("m2").value=metric.metric; draw();
              for (const [n,key] of [[1,gdp],[2,metric.metric]]) {
                const expected=POL.map(p=>group+"_"+p).filter(id=>S.runs[id]?.state==="OK");
                const observed=[...$("s"+n).querySelectorAll("path[data-run]")].map(el=>el.dataset.run);
                if (observed.join()!==expected.join()) throw Error("Case mismatch "+group);
                for (let i=0;i<D.years.length;i++) {
                  POL.forEach((p,j)=>{
                    const value=D.runs[group+"_"+p]?.values[key]?.[i] ?? null;
                    if ($("annual"+n).rows[i+1].cells[j+1].textContent!==fmt(value))
                      throw Error("Year cell mismatch "+group+"/"+key+"/"+D.years[i]);
                  });
                }
              }
              selected++;
            }
          }
        }
        return selected;
      });
    }
    results.push({width, offline:true, independentControls:true, missingAndStop:true, enumerated, layout, errors});
    await context.close();
  }
  console.log(JSON.stringify({chromium:browser.version(),results},null,2));
  await browser.close();
})().catch(error=>{ console.error(error); process.exit(1); });
