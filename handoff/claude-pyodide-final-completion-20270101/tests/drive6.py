"""Run the public page as a user would (click the button) in Chromium and keep the worker result.
usage: drive6.py <url of page> <tls port> <out dir> <policy> <growth>"""
import base64, json, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
url, tport, out, policy, growth = sys.argv[1:6]; out = Path(out); out.mkdir(parents=True, exist_ok=True)
HOOK = """
(() => {
  const Native = window.Worker; window.__done = null;
  const b64 = v => { let s = ''; for (let i = 0; i < v.length; i += 32768) s += String.fromCharCode.apply(null, v.subarray(i, i + 32768)); return btoa(s); };
  window.Worker = class extends Native { constructor(...a) { super(...a); this.addEventListener('message', ({data}) => {
    if (data.type === 'progress') { console.log(data.message); return; }
    const copy = {...data};
    if (data.files) copy.files = Object.fromEntries(Object.entries(data.files).map(([k, v]) => [k, b64(v)]));
    window.__done = copy; }); } };
})();
"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=[
        '--no-proxy-server', '--ignore-certificate-errors', '--no-sandbox',
        f'--host-resolver-rules=MAP cdn.jsdelivr.net 127.0.0.1:{tport},MAP files.pythonhosted.org 127.0.0.1:{tport},MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'])
    page = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True).new_page()
    errors = []
    page.on('console', lambda m: (out / 'console.log').open('a').write(m.text + '\n'))
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.add_init_script(HOOK)
    page.goto(url); page.wait_for_selector('#run:not([disabled])', timeout=30000)
    page.select_option('#policy', policy); page.select_option('#growth', growth); note = page.inner_text('#note')
    page.screenshot(path=str(out / 'before.png'), full_page=True)
    t = time.time(); page.click('#run')
    page.wait_for_function("window.__done !== null && !document.querySelector('#run').disabled", timeout=1500000, polling=1000)
    wall = time.time() - t
    res = page.evaluate('window.__done')
    files = res.pop('files', {})
    for name, data in files.items():
        q = out / 'files' / name; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(base64.b64decode(data))
    page.wait_for_timeout(500)
    if page.is_visible('#record'):
        with page.expect_download() as d: page.click('#record')
        d.value.save_as(str(out / 'record.json'))
    ui = dict(note=note, status=page.inner_text('#execution'), observed=page.inner_text('#observed'), wall_seconds=wall, page_errors=errors,
              browser=b.version)
    page.screenshot(path=str(out / 'after.png'), full_page=True)
    if page.is_visible('#export'):
        with page.expect_download() as d: page.click('#export')
        d.value.save_as(str(out / 'annual_download.csv'))
    res['ui'] = ui
    (out / 'result.json').write_text(json.dumps(res, ensure_ascii=False))
    r = res.get('result', {})
    print('error', res.get('type') == 'error' and res.get('message'), 'code', r.get('returncode'), 'complete', r.get('complete'), 'stop', r.get('stop'), 'err', r.get('error'), 'sec', r.get('seconds'), 'files', len(files))
    print(ui)
    b.close()
