import functools, http.server, sys, threading
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=sys.argv[1])); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-proxy-server', '--no-sandbox', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'])
    for w in (390, 1100):
        page = b.new_context(viewport={'width': w, 'height': 844}).new_page(); errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{srv.server_address[1]}/simulate/'); page.wait_for_selector('#run:not([disabled])', timeout=30000)
        page.screenshot(path=f'{sys.argv[2]}_{w}.png', full_page=True)
        page.click('#run'); page.wait_for_function("/^(実行停止|STOP)/.test(document.querySelector('#execution').textContent)", timeout=200000)
        print(w, 'overflow', page.evaluate('document.documentElement.scrollWidth - innerWidth'), 'errors', errors, '| without internet:', page.inner_text('#execution')[:160])
    b.close()
