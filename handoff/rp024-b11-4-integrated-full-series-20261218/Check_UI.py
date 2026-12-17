"""Exercise all available static comparison views in Chromium at 390 CSS pixels."""
import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from Analyze import read, num
from Fetch import ROUTES
from Integrate import RISKS
from UI import FIELDS, MODELS
from Run import OFF, IMPROVED

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--chromium",required=True)
a=p.parse_args()
errors,external=[],[]
checked=0
views=0
missing=0
with sync_playwright() as driver:
    browser=driver.chromium.launch(executable_path=str(Path(a.chromium).resolve()),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.on("request",lambda request:external.append(request.url) if request.url.startswith(("https:","http:")) else None)
    page.goto((a.out/"Comparison.html").resolve().as_uri())
    assert page.locator("#version").input_value()==OFF
    page.locator("#own").uncheck()
    page.locator("#common").uncheck()
    for route in ROUTES:
        page.select_option("#route",route)
        for mode in MODELS:
            page.select_option("#version",mode)
            for risk in RISKS:
                page.select_option("#risk",risk)
                csv=a.out/"Annual"/f"{route}__{mode}__{risk}.csv"
                if not csv.exists():
                    assert "未計算" in page.locator("#status").inner_text()
                    missing+=1
                    continue
                lookup={(r["year"],r["policy"]):r for r in read(csv)}
                result=page.evaluate("""names => {
                  const control=document.getElementById('metric');
                  return names.map(n=>{
                    control.value=n;
                    control.dispatchEvent(new Event('change'));
                    if(document.documentElement.scrollWidth!==window.innerWidth)throw Error('horizontal overflow '+n);
                    return [...document.querySelectorAll('#annual tbody tr')].map(
                      r=>[...r.cells].map(c=>c.dataset.value ?? c.textContent));
                  });
                }""",list(FIELDS))
                for n,dom in zip(FIELDS,result,strict=True):
                    assert len(dom)==30,(route,mode,risk,n,len(dom))
                    for year,*actual in dom:
                        for policy,v in zip(("SQ","F","N3"),actual,strict=True):
                            expected=num(lookup[year,policy],n)
                            assert (v=="N/A" if expected is None else float(v)==expected),(route,mode,risk,n,policy,year,v,expected)
                            checked+=1
                    views+=1
    page.select_option("#route","C_NEGATIVE_M05")
    page.select_option("#version",IMPROVED)
    page.select_option("#risk","COMPOUND")
    page.select_option("#metric","real_gdp_trn")
    refs={"uniform":(OFF,"COMPOUND"),"b10":("B10","COMPOUND"),"b9":("B9","COMPOUND"),
          "own":(IMPROVED,"BACKGROUND"),"sq":(IMPROVED,"BACKGROUND")}
    source={(r["year"],r["policy"]):r for r in read(a.out/"Annual"/f"C_NEGATIVE_M05__{IMPROVED}__COMPOUND.csv")}
    diff_cells=0
    for label,(mode,risk) in refs.items():
        page.select_option("#basis",label)
        ref={(r["year"],r["policy"]):r for r in read(a.out/"Annual"/f"C_NEGATIVE_M05__{mode}__{risk}.csv")}
        for cumulative in (False,True):
            page.locator("#cumulative").set_checked(cumulative)
            seen={p:0. for p in ("SQ","F","N3")}
            for year,*values in page.locator("#annual tbody tr").evaluate_all(
                """rr=>rr.map(r=>[...r.cells].map(c=>c.dataset.value??c.textContent))"""):
                for policy,actual in zip(("SQ","F","N3"),values,strict=True):
                    diff=num(source[year,policy],"real_gdp_trn")-num(ref[year,"SQ" if label=="sq" else policy],"real_gdp_trn")
                    seen[policy]+=diff
                    assert abs(float(actual)-(seen[policy] if cumulative else diff))<1e-9
                    diff_cells+=1
    page.locator("#cumulative").uncheck()
    page.select_option("#basis","level")
    page.locator("#own").check()
    page.locator("#common").check()
    assert page.locator("#legend span").count()==6
    page.locator('#policies input[value="F"]').uncheck()
    assert page.locator("#legend span").count()==4
    assert page.evaluate("window.innerWidth===390 && document.documentElement.scrollWidth===390")
    assert not errors and not external,(errors,external)
    log=dict(browser=browser.version,viewport_css_px=390,metric_views=views,exact_csv_display_cells=checked,
             difference_and_cumulative_cells=diff_cells,empty_scope_views=missing,navigation_external_requests=external,
             page_errors=errors,physical_device="not tested")
    (a.out/"UI_Validation.json").write_text(json.dumps(log,indent=2)+"\n")
    print(json.dumps(log))
