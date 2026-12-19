#!/usr/bin/env python3
"""Open both stored standalone files and check representative CSV output offline."""
import argparse
import csv
import io
from pathlib import Path
from urllib.parse import unquote

from playwright.sync_api import sync_playwright

ROOTS = ("b12-12-policy-compliant-off", "b12-14-crisis-financing-on")
MODES = ("B1212", "B1214_ON")


def main(worktree, chromium):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(chromium),
                                     args=["--no-sandbox", "--disable-gpu"])
        for name, mode in zip(ROOTS, MODES, strict=True):
            url = (worktree / "engine/rp024" / name / "ui/Comparison_Standalone.html").as_uri()
            page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            page.context.set_offline(True)
            requests, errors = [], []
            page.on("request", lambda req: requests.append(req.url))
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)
            page.locator("#annual tbody tr").first.wait_for()
            assert page.input_value("#version") == mode
            page.select_option("#route", "C_NEGATIVE_M05")
            page.select_option("#risk", "COMPOUND")
            page.select_option("#metric", "supplemental_issue" if mode == "B1214_ON" else "real_gdp_trn")
            assert page.locator("#annual tbody tr").count() == 30
            csv_data = unquote(page.get_attribute("#csv", "href").split(",", 1)[1])
            entries = list(csv.DictReader(io.StringIO(csv_data)))
            assert len(entries) == 90 and {r["policy"] for r in entries} == {"SQ", "F", "N3"}
            assert {int(r["year"]) for r in entries} == set(range(2026, 2056))
            if mode == "B1214_ON":
                assert abs(sum(float(r["supplemental_issue"]) for r in entries if r["policy"] == "F")
                           - 36.49317475188692) < 1e-9
                page.select_option("#version", "B1212")
                assert page.locator("#annual tbody tr").count() == 30
            assert page.evaluate("innerWidth===390 && document.documentElement.scrollWidth===390")
            assert requests == [url] and not errors, (requests, errors)
            print(f"{mode}: Chromium {browser.version}, 390 CSS px, 30 displayed years, 90 CSV rows, offline")
            page.context.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worktree", type=Path)
    parser.add_argument("chromium", type=Path)
    args = parser.parse_args()
    main(args.worktree.resolve(), args.chromium.resolve())
