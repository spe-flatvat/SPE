"""Check the local HTML against all 270 paired annual rows in Chromium."""
import argparse
import csv
from pathlib import Path

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory",type=Path)
parser.add_argument("--chromium",default="/usr/bin/chromium")
args = parser.parse_args()
with (args.directory/"Annual_Comparison.csv").open() as stream:
    data = list(csv.DictReader(stream))

checked = 0
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=args.chromium,args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":390,"height":844},locale="ja-JP")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto((args.directory/"Comparison.html").resolve().as_uri())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for path,risk in (("NEGATIVE_M05","BACKGROUND"),("NEGATIVE_M05","COMPOUND"),("BASE_1PCT","BACKGROUND")):
        page.select_option("#route","C|"+path)
        page.select_option("#risk",risk)
        for metric in ("real_gdp_trn","nominal_gdp_trn","price_index","inflation_pct","backlog_real_trn","crisis_delta","headroom","household_real_resources","resource_room","central_uncovered_need"):
            page.select_option("#metric",metric)
            cells=page.locator("#annual tbody tr").evaluate_all(
                "(rows)=>rows.map(r=>Array.from(r.cells,c=>c.textContent))")
            assert len(cells)==30
            expected = {(r["year"],r["policy"]):r for r in data if r["path"]==path and r["risk_case"]==risk}
            for line in cells:
                year,*actual=line
                values=[expected[year,policy].get(model+"_"+metric,"")
                        for policy in ("SQ","F","N3") for model in ("b3","b4","b5","b6","b7","b8")]
                formatted=page.evaluate("(values)=>values.map(v=>v===''?'N/A':new Intl.NumberFormat('ja-JP',"
                                        "{maximumFractionDigits:2}).format(Number(v)))",values)
                assert actual==formatted,(path,risk,metric,year,actual,formatted)
                checked+=len(values)
    assert page.locator("#risk option[value=COMPOUND]").evaluate("element=>element.disabled")
    assert not errors,errors
    browser.close()
print(f"Chromium 390px: {checked} displayed comparison cells matched the annual CSV")
