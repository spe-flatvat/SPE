const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");
const root=path.resolve(process.argv[2]);

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.SPE_CHROMIUM,args:["--no-sandbox"]});
  try{
    for(const width of [320,1280]){
      const page=await browser.newPage({viewport:{width,height:820}});
      const errors=[];
      page.on("pageerror",err=>errors.push(err.message));
      await page.goto(pathToFileURL(path.join(root,"public/index.html")).href);
      const summary=await page.evaluate(()=>{
        const result={};
        for(const model of ["BASE","FACILITY","FEEDBACK"]){
          const rows=SPE_ROWS[model];
          result[model]=[rows.length,new Set(rows.map(r=>r.slice(0,5).join("|"))).size];
        }
        return result;
      });
      assert.deepEqual(summary,{BASE:[1080,1080],FACILITY:[360,360],FEEDBACK:[1080,1080]});
      assert.equal(await page.locator("#version-select").inputValue(),"BASE");
      const body=page.locator("#annual tbody tr");
      const columns=()=>body.last().locator("td").allTextContents();
      const defaultRow=await columns();
      for(const model of ["FACILITY","FEEDBACK","BASE"]){
        await page.selectOption("#version-select",model);
        assert.equal(await body.count(),30);
        assert.match(await page.locator("#model-note").textContent(),new RegExp(model));
        if(model==="FACILITY"){
          const row=await columns();
          assert.equal(row[0],defaultRow[0]); assert.equal(row[2],defaultRow[2]);
          await page.selectOption("#metric","facility_net_service");
          const facility=await columns();
          assert.equal(facility[0],"N/A"); assert.equal(facility[2],"N/A");
          await page.selectOption("#metric","real_gdp_trn");
        }
      }
      for(const route of ["C|NEGATIVE_M05","C|BASE_1PCT","A|NEGATIVE_M05"]){
        await page.selectOption("#route",route);
        for(const risk of ["BACKGROUND","TAIWAN","NANKAI","COMPOUND"]){
          await page.selectOption("#risk",risk);
          assert.equal(await body.count(),30);
        }
      }
      assert.match(await page.locator("#status").textContent(),/未収束/);
      await page.locator('input[value="F"]').uncheck();
      assert.equal(await page.locator("#status").isVisible(),false);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      assert.deepEqual(errors,[]);
      console.log(`PASS Chromium ${width}px: BASE default, all models/routes/risks, FACILITY reference, N/A, unresolved flag, and 30-year table`);
      await page.close();
    }
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
