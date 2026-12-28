const {chromium}=require("playwright");
const fs=require("node:fs");
const {resolve}=require("node:path");
const {pathToFileURL}=require("node:url");
const assert=require("node:assert/strict");
(async()=>{
  const file=resolve(process.argv[2]), base=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));
  const {default:pkg}=require(resolve(process.argv[4]));
  const browser=await chromium.launch({executablePath:await pkg.executablePath(),args:pkg.args, headless:true});
  const tests=[];
  for(const width of [390,1280]){
    const ctxt=await browser.newContext({offline:true,viewport:{width,height:900}});
    const page=await ctxt.newPage(), errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    await page.goto(pathToFileURL(file).href);
    assert.equal(await page.locator("#g").inputValue(),"-0.005");
    assert.equal(await page.locator("#c").inputValue(),"COMPOUND");
    assert.equal(await page.locator("#d").inputValue(),"P");
    assert.equal(await page.locator("#m1").inputValue(),"nominal_gdp");
    assert.equal(await page.locator("#m2").inputValue(),"household_accrual_income");
    assert.deepEqual(await page.locator("#s1 path[data-run]").evaluateAll(e=>e.map(x=>x.dataset.run)),
                     ["GM_CP_P_SQ","GM_CP_P_F","GM_CP_P_N3"]);
    const a=await page.locator("#s2").innerHTML();
    await page.selectOption("#m1","real_gdp");
    assert.equal(await page.locator("#s2").innerHTML(),a);
    const b=await page.locator("#s1").innerHTML();
    await page.selectOption("#m2","government_debt");
    assert.equal(await page.locator("#s1").innerHTML(),b);
    let compared=0,views=0;
    if(width===1280){
      ({compared,views}=await page.evaluate(data=>{
        let compared=0,views=0;
        for(const [tag,series] of Object.entries(data)){
          for(const [key,expected] of Object.entries(series)){
            const values=D.runs[tag].values[key];
            for(let i=0;i<expected.length;i++){
              if(expected[i]!==values[i]) throw new Error("CSV mismatch "+tag+"/"+key+"/"+D.years[i]);
              compared++;
            }
          }
        }
        for(const g of ["-0.005","0.0"])for(const c of Object.keys(C)){
          $("g").value=g;$("c").value=c;draw();
          for(const gdp of ["real_gdp","nominal_gdp"]) for(const item of D.metrics.filter(m=>!["real_gdp","nominal_gdp"].includes(m.metric))){
            $("m1").value=gdp;$("m2").value=item.metric;draw();
            for(const [n,key] of [[1,gdp],[2,item.metric]]){
              const tags=POL.map(p=>GCODE[g]+"_"+CCODE[c]+"_P_"+p);
              if([...$("s"+n).querySelectorAll("path[data-run]")].map(el=>el.dataset.run).join()!==tags.join())
                throw new Error("Case substitution");
              for(let i=0;i<D.years.length;i++)tags.forEach((tag,j)=>{
                if($("annual"+n).rows[i+1].cells[j+1].textContent!==fmt(data[tag][key][i]))
                  throw new Error("Annual display mismatch");
              });
            }
            views++;
          }
        }
        return {compared,views};
      },base));
    }
    await page.evaluate(()=>{$("g").value="-0.005";$("c").value="COMPOUND";S.runs.GM_CP_P_N3.state="STOP";draw()});
    assert.match(await page.locator("#status").innerText(),/STOP/);
    assert.deepEqual(await page.locator("#s1 path[data-run]").evaluateAll(e=>e.map(x=>x.dataset.run)),
                     ["GM_CP_P_SQ","GM_CP_P_F"]);
    await page.evaluate(()=>{S.runs.GM_CP_P_N3.state="OK";delete D.runs.GM_CP_P_N3;draw()});
    assert.match(await page.locator("#status").innerText(),/MISSING/);
    assert.equal(await page.locator("#s1 path[data-run='GM_CP_P_N3']").count(),0);
    await page.evaluate(()=>{D.runs.GM_CP_P_SQ.values[$("m1").value][12]=null;draw()});
    assert.equal(await page.locator("#annual1 tr").nth(13).locator("td").nth(1).textContent(),"—");
    assert.equal((await page.locator("#s1 path[data-run='GM_CP_P_SQ']").getAttribute("d")).split("M").length-1,2);
    const tops=await page.locator("section").evaluateAll(e=>e.map(x=>x.getBoundingClientRect().top));
    assert.equal(tops[0]<tops[1],width===390);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    tests.push({width,compared,views,offline:true,stopOmitted:true,missingOmitted:true,missingYearGap:true});
    await ctxt.close();
  }
  console.log(JSON.stringify({chromium:browser.version(),tests},null,2));
  await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
