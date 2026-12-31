"""Household indicators for the second UI chart, from the preserved originals only.  Usage: ui_compare.py <fixed raw> <out>"""
import sys
from pathlib import Path
import pandas as pd

FIXED, OUT = Path(sys.argv[1]), Path(sys.argv[2])
CASES = {'ZERO_SQ': (0.0, 'SQ'), 'ZERO_F': (0.0, 'F'), 'ZERO_N3': (0.0, 'N3'), 'M05_SQ': (-0.005, 'SQ'), 'M05_F': (-0.005, 'F'), 'M05_N3': (-0.005, 'N3')}
# key: (label, unit, flow or stock, basis, definition)
META = {
    'real_gdp': ('実質GDP', '兆円(固定価格)', 'flow', '生産', 'Volume_Measure.real_gdp_constant_price'),
    'income_nominal': ('家計可処分所得(名目)', '兆円(名目)', 'flow', '発生', 'Kernel.HH_disposable'),
    'income_real_defl': ('家計可処分所得(実質・price_level)', '兆円(固定価格)', 'flow', '発生', 'HH_disposable / defl'),
    'income_real_consumer': ('家計可処分所得(実質・市場消費物価)', '兆円(固定価格)', 'flow', '発生', 'HH_disposable / market_price_index'),
    'income_cash_nominal': ('家計現金収入(当期・参考)', '兆円(名目)', 'flow', '現金', 'Kernel.HH_native_cash_current'),
    'consumption_nominal': ('家計消費(名目)', '兆円(名目)', 'flow', '発生', 'Kernel.HH_consumption'),
    'consumption_real_defl': ('家計消費(実質・price_level)', '兆円(固定価格)', 'flow', '発生', 'HH_consumption / defl'),
    'market_consumption_nominal': ('家計市場消費(名目)', '兆円(名目)', 'flow', '発生', 'Kernel.HH_market_consumption'),
    'market_consumption_volume': ('家計市場消費(実質・現行UI系列)', '兆円(固定価格)', 'flow', '発生', 'Volume_Measure.market_volume_constant_price'),
    'saving_nominal': ('家計貯蓄(名目)', '兆円(名目)', 'flow', '発生', 'HH_disposable - HH_consumption'),
    'saving_real_defl': ('家計貯蓄(実質・price_level)', '兆円(固定価格)', 'flow', '発生', 'HH_saving / defl'),
    'deposits': ('家計預金残高', '兆円(名目)', 'stock', '残高', 'Kernel.DEP_HH'),
    'net_financial_assets': ('家計純金融資産', '兆円(名目)', 'stock', '残高', 'Balance_Sheets HH close_asset - close_liability'),
    'government_debt': ('政府債務(参考)', '兆円(名目)', 'stock', '残高', 'Kernel.gg_debt'),
    'price_level': ('price_level', '指数', 'index', '-', 'Kernel.defl'),
    'market_price_index': ('市場消費物価指数', '指数', 'index', '-', 'Volume_Measure.market_price_index'),
}
rows = []
for c, (g, p) in CASES.items():
    k = pd.read_csv(FIXED / f'X_{c}/Kernel_ON_Annual.csv').set_index('year')
    v = pd.read_csv(FIXED / f'X_{c}/Volume_Measure_Annual.csv').set_index('year')
    b = pd.read_csv(FIXED / f'X_{c}/Balance_Sheets.csv')
    h = b[b.sector == 'HH'].groupby('year')[['close_asset', 'close_liability']].sum()
    t = pd.DataFrame(index=range(2027, 2056))
    t['real_gdp'] = v.real_gdp_constant_price
    t['income_nominal'] = k.HH_disposable
    t['income_real_defl'] = k.HH_disposable / k.defl
    t['income_real_consumer'] = k.HH_disposable / v.market_price_index
    t['income_cash_nominal'] = k.HH_native_cash_current
    t['consumption_nominal'] = k.HH_consumption
    t['consumption_real_defl'] = k.HH_consumption / k.defl
    t['market_consumption_nominal'] = k.HH_market_consumption
    t['market_consumption_volume'] = v.market_volume_constant_price
    t['saving_nominal'] = k.HH_saving
    t['saving_real_defl'] = k.HH_saving / k.defl
    t['deposits'] = k.DEP_HH
    t['net_financial_assets'] = h.close_asset - h.close_liability
    t['government_debt'] = k.gg_debt
    t['price_level'] = k.defl
    t['market_price_index'] = v.market_price_index
    assert not t.isna().any().any(), c
    rows.append(t.assign(growth=g, policy=p).rename_axis('year').reset_index())
a = pd.concat(rows)
a = a[['growth', 'policy', 'year'] + list(META)]
a.to_csv(OUT / 'UI_Indicators_Annual.csv', index=False, float_format='%.6f')
pd.DataFrame([dict(key=k, label=m[0], unit=m[1], kind=m[2], basis=m[3], definition=m[4]) for k, m in META.items()]).to_csv(OUT / 'UI_Definitions.csv', index=False)
out = []
for g in (0.0, -0.005):
    w = a[a.growth == g].pivot(index='year', columns='policy')
    for key, m in META.items():
        s = w[key]
        flow = m[2] == 'flow'
        row = dict(growth=g, key=key, label=m[0], kind=m[2])
        for p in ('SQ', 'F', 'N3'):
            row[f'{p}_2055'] = s[p][2055]
            row[f'{p}_cumulative_2027_2055'] = s[p].sum() if flow else ''
        for p in ('F', 'N3'):
            d = s[p] - s['SQ']
            up, down = d.index[d > 1e-6], d.index[d < -1e-6]
            row.update({f'{p}_minus_SQ_2055': d[2055], f'{p}_minus_SQ_cumulative': d.sum() if flow else '', f'{p}_years_above_SQ': len(up),
                        f'{p}_years_below_SQ': len(down), f'{p}_first_year_above': int(up.min()) if len(up) else '',
                        f'{p}_min_gap': d.min(), f'{p}_max_gap': d.max()})
        out.append(row)
s = pd.DataFrame(out); s.to_csv(OUT / 'UI_Indicators_Summary.csv', index=False, float_format='%.6f')
x = s[['growth', 'key', 'SQ_2055', 'F_2055', 'N3_2055', 'F_minus_SQ_2055', 'F_minus_SQ_cumulative', 'F_years_above_SQ', 'F_years_below_SQ', 'N3_minus_SQ_2055', 'N3_years_above_SQ']]
print(x.round(3).to_string(index=False))
