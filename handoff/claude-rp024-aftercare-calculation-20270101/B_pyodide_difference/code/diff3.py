"""Three-way comparison of preserved outputs: formal originals, browser (Pyodide), native rerun.
usage: python3 -I -B diff3.py <formal dir> <browser M05_F> <browser ZERO_N3> <native runs> <out dir>"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

formal, bf, bn, native, out = map(Path, sys.argv[1:6])
DIRS = {'M05_F': dict(formal=formal/'X_M05_F', browser=bf, native=native/'X_M05_F'),
        'ZERO_N3': dict(formal=formal/'X_ZERO_N3', browser=bn, native=native/'X_ZERO_N3')}
LEVELS = (0.0, 1e-9, 1e-6, 1e-3)

def indicators(d):
    k = pd.read_csv(d/'Kernel_ON_Annual.csv').set_index('year')
    v = pd.read_csv(d/'Volume_Measure_Annual.csv').set_index('year')
    b = pd.read_csv(d/'Balance_Sheets.csv')
    h = b[b.sector == 'HH'].groupby('year')[['close_asset', 'close_liability']].sum()
    t = pd.DataFrame(index=range(2027, 2056))
    t['real_gdp'] = v.real_gdp_constant_price
    t['nominal_gdp'] = k.gdp_nominal
    t['income_nominal'] = k.HH_disposable
    t['income_real_defl'] = k.HH_disposable / k.defl
    t['consumption_real_defl'] = k.HH_consumption / k.defl
    t['market_consumption_volume'] = v.market_volume_constant_price
    t['government_debt'] = k.gg_debt
    t['tax_accrual'] = k.nominal_tax
    t['social_contributions'] = k.contributions
    t['price_level'] = k.defl
    t['net_financial_assets'] = h.close_asset - h.close_liability
    t['deposits'] = k.DEP_HH
    return t

summary, files_out, ind_out, year_out = {}, [], [], []
for case, d in DIRS.items():
    names = sorted(p.name for p in d['formal'].glob('*.csv'))
    for other in ('browser', 'native'):
        assert names == sorted(p.name for p in d[other].glob('*.csv')), (case, other)
    for pair in (('formal', 'browser'), ('formal', 'native'), ('native', 'browser')):
        first = {lv: None for lv in LEVELS}
        first_rows = None
        identical = 0
        no_year = []
        for name in names:
            a, b = d[pair[0]]/name, d[pair[1]]/name
            if a.read_bytes() == b.read_bytes():
                identical += 1
                continue
            x, y = pd.read_csv(a, low_memory=False), pd.read_csv(b, low_memory=False)
            rec = dict(case=case, pair='_vs_'.join(pair), file=name, rows_a=len(x), rows_b=len(y), first_diff_year='', max_abs='', max_column='')
            if list(x.columns) != list(y.columns):
                rec['first_diff_year'] = 'column_mismatch'
            elif 'year' not in x.columns:
                no_year.append(name)
            else:
                years = sorted(set(x.year.dropna()) | set(y.year.dropna()))
                best = (0.0, '')
                fy = None
                for yr in years:
                    u, w = x[x.year == yr].reset_index(drop=True), y[y.year == yr].reset_index(drop=True)
                    if len(u) != len(w):
                        fy = fy or int(yr)
                        first_rows = int(yr) if first_rows is None else min(first_rows, int(yr))
                        continue
                    m = 0.0
                    for c in u.columns:
                        if u[c].equals(w[c]):
                            continue
                        if u[c].dtype.kind in 'fi' and w[c].dtype.kind in 'fi':
                            diff = np.nanmax(np.abs(u[c].to_numpy(float) - w[c].to_numpy(float)), initial=0.0)
                        else:
                            fy = fy or int(yr)
                            continue
                        if diff > m:
                            m = diff
                        if diff > best[0]:
                            best = (float(diff), f'{c}@{int(yr)}')
                        if diff > 0:
                            fy = fy or int(yr)
                    for lv in LEVELS:
                        if m > lv and (first[lv] is None or yr < first[lv]):
                            first[lv] = int(yr)
                rec.update(first_diff_year=fy or '', max_abs=best[0], max_column=best[1])
            files_out.append(rec)
        summary.setdefault(case, {})['_vs_'.join(pair)] = dict(csv_total=len(names), csv_byte_identical=identical,
            first_year_any_numeric_diff=first[0.0], first_year_abs_gt_1e9=first[1e-9], first_year_abs_gt_1e6=first[1e-6],
            first_year_abs_gt_1e3=first[1e-3], first_year_row_count_diff=first_rows, differing_files_without_year_column=no_year)
    t = {k: indicators(v) for k, v in d.items()}
    for other in ('browser', 'native'):
        ad = (t[other] - t['formal']).abs()
        rel = ad / t['formal'].abs().where(t['formal'].abs() > 1e-9)
        for c in t['formal'].columns:
            shown = int((t[other][c].round(3) != t['formal'][c].round(3)).sum())
            one = int((t[other][c].round(1) != t['formal'][c].round(1)).sum())
            over = ad[c][ad[c] > 1e-6]
            ind_out.append(dict(case=case, compare=other + '_vs_formal', indicator=c, max_abs=ad[c].max(), max_abs_year=int(ad[c].idxmax()),
                max_rel=rel[c].max(), first_year_abs_gt_1e6=int(over.index.min()) if len(over) else '',
                years_3dp_differs=shown, years_1dp_differs=one))
        if other == 'browser':
            for c in t['formal'].columns:
                for yr in t['formal'].index:
                    year_out.append(dict(case=case, year=yr, indicator=c, formal=t['formal'].at[yr, c], browser=t['browser'].at[yr, c],
                                         browser_minus_formal=t['browser'].at[yr, c] - t['formal'].at[yr, c]))
    r = ((t['browser'] - t['formal']).abs() / t['formal'].abs().where(t['formal'].abs() > 1e-9)).max(axis=1)
    summary[case]['max_relative_diff_by_year_browser'] = {int(y): float(v) for y, v in r.items()}

out.mkdir(parents=True, exist_ok=True)
(out/'Difference_Summary.json').write_text(json.dumps(summary, indent=1) + '\n')
pd.DataFrame(files_out).to_csv(out/'Difference_By_File.csv', index=False)
pd.DataFrame(ind_out).to_csv(out/'Difference_By_Indicator.csv', index=False, float_format='%.6g')
pd.DataFrame(year_out).to_csv(out/'Difference_Annual_Browser.csv', index=False, float_format='%.12g')
for case, s in summary.items():
    for k, v in s.items():
        if k != 'max_relative_diff_by_year_browser':
            print(case, k, {a: b for a, b in v.items() if a != 'differing_files_without_year_column'}, len(v['differing_files_without_year_column']))
    print({y: float('%.1g' % x) for y, x in s['max_relative_diff_by_year_browser'].items()})
print(pd.DataFrame(ind_out).query("compare=='browser_vs_formal'")[['case','indicator','max_abs','max_abs_year','max_rel','first_year_abs_gt_1e6','years_3dp_differs','years_1dp_differs']].to_string(index=False))
