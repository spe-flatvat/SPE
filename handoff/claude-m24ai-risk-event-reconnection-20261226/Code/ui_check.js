// node Code/ui_check.js DELIVERY_DIR M24AH_DELIVERY_DIR [screenshot_dir]. Needs Playwright and Google Chrome. Self-check, not independent verification.
const fs = require('fs'), path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { pw = require('/opt/npm-tools/node_modules/playwright'); }
const [root, old, shots] = process.argv.slice(2);
const csv = f => { const [h, ...r] = fs.readFileSync(f, 'utf8').trim().split(/\r?\n/); const k = h.split(','); return r.map(l => Object.fromEntries(l.split(',').map((v, i) => [k[i], v]))); };
const COL = { real_gdp: 'real_gdp_constant_price', consumption_volume: 'household_consumption_volume', consumption_nominal: 'household_consumption_nominal',
  household_cash_income: 'household_cash_disposable', household_deposit: 'household_deposit_end', social_contributions: 'social_contributions_accrued',
  government_net_debt: 'government_net_debt_of_deposit', government_unpaid: 'government_unpaid_end', government_deposit: 'government_deposit_end',
  government_bond_issuance: 'bond_new_issuance', government_interest: 'interest_paid_government', investment_real: 'formation_real',
  row_unpaid: 'row_unpaid_payable_close', unpaid_all_sectors: 'unpaid_claims_close_all_sectors' };
const truth = {};   // series key -> year -> metric -> number | null
const nz = v => v === undefined || v === '' ? null : Number(v);
for (const r of csv(path.join(root, 'Data/Annual_Comparison.csv'))) ((truth[r.scenario + '_' + r.policy] ||= {})[r.year] = Object.fromEntries(Object.entries(r).map(([k, v]) => [k, nz(v)])));
for (const r of csv(path.join(old, 'Data/Annual_Comparison.csv'))) {
  const o = {}; const g = k => nz(r[k]);
  for (const k of ['capacity', 'nominal_gdp', 'government_debt', 'capital_close', 'firm_investment_nominal', 'employed_persons']) o[k] = g(k);
  for (const [k, s] of Object.entries(COL)) o[k] = g(s);
  o.consumption_deflator = g('household_consumption_nominal') / g('household_consumption_volume');
  o.household_cash_income_real = g('household_cash_disposable') / o.consumption_deflator;
  o.tax_total = g('income_tax_accrued') + g('consumption_tax_accrued') + g('corporate_tax_accrued') + g('other_tax_accrued');
  o.government_investment_nominal = null; o.fin_sector_cash = null;
  (truth['H_' + r.case] ||= {})[r.year] = o;
}
const file = path.join(root, 'UI/Comparison_M24ai_Standalone.html');
const out = []; const chk = (id, what, ok, note) => out.push([id, what, ok ? 'PASS' : 'FAIL', String(note).replace(/[,\n]/g, ';')]);
const num = s => s === '—' ? null : Number(s.replace(/,/g, ''));
const mult = m => m.key === 'consumption_deflator' ? 100 : m.key === 'employed_persons' ? 1e-4 : 1;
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
  const init = await page.evaluate(() => ({ ...__spe.st, legend: document.getElementById('legend').textContent, ev: document.getElementById('evcard').hidden,
    bands: document.querySelectorAll('#chart rect[data-band]').length, sel: document.getElementById('sc').selectedOptions[0].textContent }));
  chk('UI1', 'initial view = peacetime SQ/F/N3; annual; level; no event card or band', init.sc === 'NONE' && init.cum === '0' && init.dif === '0' && init.legend === 'SQFN3' && init.ev && init.bands === 0, JSON.stringify(init));
  let bad = 0, vals = 0, miss = 0, len = 0;
  for (const [key, ms] of Object.entries(D.series)) for (const m of D.metrics) {
    const a = ms[m.key]; if (!a || a.length !== 29) { len++; continue; }
    a.forEach((v, i) => { vals++; const raw = truth[key][D.years[i]][m.key]; if (v === null || raw === null) { if (v !== raw) bad++; else miss++; } else if (Math.abs(v - raw * mult(m)) > 6e-6 * Math.max(1, Math.abs(v))) bad++; });
  }
  chk('UI2', 'embedded values = CSV (missing stays missing; no zero fill)', bad === 0 && len === 0, `${Object.keys(D.series).length} series; ${vals} values; ${bad} differ; ${miss} missing`);
  // every scenario x metric x view mode x period handling, read back from the year table and the line vertices
  let views = 0, cells = 0, cellBad = 0, pts = 0, ptBad = 0, bandBad = 0;
  for (const s of D.scenarios) {
    await page.selectOption('#sc', s.key);
    const event = s.group === 'main' || s.group === 'sens';
    for (const dif of ['0', '1', '2', '3', '4']) {
      if (dif === '1' && !s.cases.SQ) continue;
      if ((dif === '2' || dif === '3' || dif === '4') && !event) continue;
      if (dif === '4' && s.key === 'BG') continue;
      for (const m of D.metrics) for (const cum of m.kind === 'flow' && dif !== '3' ? ['0', '1'] : ['0']) {
        const shown = await page.evaluate(([met, c, d]) => { Object.assign(__spe.st, { met, cum: c, dif: d }); __spe.draw();
          return { st: { ...__spe.st },
            full: [...document.querySelectorAll('#full tr')].slice(1).map(tr => [...tr.cells].map(x => x.textContent)),
            paths: [...document.querySelectorAll('#chart path')].map(p => p.getAttribute('d')),
            bands: document.querySelectorAll('#chart rect[data-band]').length,
            ticks: [...document.querySelectorAll('#chart text[text-anchor="end"]')].map(t => [Number(t.textContent.replace(/,/g, '')), Number(t.getAttribute('y')) - 3.5]) }; }, [m.key, cum, dif]);
        views++;
        if (shown.st.dif !== dif) { cellBad++; continue; }
        const series = (key) => { let t = 0, gap = false; return D.years.map(y => { const raw = truth[key][y][m.key]; if (raw === null) { gap = true; return null; } const v = raw * mult(m); t += v; return cum === '1' ? (gap ? null : t) : v; }); };
        const P = ['SQ', 'F', 'N3'].filter(p => s.cases[p] && !(dif === '1' && p === 'SQ'));
        const want = P.map(p => { const a = series(s.cases[p]); if (dif === '0') return a;
          const q = series(dif === '1' ? s.cases.SQ : (dif === '4' ? 'BG' : 'NONE') + '_' + p);
          return a.map((v, i) => v === null || q[i] === null ? null : dif === '3' ? (Math.abs(q[i]) < 1e-6 ? null : (v / q[i] - 1) * 100) : v - q[i]); });
        const dg = Math.max(dif === '3' ? 2 : m.digits, 1), tol = 0.5 * 10 ** -dg;
        want.forEach((a, j) => a.forEach((v, i) => { cells++; const x = num(shown.full[i][j + 1]); if (v === null ? x !== null : x === null || Math.abs(x - v) > tol + 2e-5 + Math.abs(v) * 1e-6) cellBad++; }));
        if (!want.some(a => a.some(v => v !== null))) continue;
        if (shown.bands !== s.bands.length) bandBad++;
        const [v0, y0] = shown.ticks[0], [v1, y1] = shown.ticks[shown.ticks.length - 1];
        const val = y => v0 + (y - y0) * (v1 - v0) / (y1 - y0), ptol = Math.abs((v1 - v0) / (y1 - y0)) * 0.02 + 5e-3;
        shown.paths.forEach((p, j) => { const c = p.split(/[ML]/).filter(Boolean).map(t => t.trim().split(' ').map(Number)); const a = want[j].filter(v => v !== null); if (c.length !== a.length) { ptBad++; return; } c.forEach(([, y], i) => { pts++; if (Math.abs(val(y) - a[i]) > ptol) ptBad++; }); });
      }
    }
  }
  chk('UI3', 'year table = CSV for every scenario / metric / view (level; minus SQ; minus peace; % of peace; minus background) and cumulative', cellBad === 0, `${views} views; ${cells} cells; ${cellBad} differ`);
  chk('UI4', 'line vertices read back through the axis = CSV', ptBad === 0, `${pts} points; ${ptBad} differ`);
  chk('UI5', 'event bands drawn only for event conditions', bandBad === 0, `${views} views; ${bandBad} wrong`);
  // summary table
  let sb = 0, sn = 0;
  for (const s of D.scenarios) for (const per of ['2045', '2055', 'cum']) {
    await page.evaluate(() => { Object.assign(__spe.st, { dif: '0', cum: '0' }); });
    await page.selectOption('#sc', s.key); await page.selectOption('#per', per);
    const rows = await page.evaluate(() => [...document.querySelectorAll('#summary tr')].slice(1).map(tr => [...tr.cells].map(c => c.textContent)));
    const P = ['SQ', 'F', 'N3'].filter(p => s.cases[p]);
    rows.forEach((r, i) => { const m = D.metrics[i]; P.forEach((p, j) => { const t = truth[s.cases[p]];
      let v; if (per === 'cum') { const a = D.years.map(y => t[y][m.key]); v = m.kind === 'flow' && !a.includes(null) ? a.reduce((x, y) => x + y, 0) * mult(m) : null; } else v = t[per][m.key] === null ? null : t[per][m.key] * mult(m);
      sn++; const x = num(r[j + 1]); if (v === null ? x !== null : x === null || Math.abs(x - v) > 0.5 * 10 ** -m.digits + 2e-5 + Math.abs(v) * 1e-6) sb++; }); });
  }
  chk('UI6', 'summary table 2045/2055/cumulative = CSV for every condition', sb === 0, `${sn} cells; ${sb} differ`);
  // event card against Event_Effects.csv
  const eff = csv(path.join(root, 'Data/Event_Effects.csv')); let eb = 0, en = 0;
  for (const s of D.scenarios.filter(s => s.group === 'main' || s.group === 'sens')) for (const ref of s.key === 'BG' ? ['NONE'] : ['NONE', 'BG']) {
    await page.selectOption('#sc', s.key); await page.selectOption('#ref', ref);
    const rows = await page.evaluate(() => [...document.querySelectorAll('#ev tr')].slice(1).map(tr => [...tr.cells].map(c => c.textContent)));
    const P = ['SQ', 'F', 'N3'].filter(p => s.cases[p]);
    P.forEach((p, j) => { const e = eff.find(r => r.scenario === s.key && r.policy === p && r.versus === ref && r.metric === 'real_gdp');
      const get = l => rows.find(r => r[0] === l)[j + 1];
      en += 3; if (Math.abs(parseFloat(get('実質GDP：最大の下落')) - e.largest_shortfall * 100) > 0.0051) eb++;
      if (get('実質GDP：谷の年') !== String(Number(e.trough_year))) eb++; if (get('実質GDP：回復年').replace('年', '') !== e.recovery_year) eb++; });
  }
  chk('UI7', 'event card (shortfall; trough year; recovery year) = CSV', eb === 0, `${en} cells; ${eb} differ`);
  const lay = [];
  await page.selectOption('#sc', 'CP');
  for (const w of [320, 390, 820]) { await page.setViewportSize({ width: w, height: 844 }); lay.push(await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth])); }
  chk('UI8', 'no page-level horizontal overflow at 320/390/820 px (wide tables scroll inside cards)', lay.every(([s, v]) => s <= v), lay.map(x => x.join('/')).join(' '));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('#chart').scrollIntoViewIfNeeded(); const box = await page.locator('#chart').boundingBox();
  await page.mouse.move(box.x + box.width * 0.4, box.y + box.height * 0.5);
  const ro = await page.textContent('#readout'); chk('UI9', 'pointer on the graph shows the year readout', /^20\d\d年/.test(ro) && !ro.startsWith('2055'), ro);
  if (shots) {
    await page.goto('file://' + path.resolve(file)); await page.screenshot({ path: shots + '/ui_top.png' });
    await page.selectOption('#sc', 'CP'); await page.selectOption('#dif', '3'); await page.screenshot({ path: shots + '/ui_cp.png', fullPage: true });
    await page.selectOption('#sc', 'NK'); await page.selectOption('#met', 'consumption_volume'); await page.emulateMedia({ colorScheme: 'dark' }); await page.screenshot({ path: shots + '/ui_dark.png' });
  }
  chk('UI10', 'loads and runs offline: no script error; no network request; no external resource', errors.length === 0 && requests.length === 0 && ext === 0, `errors ${errors.length} requests ${requests.length} external ${ext} ${errors.slice(0, 2).join(' | ')}`);
  await b.close();
  fs.writeFileSync(path.join(root, 'Results/UI_Checks.csv'), 'id,check,status,note\n' + out.map(r => r.join(',')).join('\n') + '\n');
  for (const r of out) console.log(r[2], r[0], r[3]);
})();
