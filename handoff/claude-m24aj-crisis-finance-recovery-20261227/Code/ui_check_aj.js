// node Code/ui_check_aj.js DELIVERY_DIR [screenshot_dir]. Needs Playwright and Google Chrome. Self-check, not independent verification.
const fs = require('fs'), path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { pw = require('/opt/npm-tools/node_modules/playwright'); }
const [root, shots] = process.argv.slice(2);
const csv = f => { const [h, ...r] = fs.readFileSync(f, 'utf8').trim().split(/\r?\n/); const k = h.split(','); return r.map(l => Object.fromEntries(l.split(',').map((v, i) => [k[i], v]))); };
const truth = {};
for (const r of csv(path.join(root, 'Data/Annual_Comparison.csv'))) ((truth[r.scenario + '|' + r.variant + '|' + r.policy] ||= {})[r.year] = r);
const MAP = {}; for (const s of ['BG', 'TW', 'NK', 'CP']) { MAP[s] = [s, 'K']; MAP[s + '_AI'] = [s, 'M24ai']; }
MAP.NONE = ['NONE', 'K']; MAP.PS_CP = ['CP', 'PS075'];
for (const s of ['TW', 'NK', 'CP']) MAP['FZ_' + s] = [s, 'FZ'];
for (const s of ['NK', 'CP']) { MAP['DIV_' + s] = [s, 'DIV_ONLY']; MAP['FUND_' + s] = [s, 'FUNDED_ONLY']; }
const file = path.join(root, 'UI/Comparison_M24aj_Standalone.html');
const out = []; const chk = (id, what, ok, note) => out.push([id, what, ok ? 'PASS' : 'FAIL', String(note).replace(/[,\n]/g, ';')]);
(async () => {
  const b = await pw.chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run'] });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, offline: true });
  const page = await ctx.newPage(); const errors = [], requests = [];
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', q => { if (!q.url().startsWith('file:')) requests.push(q.url()); });
  await page.goto('file://' + path.resolve(file));
  const D = await page.evaluate(() => __spe.D);
  let n = 0, bad = 0, keys = 0;
  for (const [k, ms] of Object.entries(D.series)) {
    const i = k.lastIndexOf('_'), scen = k.slice(0, i), p = k.slice(i + 1); if (!MAP[scen]) continue;
    keys++; const t = truth[MAP[scen][0] + '|' + MAP[scen][1] + '|' + p];
    for (const m of D.metrics) ms[m.key].forEach((v, j) => {
      const raw = t[D.years[j]][m.key]; const x = raw === '' || raw === undefined ? null : Number(raw) * (m.key === 'consumption_deflator' ? 100 : m.key === 'employed_persons' ? 1e-4 : 1);
      n++; if (v === null || x === null ? v !== x : Math.abs(v - x) > 6e-6 * Math.max(1, Math.abs(v))) bad++;
    });
  }
  chk('UI1', 'embedded M24aj and M24ai-setting values = Data CSV (missing stays missing)', bad === 0 && keys > 40, `${keys} series; ${n} values; ${bad} differ`);
  let views = 0, overflow = 0, emptyTables = 0;
  for (const s of D.scenarios) {
    await page.selectOption('#sc', s.key);
    for (const dif of ['0', '1', '2', '3', '4']) for (const m of D.metrics) {
      const r = await page.evaluate(([met, d]) => { Object.assign(__spe.st, { met, dif: d, cum: '0' }); __spe.draw();
        return { over: document.documentElement.scrollWidth > window.innerWidth + 1, rows: document.querySelectorAll('#full tr').length, cons: document.querySelectorAll('#cons tr').length }; }, [m.key, dif]);
      views++; if (r.over) overflow++; if (r.rows !== 30 || r.cons < (s.group === 'psens' ? 1 : 2)) emptyTables++;   // M24ah peace sensitivities show one pointer row
    }
  }
  chk('UI2', 'every scenario x metric x view renders at 390px without page overflow or missing table', overflow === 0 && emptyTables === 0, `${views} views; ${overflow} overflow; ${emptyTables} missing`);
  const strictCsv = csv(path.join(root, 'Data/Strict_Runs.csv'));
  const strict = await page.evaluate(() => [...document.querySelectorAll('#strict tr')].slice(1).map(tr => [...tr.cells].map(c => c.textContent)));
  const stops = strictCsv.filter(r => r.result === 'STOP').length, shown = strict.flat().filter(t => t.includes('停止')).length;
  chk('UI3', 'strict-run table shows every stop (no value filled in)', strict.length === 4 && stops === shown, `csv ${stops}; shown ${shown}`);
  chk('UI4', 'no console error or warning; no network request', errors.length === 0 && requests.length === 0, `${errors.length} errors; ${requests.length} requests; ${errors.slice(0, 2).join(' / ')}`);
  if (shots) {
    fs.mkdirSync(shots, { recursive: true });
    await page.selectOption('#sc', 'CP'); await page.evaluate(() => { Object.assign(__spe.st, { met: 'real_gdp', dif: '3', cum: '0' }); __spe.draw(); });
    await page.screenshot({ path: path.join(shots, 'ui_top.png') }); await page.screenshot({ path: path.join(shots, 'ui_full.png'), fullPage: true });
  }
  await b.close();
  fs.writeFileSync(path.join(root, 'Results/UI_Checks.csv'), 'id,check,result,value\n' + out.map(r => r.join(',')).join('\n') + '\n');
  console.log(out.map(r => r.join(' | ')).join('\n'));
})();
