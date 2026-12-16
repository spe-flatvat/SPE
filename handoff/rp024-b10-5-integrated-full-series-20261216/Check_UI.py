"""Check static rendering at 390 CSS pixels and compare displayed raw CSV values."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from UI import FIELDS, ROUTES, rows

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--chromium",default="/usr/bin/chromium")
args=parser.parse_args()
errors=[]
external=[]
checks=0
views=0
with sync_playwright() as runner:
    browser=runner.chromium.launch(executable_path=args.chromium,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.on("request",lambda request:external.append(request.url) if request.url.startswith(("https:","http:")) else None)
    page.goto((args.output/"Comparison.html").resolve().as_uri())
    assert page.locator("#version").input_value()=="OFF"
    page.locator("#own").uncheck()
    page.locator("#common").uncheck()
    for route in ROUTES:
        page.select_option("#route",route)
        for model in ("OFF","ON","B9"):
            page.select_option("#version",model)
            records=rows(args.output/f"Annual_{route}_{model}.csv")
            for risk in ("BACKGROUND","TAIWAN","NANKAI","COMPOUND"):
                page.select_option("#risk",risk)
                data={(int(r["year"]),r["policy"]):r for r in records if r["risk_case"]==risk}
                for metric in FIELDS:
                    page.select_option("#metric",metric)
                    dom=page.locator("#annual tbody tr").evaluate_all(
                        """rows => rows.map(row => [...row.cells].map(cell => cell.dataset.value??cell.textContent))""")
                    assert len(dom)==30,(route,model,risk,metric)
                    assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
                    for year,*actual in dom:
                        for policy,v in zip(("SQ","F","N3"),actual,strict=True):
                            val=data[int(year),policy].get(metric)
                            if val in (None,"","N/A"):
                                assert v=="N/A",(route,model,risk,metric,policy,year,v)
                            else:
                                assert float(v)==float(val),(route,model,risk,metric,policy,year,v,val)
                            checks+=1
                    views+=1
    page.select_option("#route","A_NEGATIVE_M05")
    page.select_option("#version","B101")
    assert "未計算" in page.locator("#status").inner_text()
    page.select_option("#version","ON")
    page.locator("#own").check()
    page.locator("#common").check()
    assert page.locator("#legend span").count()==6
    assert not external and not errors,(external,errors)
    (args.output/"UI_Validation.json").write_text(json.dumps(dict(viewport_css_px=390,views=views,
        exact_csv_display_cells=checks,external_requests=external,page_errors=errors),indent=2)+"\n")
