// UI check.  node Code/ui_check.js [screenshot_dir]   (from the delivery root). Needs Playwright and Google Chrome.
// The CSVs are parsed here independently of build_ui.py and compared with what the page shows.
const fs = require('fs'), path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { pw = require('/opt/npm-tools/node_modules/playwright'); }
const csv = f => { const [h, ...r] = fs.readFileSync(f, 'utf8').trim().split('\n'); const k = h.split(','); return r.map(l => Object.fromEntries(l.split(',').map((v, i) => [k[i], v]))); };
const rows = csv('Data/Annual_Comparison_M24v.csv'), ctl = csv('Data/Control_M24u_Annual_M24v.csv');
const truth = {};
for (const r of rows) (truth[r.case] ||= {})[r.year] = r;
for (const r of ctl) if (r.case === 'URPQ') (truth['URPQ_M24u'] ||= {})[r.year] = r;
const shots = process.argv[2];
const out = []; const chk = (id, what, ok, note) => out.push([id, what, ok ? 'PASS' : 'FAIL', String(note).replace(/,/g, ';')]);
(async () => {
  const b = await pw.chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run'] });
  const page = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  const errors = [], requests = [];
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', q => { if (!q.url().startsWith('file:')) requests.push(q.url()); });
  await page.goto('file://' + path.resolve('UI/Comparison_M24v_Standalone.html'));
  const html = fs.readFileSync('UI/Comparison_M24v_Standalone.html', 'utf8');
  const ext = (html.match(/<(script|link|img|iframe)[^>]+(src|href)=["']https?:/g) || []).length;
  const init = await page.evaluate(() => ({ st: { ...__spe.st }, met: document.getElementById('met').value }));
  chk('UI1', 'initial view = SQ/F/N3 same conditions (full premium / REL / no pension revision / pro-rata)', init.st.prof === 'A' && init.st.ink === 'R' && init.st.pen === '0' && init.st.ord === 'P' && init.met === 'real_gdp', JSON.stringify(init));
  const metrics = await page.evaluate(() => __spe.D.metrics);
  const states = await page.evaluate(() => { const o = []; for (const prof of 'ABCT') for (const ink of 'RG') for (const pen of '0CA') for (const ord of 'PN') { const s = { prof, ink, pen, ord }; if (__spe.has(s)) o.push(s); } return o; });
  // UI2: embedded series = CSV for every case and metric
  const data = await page.evaluate(() => __spe.D.cases);
  let n = 0, bad = 0, missing = 0;
  for (const [c, ms] of Object.entries(data)) for (const [k, a] of Object.entries(ms)) a.forEach((v, i) => {
    const row = truth[c][2027 + i]; const raw = k === 'revision_pension' ? (row.revision_PEN || '0') : row[k];
    n++; if (v === null) { if (raw !== '' && raw !== undefined) bad++; else missing++; } else if (raw === '' || Math.abs(v - Number(raw)) > 6e-5) bad++; });
  chk('UI2', 'embedded values = CSV (missing stays missing; never zero-filled)', bad === 0, `${n} values; ${bad} differ; ${missing} missing`);
  // UI3-5: drive the real selectors; compare on-screen tables and SVG geometry with the CSV
  let cells = 0, cellBad = 0, pts = 0, ptBad = 0, views = 0;
  const num = s => s === '—' ? null : Number(s.replace(/,/g, ''));
  for (const [si, s] of states.entries()) {
    await page.evaluate(s => { Object.assign(__spe.st, s); __spe.draw(); }, s);
    const use = si === 0 ? metrics : metrics.filter((m, i) => i % 7 === si % 7);
    for (const m of use) for (const cum of m.kind === 'flow' ? ['0', '1'] : ['0']) for (const dif of ['0', '1']) {
      await page.selectOption('#met', m.key); if (m.kind === 'flow') await page.selectOption('#cum', cum); await page.selectOption('#dif', dif);
      views++;
      const shown = await page.evaluate(() => ({
        full: [...document.querySelectorAll('#full tr')].slice(1).map(tr => [...tr.cells].map(c => c.textContent)),
        head: [...document.querySelectorAll('#full th')].slice(1).map(c => c.textContent),
        paths: [...document.querySelectorAll('#chart path')].map(p => ({ pol: p.dataset.pol, d: p.getAttribute('d') })),
        ticks: [...document.querySelectorAll('#chart text[text-anchor="end"]')].map(t => [Number(t.textContent.replace(/,/g, '')), Number(t.getAttribute('y')) - 3.5]),
      }));
      const id = p => s.ord === 'N' ? (p === 'Q' ? 'URPQ_M24u' : 'K' + p + 'R0') : s.prof + p + s.ink + s.pen;
      const series = p => { let t = 0; return Array.from({ length: 29 }, (_, i) => { const r = truth[id(p)][2027 + i]; const raw = m.key === 'revision_pension' ? (r.revision_PEN || '0') : r[m.key]; if (raw === '' || raw === undefined) return null; t += Number(raw); return cum === '1' ? t : Number(raw); }); };
      const pols = dif === '1' ? ['F', 'N'] : ['Q', 'F', 'N'];
      const want = pols.map(p => { const a = series(p); if (dif === '0') return a; const q = series('Q'); return a.map((v, i) => v === null || q[i] === null ? null : v - q[i]); }).filter(a => a.some(v => v !== null));
      want.forEach((a, j) => a.forEach((v, i) => { cells++; const x = num(shown.full[i][j + 1]); if (v === null ? x !== null : x === null || Math.abs(x - v) > 0.0061 + Math.abs(v) * 1e-7 + (cum === '1' ? 2e-3 : 0)) cellBad++; }));
      if (shown.paths.length && shown.ticks.length >= 2) {
        const [v0, y0] = shown.ticks[0], [v1, y1] = shown.ticks[shown.ticks.length - 1];
        const val = y => v0 + (y - y0) * (v1 - v0) / (y1 - y0), tol = Math.abs((v1 - v0) / (y1 - y0)) * 0.02 + 5e-3;
        shown.paths.forEach((p, j) => { const c = p.d.split(/[ML]/).filter(Boolean).map(t => t.trim().split(' ').map(Number)); const a = want[j].filter(v => v !== null); if (c.length !== a.length) { ptBad++; return; } c.forEach(([, y], i) => { pts++; if (Math.abs(val(y) - a[i]) > tol) ptBad++; }); });
      }
    }
  }
  chk('UI3', 'year table on screen = CSV (values; cumulative; policy minus SQ)', cellBad === 0, `${views} views; ${states.length} condition sets; ${cells} cells; ${cellBad} differ`);
  chk('UI4', 'graph line vertices, read back through the axis, = CSV', ptBad === 0, `${pts} points; ${ptBad} differ`);
  // summary table totals
  await page.evaluate(() => { Object.assign(__spe.st, { prof: 'A', ink: 'R', pen: '0', ord: 'P' }); __spe.draw(); });
  await page.selectOption('#met', 'real_gdp'); await page.selectOption('#dif', '0');
  const sum = await page.evaluate(() => [...document.querySelectorAll('#summary tr')].slice(1).map(tr => [...tr.cells].map(c => c.textContent)));
  const comp = csv('Data/Comparison_Cumulative_M24v.csv'); const keys = ['real_gdp_sum', 'nominal_gdp_sum', 'household_consumption_sum', 'household_disposable_income_sum', 'tax_all_to_government_sum', 'premium_household_sum', 'premium_employer_sum', 'patient_charge_sum', 'benefit_total_sum', 'public_funding_sum', 'business_investment_sum', 'exports_sum', 'row_old_claims_paid_total_sum', 'fund_deposits_2055', 'fund_unpaid_2055', 'government_debt_2055', 'government_unpaid_2055', 'row_export_claims_close_2055'];
  let sb = 0; sum.forEach((r, i) => ['AQR0', 'AFR0', 'ANR0'].forEach((c, j) => { const v = Number(comp.find(x => x.case === c)[keys[i]]); if (Math.abs(num(r[j + 1]) - v) > 0.051) sb++; }));
  chk('UI5', 'summary table = cumulative CSV', sb === 0 && sum.length === keys.length, `${sum.length} rows; ${sb} differ`);
  const stage = await page.evaluate(() => [...document.querySelectorAll('#stage tr')].length);
  chk('UI6', 'stage table has every stage', stage === 11, stage - 1);
  const layout = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, vw: window.innerWidth }));
  chk('UI7', 'no horizontal page overflow at 390 px (wide tables scroll inside their card)', layout.sw <= layout.vw, `${layout.sw}/${layout.vw}`);
  await page.locator('#chart').dispatchEvent('pointerdown', { clientX: 120, clientY: 300 });
  const readout = await page.textContent('#readout');
  chk('UI8', 'pointer on the graph shows the year readout', /^20\d\d年/.test(readout), readout);
  // a combination that was not computed is relabelled and never drawn as zero
  await page.selectOption('#prof', 'T'); const after = await page.evaluate(() => ({ ...__spe.st, has: __spe.has(__spe.st) }));
  await page.selectOption('#prof', 'B'); const after2 = await page.evaluate(() => ({ ...__spe.st, has: __spe.has(__spe.st) }));
  chk('UI9', 'selecting a profile with no such pension/order combination moves to a computed one', after.has && after2.has && after2.pen !== '0', JSON.stringify(after2));
  if (shots) {
    await page.selectOption('#prof', 'A'); await page.selectOption('#pen', '0'); await page.selectOption('#met', 'household_consumption');
    await page.screenshot({ path: shots + '/ui_top.png' });
    await page.selectOption('#ord', 'N'); await page.screenshot({ path: shots + '/ui_name_order.png' });
    await page.selectOption('#ord', 'P'); await page.screenshot({ path: shots + '/ui_full.png', fullPage: true });
    await page.emulateMedia({ colorScheme: 'dark' }); await page.screenshot({ path: shots + '/ui_dark.png' });
  }
  chk('UI10', 'no script error or warning; no network request; no external resource', errors.length === 0 && requests.length === 0 && ext === 0, `errors ${errors.length} requests ${requests.length} ${errors.slice(0, 2).join(' | ')}`);
  await b.close();
  fs.writeFileSync('Results/UI_Checks.csv', 'id,check,status,note\n' + out.map(r => r.join(',')).join('\n') + '\n');
  for (const r of out) console.log(r[2], r[0], r[3]);
})();
