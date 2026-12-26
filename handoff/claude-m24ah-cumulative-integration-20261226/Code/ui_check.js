// node Code/ui_check.js [screenshot_dir]   (from the delivery root). Needs Playwright and Google Chrome. Self-check, not independent verification.
const fs = require('fs'), path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { pw = require('/opt/npm-tools/node_modules/playwright'); }
const csv = f => { const [h, ...r] = fs.readFileSync(f, 'utf8').trim().split(/\r?\n/); const k = h.split(','); return r.map(l => Object.fromEntries(l.split(',').map((v, i) => [k[i], v]))); };
const truth = {};
for (const r of csv('Data/Annual_Comparison.csv')) (truth[r.case] ||= {})[r.year] = r;
const file = 'UI/Comparison_M24ah_Standalone.html', shots = process.argv[2];
const out = []; const chk = (id, what, ok, note) => out.push([id, what, ok ? 'PASS' : 'FAIL', String(note).replace(/[,\n]/g, ';')]);
const num = s => s === '—' ? null : Number(s.replace(/,/g, ''));
(async () => {
  const b = await pw.chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run'] });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, offline: true });
  const page = await ctx.newPage(); const errors = [], requests = [];
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', q => { if (!q.url().startsWith('file:')) requests.push(q.url()); });
  await page.goto('file://' + path.resolve(file));
  const html = fs.readFileSync(file, 'utf8');
  const ext = (html.match(/<(script|link|img|iframe)[^>]+(src|href)=["']https?:/g) || []).length;
  const D = await page.evaluate(() => __spe.D);
  const init = await page.evaluate(() => ({ ...__spe.st, legend: document.getElementById('legend').textContent }));
  chk('UI1', 'initial view = integrated SQ/F/N3; annual; level', init.sc === 'main' && init.cum === '0' && init.dif === '0' && init.legend === 'SQFN3', JSON.stringify(init));
  let lens = 0, vals = 0, bad = 0, miss = 0;
  for (const [c, ms] of Object.entries(D.series)) for (const m of D.metrics) {
    const a = ms[m.key]; if (!a || a.length !== D.years.length) { lens++; continue; }
    const mult = m.unit === '%' ? 100 : m.unit === '万人' ? 1e-4 : 1;
    a.forEach((v, i) => { const raw = truth[c][D.years[i]][m.key]; vals++;
      if (v === null) { if (raw !== '' && raw !== undefined) bad++; else miss++; } else if (raw === '' || raw === undefined || Math.abs(v - Number(raw) * mult) > 6e-5) bad++; });
  }
  const need = new Set(D.scenarios.flatMap(s => Object.values(s.cases)));
  chk('UI2', 'JSON complete: every scenario case and metric present; array length = 29', lens === 0 && [...need].every(c => D.series[c]) && D.years.length === 29, `${Object.keys(D.series).length} cases; ${D.metrics.length} metrics; ${lens} wrong`);
  chk('UI3', 'embedded values = CSV (missing stays missing)', bad === 0, `${vals} values; ${bad} differ; ${miss} missing`);
  let cells = 0, cellBad = 0, pts = 0, ptBad = 0, views = 0;
  for (const s of D.scenarios) for (const m of D.metrics) for (const cum of m.kind === 'flow' ? ['0', '1'] : ['0']) for (const dif of ['0', '1']) {
    await page.selectOption('#sc', s.key); await page.selectOption('#met', m.key); if (m.kind === 'flow') await page.selectOption('#cum', cum); await page.selectOption('#dif', dif); views++;
    const shown = await page.evaluate(() => ({
      full: [...document.querySelectorAll('#full tr')].slice(1).map(tr => [...tr.cells].map(c => c.textContent)),
      paths: [...document.querySelectorAll('#chart path')].map(p => p.getAttribute('d')),
      ticks: [...document.querySelectorAll('#chart text[text-anchor="end"]')].map(t => [Number(t.textContent.replace(/,/g, '')), Number(t.getAttribute('y')) - 3.5]) }));
    const mult = m.unit === '%' ? 100 : m.unit === '万人' ? 1e-4 : 1;
    const series = p => { let t = 0; return D.years.map(y => { const raw = truth[s.cases[p]][y][m.key]; if (raw === '' || raw === undefined) return null; const v = Number(raw) * mult; t += v; return cum === '1' ? t : v; }); };
    const want = (dif === '1' ? ['F', 'N3'] : ['SQ', 'F', 'N3']).map(p => { const a = series(p); if (dif === '0') return a; const q = series('SQ'); return a.map((v, i) => v === null || q[i] === null ? null : v - q[i]); });
    const dg = Math.max(m.digits, 1), tol = 0.5 * 10 ** -dg + 2e-3;
    want.forEach((a, j) => a.forEach((v, i) => { cells++; const x = num(shown.full[i][j + 1]); if (v === null ? x !== null : x === null || Math.abs(x - v) > tol + Math.abs(v) * 1e-7) cellBad++; }));
    const [v0, y0] = shown.ticks[0], [v1, y1] = shown.ticks[shown.ticks.length - 1];
    const val = y => v0 + (y - y0) * (v1 - v0) / (y1 - y0), ptol = Math.abs((v1 - v0) / (y1 - y0)) * 0.02 + 5e-3;
    shown.paths.forEach((p, j) => { const c = p.split(/[ML]/).filter(Boolean).map(t => t.trim().split(' ').map(Number)); const a = want[j].filter(v => v !== null); if (c.length !== a.length) { ptBad++; return; } c.forEach(([, y], i) => { pts++; if (Math.abs(val(y) - a[i]) > ptol) ptBad++; }); });
  }
  chk('UI4', 'year table = CSV (all scenarios x metrics; cumulative; minus SQ)', cellBad === 0, `${views} views; ${cells} cells; ${cellBad} differ`);
  chk('UI5', 'line vertices read back through the axis = CSV', ptBad === 0, `${pts} points; ${ptBad} differ`);
  await page.selectOption('#sc', 'main'); await page.selectOption('#met', 'real_gdp_constant_price'); await page.selectOption('#cum', '0').catch(() => {}); await page.selectOption('#dif', '0');
  let sb = 0, sn = 0;
  for (const per of ['2045', '2055', 'cum']) {
    await page.selectOption('#per', per);
    const rows = await page.evaluate(() => [...document.querySelectorAll('#summary tr')].slice(1).map(tr => [...tr.cells].map(c => c.textContent)));
    rows.forEach((r, i) => { const m = D.metrics[i], mult = m.unit === '%' ? 100 : m.unit === '万人' ? 1e-4 : 1; ['SQ', 'F', 'N3'].forEach((c, j) => {
      let v; if (per === 'cum') v = m.kind === 'flow' ? Object.values(truth[c]).reduce((s, x) => s + Number(x[m.key]), 0) * mult : null; else v = truth[c][per][m.key] === '' ? null : Number(truth[c][per][m.key]) * mult;
      sn++; const x = num(r[j + 1]); if (v === null ? x !== null : x === null || Math.abs(x - v) > 0.5 * 10 ** -m.digits + 2e-3) sb++; }); });
  }
  chk('UI6', 'summary table 2045/2055/cumulative = CSV', sb === 0, `${sn} cells; ${sb} differ`);
  const lay = [];
  for (const w of [320, 390, 820]) { await page.setViewportSize({ width: w, height: 844 }); const x = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]); lay.push(x); }
  chk('UI7', 'no page-level horizontal overflow at 320/390/820 px (wide tables scroll inside cards)', lay.every(([s, v]) => s <= v), lay.map(x => x.join('/')).join(' '));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('#chart').scrollIntoViewIfNeeded(); const box = await page.locator('#chart').boundingBox();
  await page.mouse.move(box.x + box.width * 0.4, box.y + box.height * 0.5);
  const ro = await page.textContent('#readout'); chk('UI8', 'pointer on the graph shows the year readout', /^20\d\d年/.test(ro) && !ro.startsWith('2055'), ro);
  if (shots) {
    await page.goto('file://' + path.resolve(file)); await page.screenshot({ path: shots + '/ui_top.png' });
    await page.screenshot({ path: shots + '/ui_full.png', fullPage: true });
    await page.selectOption('#met', 'government_debt'); await page.emulateMedia({ colorScheme: 'dark' }); await page.screenshot({ path: shots + '/ui_dark.png' });
  }
  chk('UI9', 'loads and runs offline: no script error; no network request; no external resource', errors.length === 0 && requests.length === 0 && ext === 0, `errors ${errors.length} requests ${requests.length} external ${ext} ${errors.slice(0, 2).join(' | ')}`);
  await b.close();
  fs.writeFileSync('Results/UI_Checks.csv', 'id,check,status,note\n' + out.map(r => r.join(',')).join('\n') + '\n');
  for (const r of out) console.log(r[2], r[0], r[3]);
})();
