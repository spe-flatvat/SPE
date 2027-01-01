"""Build the peacetime / compound-risk comparison tables from preserved raw CSVs.
usage: python3 -I -B extract_a.py <candidate package> <formal raw dir> <pz runs dir> <batch log> <out dir>
Definitions follow the formal candidate's Publish.py annual_tables() and Checks.collect()."""
import hashlib, json, re, sys
from pathlib import Path
import pandas as pd

package, formal, pzruns, batch, out = map(Path, sys.argv[1:6])
sys.path.insert(0, str(package / 'code'))
from Checks import collect, read

population = pd.read_csv(package / 'config/Population.csv').set_index('year').population
published = pd.read_csv(package / 'data/Annual.csv')
exit_codes = dict(re.findall(r'^PZ_(\S+) exit=(\d+) sec=\d+$', batch.read_text(), re.M))
YEARS = range(2026, 2056)

# key, label, unit, price basis, stock/flow, source, source column or formula, status
META = [
 ('real_gdp','実質GDP','兆円','固定価格','flow','Volume_Measure_Annual','real_gdp_constant_price（2026年度はKernel_ON_Annual.real_gdp）','正式年次表の列'),
 ('household_income_real','実質家計可処分所得','兆円','固定価格','flow','Kernel_ON_Annual','HH_disposable / defl','追加候補（正式年次表の household_income ÷ price_level の導出値）'),
 ('nominal_gdp','名目GDP','兆円','名目','flow','Kernel_ON_Annual','gdp_nominal','正式年次表の列'),
 ('household_income','家計可処分所得（発生主義）','兆円','名目','flow','Kernel_ON_Annual','HH_disposable','正式年次表の列'),
 ('consumption_real','家計消費（実質・price_level）','兆円','固定価格','flow','Kernel_ON_Annual','HH_consumption / defl','正式年次表の列'),
 ('market_consumption_real','家計市場消費（実質）','兆円','固定価格','flow','Volume_Measure_Annual','market_volume_constant_price','正式年次表の列'),
 ('price_level','物価水準 price_level','指数','指数','index','Kernel_ON_Annual','defl','正式年次表の列'),
 ('government_debt','政府債務','兆円','名目','stock','Kernel_ON_Annual','gg_debt（2026年度はKernel_ON_FiscalのGENERAL_GOVERNMENT.debt_close）','正式年次表の列'),
 ('tax_accrual','税収（発生）','兆円','名目','flow','Kernel_ON_Annual','nominal_tax','正式年次表の列'),
 ('social_contributions','社会保険料','兆円','名目','flow','Kernel_ON_Annual','contributions','正式年次表の列'),
 ('firm_investment_real','企業資本形成（実質）','兆円','固定価格','flow','Kernel_ON_Annual','capital_firm_real','正式年次表の列'),
 ('capacity','供給能力','兆円','固定価格','flow','Kernel_ON_Annual','capacity','正式年次表の列'),
 ('utilization_pct','稼働率','%','比率','ratio','Kernel_ON_Annual','100 * real_volume / capacity','正式年次表の列'),
 ('credit_execution','企業融資実行額','兆円','名目','flow','Credit_Annual','executed_nfc','正式年次表の列'),
 ('nfc_credit_arrears_close','企業融資期末延滞','兆円','名目','stock','Credit_Annual','arrears_nfc_close','正式年次表の列'),
 ('nfc_writeoff','企業融資貸倒処理','兆円','名目','flow','Credit_Annual','research_writeoff_nfc','正式年次表の列'),
 ('export_claim','輸出未収債権','兆円','名目','stock','External_Finance_Annual','closing_export_claim','正式年次表の列'),
 ('real_gdp_per_person_yen','一人当たり実質GDP','円','固定価格','flow','real_gdp と config/Population.csv','real_gdp * 1e12 / population','正式年次表の列'),
 ('general_government_balance','一般政府収支（3部門合計）','兆円','名目','flow','Native_Government_Scopes','balance の CENTRAL・LOCAL・SOCIAL_SECURITY 合計','追加候補（正式年次表にない導出値）'),
]
KEYS = [m[0] for m in META]

def table(run):
    annual, checks = collect(run)
    k = read(run, 'Kernel_ON_Annual')
    fiscal = pd.read_csv(run / 'Kernel_ON_Fiscal.csv')
    government = fiscal[fiscal.scope.eq('GENERAL_GOVERNMENT')].set_index('year')
    credit = read(run, 'Credit_Annual')
    a = k.loc[2026]
    s = annual.set_index('year').reindex(YEARS)
    s.loc[2026, ['nominal_gdp','real_gdp','household_income','consumption_real','capacity','utilization_pct','price_level','capital_close','depreciation_real']] = [
        a.gdp_nominal, a.real_gdp, a.HH_disposable, a.HH_consumption / a.defl, a.capacity, 100 * a.real_gdp / a.capacity, a.defl, a.capital_close, a.depreciation_real]
    s['government_debt'] = k.gg_debt.combine_first(government.debt_close)
    s['tax_accrual'] = k.nominal_tax
    s['social_contributions'] = k.contributions
    s['nfc_credit_arrears_close'] = credit.arrears_nfc_close
    s['nfc_writeoff'] = credit.research_writeoff_nfc
    s['population'] = population
    s['real_gdp_per_person_yen'] = s.real_gdp * 1e12 / s.population
    s['household_income_real'] = s.household_income / s.price_level
    g = pd.read_csv(run / 'Native_Government_Scopes.csv')
    g = g[g.scope.isin(['CENTRAL','LOCAL','SOCIAL_SECURITY'])]
    assert (g.groupby('year').scope.nunique() == 3).all()
    s['general_government_balance'] = g.groupby('year').balance.sum()
    return s, checks, k

USED = ['Kernel_ON_Annual','Volume_Measure_Annual','Credit_Annual','External_Finance_Annual','Kernel_ON_Fiscal','Native_Government_Scopes',
        'Iterations','Claim_Roll','Opening_Counterpart_Checks','External_Finance_Journal','Balance_Sheets','Debt_Roll_Annual','SS_Burden_Annual']
long, checks_out, status, reconcile = [], [], [], {}
for tag, growth in (('ZERO', 0.0), ('M05', -0.005)):
    for policy in ('SQ','F','N3'):
        case = f'{tag}_{policy}'
        for risk, run in (('COMPOUND', formal / f'X_{case}'), ('NONE_PZ', pzruns / f'X_PZ_{case}')):
            code = int(exit_codes[case]) if risk == 'NONE_PZ' else 0
            last = int(read(run, 'Kernel_ON_Annual').index.max())
            assert code == 0 and last == 2055, (case, risk, code, last)
            s, checks, k = table(run)
            expected = [(1 + growth) ** p for p in range(1, 30)]
            checks['anchor_expenditure_identity'] = (abs(k.loc[2026].gdp_expenditure_side - k.loc[2026].gdp_nominal), 1e-8)
            checks['nonlabor_growth'] = ((k.loc[2027:2055, 'b10_technology'] - expected).abs().max(), 1e-12)
            checks['r100_treasury_share'] = (read(run, 'SS_Burden_Annual').revision_treasury_share.abs().max(), 1e-12)
            checks['government_debt_roll'] = (read(run, 'Debt_Roll_Annual').identity_residual.abs().max(), 1e-8)
            d = k.loc[2027:2055]
            if risk == 'NONE_PZ':
                assert not (run / 'Risk_Events.csv').exists()
                checks['pz_no_capacity_disruption'] = (max((d.capacity_disruption - 1).abs().max(), (d.b10_disruption - 1).abs().max()), 0.0)
                checks['pz_no_damage_or_repair'] = (max(d.b10_damage.abs().max(), d.b10_repair.abs().max()), 0.0)
            else:
                e = pd.read_csv(run / 'Risk_Events.csv')
                checks['compound_risk'] = (int((e.case != 'COMPOUND').sum()), 0)
            bad = [n for n, (v, lim) in checks.items() if not v <= lim]
            for n, (v, lim) in checks.items():
                checks_out.append(dict(case=case, risk=risk, check=n, maximum=float(v), tolerance=lim, passed=bool(v <= lim)))
            it = pd.read_csv(run / 'Iterations.csv')
            if 'phase' in it:
                it = it[it.phase.isna()]
            residual = it[it.year.isin(range(2027, 2056))].groupby('year').tail(1).residual_vector.map(lambda x: max(map(abs, json.loads(x))))
            status.append(dict(case=case, risk=risk, growth=growth, policy=policy, source='fixed formal original' if risk == 'COMPOUND' else 'new run',
                exit_code=code, last_year=last, years_solved=int(residual.size), max_solver_residual=float(residual.max()),
                checks=len(checks), failed_checks=';'.join(bad), csv_files=len(list(run.glob('*.csv')))))
            if risk == 'COMPOUND':
                p = published[(published.policy == policy) & ((published.growth - growth).abs() < 1e-12)].set_index('year')
                for c in KEYS:
                    if c in p.columns:
                        x, y = s[c].astype(float), p[c].astype(float)
                        assert (x.isna() == y.isna()).all(), (case, c)
                        reconcile[c] = max(reconcile.get(c, 0.0), float((x - y).abs().max()))
            for c, *_ in META:
                for year in YEARS:
                    v = s.at[year, c]
                    long.append(dict(growth=growth, policy=policy, risk=risk, year=year, indicator=c, value=None if pd.isna(v) else float(v)))

long = pd.DataFrame(long)
out.mkdir(parents=True, exist_ok=True)
long.to_csv(out / 'Comparison_Long.csv', index=False, float_format='%.15g')
wide = long.pivot(index=['growth','policy','risk','year'], columns='indicator', values='value')[KEYS].reset_index()
wide.to_csv(out / 'Comparison_Annual.csv', index=False, float_format='%.15g')
defs = []
for key, label, unit, basis, kind, src, formula, state in META:
    x = long[long.indicator == key]
    missing = sorted(set(x[x.value.isna()].year))
    defs.append(dict(indicator=key, label=label, unit=unit, price_basis=basis, stock_flow=kind, source_table=src, column_or_formula=formula,
                     status=state, missing_years=' '.join(map(str, missing))))
pd.DataFrame(defs).to_csv(out / 'Indicator_Definitions.csv', index=False)
pd.DataFrame(status).to_csv(out / 'Case_Status.csv', index=False)
pd.DataFrame(checks_out).to_csv(out / 'Checks.csv', index=False)
src = []
for case_dir, risk in [(formal / f'X_{t}_{p}', 'COMPOUND') for t in ('ZERO','M05') for p in ('SQ','F','N3')] + [(pzruns / f'X_PZ_{t}_{p}', 'NONE_PZ') for t in ('ZERO','M05') for p in ('SQ','F','N3')]:
    for n in USED + (['Risk_Events'] if risk == 'COMPOUND' else []):
        b = (case_dir / f'{n}.csv').read_bytes()
        src.append(dict(case=case_dir.name.replace('X_PZ_', '').replace('X_', ''), risk=risk, file=n + '.csv', bytes=len(b), sha256=hashlib.sha256(b).hexdigest()))
pd.DataFrame(src).to_csv(out / 'Source_Files.csv', index=False)
(out / 'Reconciliation_With_Published.json').write_text(json.dumps(dict(compared='compound cases rebuilt from raw originals minus published Annual.csv, maximum absolute difference', by_indicator=reconcile), indent=1) + '\n')
print(pd.DataFrame(status).to_string(index=False))
print('max reconcile', max(reconcile.values()), {k: v for k, v in reconcile.items() if v > 1e-9}, 'indicators', len(reconcile))
print([ (d['indicator'], d['missing_years'][:40]) for d in defs if d['missing_years']])
