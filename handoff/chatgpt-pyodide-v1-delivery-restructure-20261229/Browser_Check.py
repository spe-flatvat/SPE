"""Run production UI sequentially, save every raw CSV and record resource ownership."""
import argparse
import base64
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

TRACK = """(() => {
  const BaseWorker = Worker;
  const create = URL.createObjectURL.bind(URL);
  const revoke = URL.revokeObjectURL.bind(URL);
  const active = new Set();
  const urls = new Set();
  window.spe = {results: [], active, urls};
  window.Worker = class extends BaseWorker {
    constructor(...args) {
      super(...args);
      active.add(this);
      const start = performance.now();
      this.addEventListener("message", ({data}) => {
        if (data.type === "result" || data.type === "error") {
          const received = performance.now();
          queueMicrotask(() => spe.results.push({
            ...data, page_ms: received - start, display_ms: performance.now() - received
          }));
        }
      });
    }
    terminate() { active.delete(this); return super.terminate(); }
  };
  URL.createObjectURL = blob => { const url = create(blob); urls.add(url); return url; };
  URL.revokeObjectURL = url => { urls.delete(url); revoke(url); };
})();"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    parser.add_argument('output', type=Path)
    parser.add_argument('--browser', choices=['chromium', 'webkit'], default='chromium')
    parser.add_argument('--chrome')
    parser.add_argument('--once', action='store_true')
    parser.add_argument('--policy', choices=['SQ', 'F', 'N3'], default='SQ')
    parser.add_argument('--custom', action='store_true')

    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        options = {'executable_path': args.chrome, 'args': ['--no-sandbox']} if args.chrome else {}
        if os.getenv('SPE_TEST_PROXY'):
            options['args'] += ['--proxy-server=' + os.environ['SPE_TEST_PROXY'], '--ignore-certificate-errors']
        browser = getattr(playwright, args.browser).launch(**options)
        context = browser.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True)
        page = context.new_page()
        page.add_init_script(TRACK)
        page.goto(args.url)
        page.wait_for_function('!document.querySelector("#run").disabled')
        page.select_option('#policy', args.policy)
        if args.custom:
            if args.policy == 'SQ':
                parser.error('--custom is defined for F and N3')
            page.select_option('#risk', 'COMPOUND')
            page.fill('#growth', '-0.4' if args.policy == 'F' else '-0.3')
            page.select_option('#share', '75')
            if args.policy == 'F':
                page.select_option('#f-relief', 'T30')
            else:
                page.select_option('#n3-corporate', 'DIRECT20')
        lifecycle = []
        for run in range(1 if args.once else 2):
            page.click('#run')
            assert page.locator('#out').is_hidden()
            assert page.evaluate('spe.active.size') == 1
            assert page.evaluate('spe.urls.size') == 0
            page.wait_for_function('spe.results.length !== 0', timeout=2_400_000, polling=1000)
            metadata = page.evaluate('() => { const {files, ...rest} = spe.results[0]; return rest; }')
            target = args.output / str(run + 1)
            target.mkdir(exist_ok=True)
            key = metadata.get('result', {}).get('files', [])
            for name in key:
                payload = page.evaluate('''name => {
                  const bytes = spe.results[0].files[name];
                  let binary = "";
                  for (let i = 0; i < bytes.length; i += 8192)
                    binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
                  return btoa(binary);
                }''', name)
                (target / Path(name).name).write_bytes(base64.b64decode(payload))
            metadata['browser'] = browser.version
            metadata['url'] = args.url
            (target / 'Measurement.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
            assert metadata.get('result', {}).get('complete'), metadata.get('message', metadata.get('result', {}).get('error'))
            assert page.evaluate('spe.active.size') == 0
            assert page.locator('#rows tr').count() == 30
            page.evaluate('spe.results.length = 0')
            lifecycle.append({'run': run + 1, 'terminated': True, 'retained_urls': page.evaluate('spe.urls.size'),
                              'raw_files': len(key)})
            print(lifecycle[-1], flush=True)
        page.locator('details').filter(has_text='個別の生CSV').locator('summary').click()
        with page.expect_download() as pending:
            page.locator('#downloads button').first.click()
        saved = args.output / pending.value.suggested_filename
        pending.value.save_as(saved)
        assert saved.read_bytes() == (target / saved.name).read_bytes()
        page.click('#run')
        page.click('#stop')
        assert page.evaluate('spe.active.size') == 0
        assert page.evaluate('spe.urls.size') == 0
        assert page.locator('#out').is_hidden()
        assert saved.is_file()
        (args.output / 'Lifecycle.json').write_text(json.dumps(
            {'runs': lifecycle, 'download_verified': saved.name, 'cancelled': True}, indent=2))
        browser.close()


if __name__ == '__main__':
    main()
