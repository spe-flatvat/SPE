"""Check selectors, mobile layout, and displayed values against the B9 CSVs."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from Build import DISPLAY, index, read

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory",type=Path)
parser.add_argument("--chromium",default="/usr/bin/chromium")
args = parser.parse_args()
representative=index(read(args.directory/"Representative_Comparison.csv"))
checked=0
cases=0
with sync_playwright() as playwright:
    browser=playwright.chromium.launch(executable_path=args.chromium,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":390,"height":844},locale="ja-JP")
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto((args.directory/"Comparison.html").resolve().as_uri())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for file in sorted(args.directory.glob("B3_B9_Comparison_*.csv")):
        pair=index(read(file))
        condition,path,_,_,_=next(iter(pair))
        page.select_option("#route",condition+"|"+path)
        for risk in ("BACKGROUND","TAIWAN","NANKAI","COMPOUND"):
            page.select_option("#risk",risk)
            versions=("b3","b4","b5","b6","b7","b8","b9") if (condition,path,risk,"SQ","2026") in representative else ("b3","b9")
            for metric in DISPLAY:
                page.select_option("#metric",metric)
                expected=[]
                for y in range(2026,2056):
                    values=[]
                    for policy in ("SQ","F","N3"):
                        k=(condition,path,risk,policy,str(y))
                        for v in versions:
                            table=pair if v in ("b3","b9") else representative
                            field=v+"_"+metric
                            values.append(table[k].get(field,representative.get(k,{}).get(field,"")))
                    expected.append([str(y),*values])
                actual=page.locator("#annual tbody tr").evaluate_all(
                    "(rows)=>rows.map(r=>Array.from(r.cells,c=>c.textContent))")
                formatted=page.evaluate("""rows=>{const f=new Intl.NumberFormat('ja-JP',{maximumFractionDigits:2});
                    return rows.map(([y,...vs])=>[y,...vs.map(v=>v===''?'N/A':f.format(Number(v)))])}""",expected)
                assert actual==formatted,(condition,path,risk,metric,actual[:1],formatted[:1])
                checked+=sum(len(r)-1 for r in actual)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("#recovery-summary").text_content()
            cases+=1
    page.select_option("#route","A|NEGATIVE_M05")
    page.select_option("#version-select","b8")
    assert page.locator("#annual tbody tr").count()==0
    assert "未計算" in page.locator("#coverage").text_content()
    page.select_option("#version-select","b9")
    assert page.locator("#annual tbody tr").count()==30
    assert not errors,errors
    version=browser.version
    browser.close()
result=dict(chromium=version,viewport_px=390,cases=cases,metrics=len(DISPLAY),csv_cells=checked)
print(json.dumps(result))
