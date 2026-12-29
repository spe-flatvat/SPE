"""Exercise the intermediate form without solving any additional scenario."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
from Browser_Check import TRACK


class Fixture(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/public/simulate/runtime-lock.json":
            payload = b"{}"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            super().do_GET()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("chrome")
    args = parser.parse_args()
    handler = partial(Fixture, directory=str(args.root))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as p:
        Thread(target=server.serve_forever, daemon=True).start()
        options = ["--no-sandbox"]
        if proxy := os.getenv("SPE_TEST_PROXY"):
            options += ["--proxy-server=" + proxy, "--ignore-certificate-errors"]
        with p.chromium.launch(executable_path=args.chrome, args=options) as browser:
            page = browser.new_page()
            page.add_init_script(TRACK)
            page.goto(f"http://127.0.0.1:{server.server_port}/public/simulate/")
            page.wait_for_function("!!navigator.serviceWorker.controller")
            page.wait_for_function("!document.querySelector('#run').disabled")
            assert page.evaluate("spe.active.size") == 0
            page.evaluate("() => {document.querySelector('#run').click(); queueMicrotask(() => document.querySelector('#stop').click());}")
            page.wait_for_function("document.querySelector('#status').textContent.includes('中断')")
            assert page.evaluate("spe.active.size === 0 && spe.urls.size === 0")
            for i in (1, 2):
                page.click("#run")
                page.wait_for_function("n => spe.results.length === n", arg=i)
                assert page.evaluate("spe.results.at(-1).type") == "error"
                assert page.evaluate("spe.active.size === 0 && spe.urls.size === 0")
            print(json.dumps({"cancel": "pass", "locked_asset_failure": "pass",
                              "retry_after_error": "pass", "workers_after": 0, "urls_after": 0}))


if __name__ == "__main__":
    main()
