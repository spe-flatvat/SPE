#!/usr/bin/env python3
"""shocks.py <runs> <originals> <out>: diagnostic shocks from 2030 in BASE (PB*) and ALL (PC*).

D = household transfer +5 trn a year (kept), T = technology level +1%, L = labour input +1%, Lm = labour input -2%,
I = business expansion order +5 trn (2030 only), DL = D and L together.  Effects are differences from the same
configuration without the shock.  They are diagnostics of the connections, not policy effects."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as C

runs, out = Path(sys.argv[1]), Path(sys.argv[3])
REP = ['DF_M05_SQ', 'DF_ZERO_N3']
VARS = ['real_gdp', 'capacity', 'utilisation', 'desired_volume', 'unmet_volume', 'market_consumption',
        'household_disposable_real', 'wage_bill_real', 'real_wage_per_worker', 'labour_productivity', 'price_level',
        'investment_wanted_real', 'investment_placed_real', 'investment_delivered_real', 'backlog_carried',
        'labour_saving_delivered', 'augmentation', 'wage_premium', 'shortage', 'productive_capital',
        'nfc_operating_surplus_real', 'nfc_deposits', 'credit_request_nfc', 'government_debt']
LEVEL = ('capacity', 'utilisation', 'real_wage_per_worker', 'labour_productivity', 'price_level', 'augmentation',
         'wage_premium', 'shortage', 'productive_capital', 'nfc_deposits', 'government_debt')
effects, inter = [], []
for label, p in (('BASE', 'B'), ('ALL', 'C')):
    for case in REP:
        base = C.series(runs / ('X_%s_%s' % (p, case)))
        got = {k: C.series(runs / ('X_P%s%s_%s' % (p, k, case))) for k in ('D', 'T', 'L', 'Lm', 'I', 'DL')}
        for k, s in got.items():
            for y in range(2027, 2056):
                effects.append(dict(config=label, case=case, shock=k, year=y, **{v: s[y][v] - base[y][v] for v in VARS}))
        for y in range(2027, 2056):
            inter.append(dict(config=label, case=case, pair='DL', year=y,
                              **{v: got['DL'][y][v] - got['D'][y][v] - got['L'][y][v] + base[y][v] for v in VARS}))
C.out = out
for data, key, name in ((effects, 'shock', 'Shock_Effects'), (inter, 'pair', 'Shock_Interaction')):
    C.write(name + '_Annual.csv', data)
    groups = {}
    for r in data:
        groups.setdefault((r['config'], r['case'], r[key]), {})[r['year']] = r
    rows = []
    for (config, case, k), rs in groups.items():
        d = dict(config=config, case=case, **{key: k})
        d['max_abs_before_2030'] = max(abs(rs[y][v]) for y in (2027, 2028, 2029) for v in VARS)
        for v in VARS:
            if v in LEVEL:
                d[v + '_2031'], d[v + '_2040'], d[v + '_2055'] = rs[2031][v], rs[2040][v], rs[2055][v]
            else:
                d[v + '_cum2030'] = math.fsum(rs[y][v] for y in range(2030, 2056))
        rows.append(d)
    C.write(name + '_Summary.csv', rows)
    print(name, len(rows))
