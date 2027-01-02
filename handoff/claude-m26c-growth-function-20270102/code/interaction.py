#!/usr/bin/env python3
"""interaction.py <runs> <originals> <out> -- single and combined shocks; interaction Y(AB)-Y(A)-Y(B)+Y(0).

B = baseline (SAIDX), C = candidate.  Shocks from 2030: D household transfer +5 trn a year (kept), T technology
level +1% (kept), L labour input +1% (kept), I business expansion order +5 trn (2030 only)."""
import math
import sys
from pathlib import Path

sys.argv, argv = [sys.argv[0], *sys.argv[1:4]], sys.argv
exec(Path(__file__).with_name('compare.py').read_text().rsplit('\nmain()', 1)[0])

REP = ['DF_M05_SQ', 'DF_ZERO_N3']
SINGLES, PAIRS = 'DTLI', ['DT', 'DL', 'TL', 'TI', 'LI', 'DI']
VARS = ['real_gdp', 'capacity', 'desired_volume', 'market_consumption', 'household_disposable_deflated', 'price_level',
        'nominal_gdp', 'firm_investment_real', 'productive_capital', 'target_capital', 'expected_demand',
        'replacement_wanted_deflated', 'expansion_wanted_deflated', 'credit_request_nfc', 'government_debt',
        'demand_constrained']
LEVEL = ('capacity', 'price_level', 'productive_capital', 'target_capital', 'government_debt')


def main_shock():
    out.mkdir(exist_ok=True)
    effects, inter, summary = [], [], []
    for cfg, label in (('B', 'SAIDX'), ('C', 'CAND')):
        for case in REP:
            base = series(fixed / 'saidx' / case if cfg == 'B' else runs / ('X_C_' + case))
            got = {k: series(runs / ('X_P%s%s_%s' % (cfg, k, case))) for k in [*SINGLES, *PAIRS]}
            if cfg == 'C':
                got.update({k: series(runs / ('X_PC%s_%s' % (k, case))) for k in ('D2', 'T2', 'D2T2')})
            for k, s in got.items():
                for y in range(2027, 2056):
                    effects.append(dict(config=label, case=case, shock=k, year=y,
                                        **{v: s[y][v] - base[y][v] for v in VARS}))
            combos = [(p, p[0], p[1]) for p in PAIRS] + ([('D2T2', 'D2', 'T2')] if cfg == 'C' else [])
            for pair, a, b in combos:
                for y in range(2027, 2056):
                    inter.append(dict(config=label, case=case, pair=pair, year=y,
                                      **{v: got[pair][y][v] - got[a][y][v] - got[b][y][v] + base[y][v] for v in VARS}))
    for data, key, name in ((effects, 'shock', 'Shock_Effects'), (inter, 'pair', 'Interaction')):
        write(name + '_Annual.csv', data)
        groups = {}
        for r in data:
            groups.setdefault((r['config'], r['case'], r[key]), []).append(r)
        rows = []
        for (cfg, case, k), rs in groups.items():
            rs = {r['year']: r for r in rs}
            d = dict(config=cfg, case=case, **{key: k})
            d['max_abs_before_2030'] = max(abs(rs[y][v]) for y in (2027, 2028, 2029) for v in VARS)
            for v in VARS:
                if v in LEVEL:
                    d[v + '_2031'], d[v + '_2055'] = rs[2031][v], rs[2055][v]
                else:
                    d[v + '_cum2030'] = math.fsum(rs[y][v] for y in range(2030, 2056))
            for v in ('real_gdp', 'capacity'):
                peak = max(abs(rs[y][v]) for y in range(2030, 2056))
                d[v + '_2030'], d[v + '_2035'], d[v + '_2045'], d[v + '_2055y'] = (rs[y][v] for y in (2030, 2035, 2045, 2055))
                d[v + '_end_over_peak'] = abs(rs[2055][v]) / peak if peak else 0.0
            rows.append(d)
        write(name + '_Summary.csv', rows)
        print(name, len(rows))


main_shock()
