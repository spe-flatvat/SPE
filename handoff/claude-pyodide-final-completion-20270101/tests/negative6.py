"""Negative tests of the public delivery: each mutated copy of the public root must stop without a result.
usage: negative6.py <built site root> <cache> <tls dir> <work dir> — only the tests touched by the six-case change"""
import functools, hashlib, http.server, json, shutil, ssl, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
site, cache, tls, work = map(Path, sys.argv[1:5])
MIME = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'application/javascript', '.json': 'application/json', '.wasm': 'application/wasm'}
class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = MIME
    def log_message(self, *a): pass
def cdn(folder):
    class CDN(Quiet):
        def translate_path(self, p): return str(folder / p.split('?')[0].rsplit('/', 1)[-1])
        def end_headers(self): self.send_header('Access-Control-Allow-Origin', '*'); super().end_headers()
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), CDN)
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(tls / 'cert.pem', tls / 'key.pem'); s.socket = c.wrap_socket(s.socket, server_side=True)
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s
def flip(p):
    b = bytearray(p.read_bytes()); b[len(b) // 2] ^= 1; p.write_bytes(bytes(b))
def load(p): return json.loads(p.read_text())
def save(p, v): p.write_text(json.dumps(v, ensure_ascii=False, separators=(',', ':')) + '\n')
def reseal(d, *names):
    r = load(d / 'release.json')
    for n in names:
        b = (d / n).read_bytes(); r['files'][n] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    save(d / 'release.json', r)
A = 'a6387536959966f1e5a027286065fcb9355439e5/handoff/chatgpt-sq-common-fiscal-20261126/Diagnostics.csv'
AGENT = 'd8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate/Runtime/bank_cb/AgentYear.py'
def corrupt(d, c): flip(d / 'sources' / A)
def missing(d, c): (d / 'sources' / A).unlink()
def truncated(d, c): p = d / 'sources' / A; p.write_bytes(p.read_bytes()[:-1])
def unregistered(d, c):
    j = load(d / 'public-assets.json'); del j['files']['git-blobs/' + A]; save(d / 'public-assets.json', j); reseal(d, 'public-assets.json')
def ledger_mix(d, c):
    j = load(d / 'public-assets.json'); j['files']['git-blobs/' + A]['bytes'] += 1; save(d / 'public-assets.json', j)
def derived_mix(d, c):
    (d / 'derived' / AGENT).write_bytes((d / 'derived' / AGENT).read_bytes() + b'\n')
def engine_mix(d, c):
    j = load(d / 'derived.json'); j['engine'] = '0' * 40; save(d / 'derived.json', j); reseal(d, 'derived.json')
def release_mix(d, c): pass
def runtime_corrupt(d, c): flip(c / 'python_stdlib.zip')
def settings(d, c):
    j = load(d / 'launch-sq.json'); j['env']['SPE_AC_GROWTH'] = '-0.005'; save(d / 'launch-sq.json', j); reseal(d, 'launch-sq.json')
def settings_f(d, c):  # policy F selected, but its settings file carries another policy
    j = load(d / 'launch-zero-f.json'); j['env']['SPE_NATIVE_TAX_POLICY'] = 'SQ'; save(d / 'launch-zero-f.json', j); reseal(d, 'launch-zero-f.json')
def unlisted_case(d, c): pass
def spec_swap(d, c):  # settings replaced without resealing the release
    (d / 'launch-zero-f.json').write_bytes((d / 'launch-sq.json').read_bytes())
cases = [settings, settings_f, unlisted_case, spec_swap, corrupt]
results = []
with sync_playwright() as p:
    for case in cases:
        name = case.__name__; d = work / name / 'site'; shutil.copytree(site, d)
        store = cache
        if case is runtime_corrupt:
            store = work / name / 'cache'; shutil.copytree(cache, store)
        case(d / 'simulate', store)
        web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(d)))
        threading.Thread(target=web.serve_forever, daemon=True).start()
        c = cdn(store); tp = c.server_address[1]
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-proxy-server', '--ignore-certificate-errors', '--no-sandbox',
            f'--host-resolver-rules=MAP cdn.jsdelivr.net 127.0.0.1:{tp},MAP files.pythonhosted.org 127.0.0.1:{tp},MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'])
        page = b.new_context().new_page()
        page.goto(f'http://127.0.0.1:{web.server_address[1]}/simulate/'); page.wait_for_selector('#run:not([disabled])', timeout=30000)
        if case is release_mix:  # the release changes between page load and the worker's own check
            page.route('**/release.json', lambda route: route.continue_())
            page.evaluate("""() => { const N = window.Worker; window.Worker = class extends N { postMessage(m) { super.postMessage({...m, releaseId: '0'.repeat(64)}); } }; }""")
        if case in (settings_f, spec_swap): page.select_option('#policy', 'F')
        if case is unlisted_case:
            page.evaluate("""() => { const N = window.Worker; window.Worker = class extends N { postMessage(m) { super.postMessage({...m, caseId: 'ZERO_X'}); } }; }""")
        page.click('#run')
        page.wait_for_function("/^(実行停止|STOP|中断|30年の)/.test(document.querySelector('#execution').textContent)", timeout=600000)
        status = page.inner_text('#execution'); observed = page.inner_text('#observed'); link = page.is_visible('#export')
        ok = status.startswith(('実行停止', 'STOP')) and not observed and not link
        results.append(dict(case=name, stopped=ok, status=status[:260])); print(name, 'PASS' if ok else 'FAIL', status[:220], flush=True)
        b.close(); web.shutdown(); c.shutdown(); shutil.rmtree(work / name)
    # cancel during a normal run
    web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(site))); threading.Thread(target=web.serve_forever, daemon=True).start()
    c = cdn(cache); tp = c.server_address[1]
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-proxy-server', '--ignore-certificate-errors', '--no-sandbox',
        f'--host-resolver-rules=MAP cdn.jsdelivr.net 127.0.0.1:{tp},MAP files.pythonhosted.org 127.0.0.1:{tp},MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'])
    page = b.new_context().new_page(); page.goto(f'http://127.0.0.1:{web.server_address[1]}/simulate/'); page.wait_for_selector('#run:not([disabled])')
    page.click('#run'); page.wait_for_function("document.querySelector('#execution').textContent.startsWith('30年')", timeout=300000); page.click('#stop')
    status = page.inner_text('#execution'); ok = status.startswith('中断') and page.is_enabled('#run') and not page.is_visible('#export')
    results.append(dict(case='cancel', stopped=ok, status=status)); print('cancel', 'PASS' if ok else 'FAIL', status)
    b.close(); web.shutdown(); c.shutdown()
(work / 'negative.json').write_text(json.dumps(results, ensure_ascii=False, indent=1) + '\n')
