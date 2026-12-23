"""Smoke-test the standalone page in actual Chromium at desktop and mobile sizes."""
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

html=Path(sys.argv[1]).resolve().as_uri()
new_series=int(sys.argv[2])
with sync_playwright() as playwright:
    browser=playwright.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    for width,height in [(1280,800),(390,844)]:
        page=browser.new_page(viewport={"width":width,"height":height})
        errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.goto(html)
        page.wait_for_function("n => document.querySelector('#series').options.length===n",arg=151+new_series)
        series=page.locator("#series")
        annual=page.locator("#table tr")
        assert annual.count()==31
        if new_series:
            sample=series.locator('option[value^="ROW支払能力・"]').first.get_attribute("value")
            series.select_option(sample)
            page.locator("#metric").select_option("eligible_cash")
            assert annual.count()==31
            assert annual.nth(30).locator("td").first.inner_text()=="2,055"
            assert annual.nth(30).locator("td").nth(1).inner_text()!="—"
        assert not errors,errors
        print(f"PASS Chromium {width}x{height}, {151+new_series} selectors, 30 annual rows")
        page.close()
    browser.close()
