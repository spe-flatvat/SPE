#!/usr/bin/env python3
"""decomp.py <out.csv> <label=run folder>...: direct conditions behind the expansion-investment decision, by year.

The base rule orders expansion only when phi*(target - capital_for_gap - backlog on order) > 0 (plus backlog rebuild).
profit side: target_profit ks = K * (v*(1+mu)*capacity/K)^(1/(1-alpha)), so ks < K  <=>  K/capacity > v*(1+mu)."""
import csv
import sys
from pathlib import Path

csv.field_size_limit(10**9)
COLS = dict(target_ratio_v='STRUCT_ratio', premium_mu='M26C_premium', capacity_for_target='M25C_target_capacity',
            capital_for_gap='M25C_capital_for_gap', target_profit_side='STRUCT_k_supply',
            target_demand_side='STRUCT_k_demand', target='M25C_target', return_factor='research_return_factor',
            lagged_return='research_lagged_return', demand_pressure='research_demand_pressure',
            spare_output='research_spare_output', expansion_wanted='M25C_expansion_wanted',
            gross_wanted='M25C_gross_wanted', ratio_multiplier='M26I_ratio_multiplier')
rows = []
for item in sys.argv[2:]:
    label, folder = item.split('=', 1)
    for r in csv.DictReader(open(Path(folder) / 'Kernel_ON_Annual.csv')):
        if r['year'] == '2026':
            continue
        row = dict(run=label, year=r['year'])
        row.update({k: r.get(v, '') for k, v in COLS.items()})
        gap = float(r['M25C_capital_for_gap'])
        row.update(profit_target_over_capital=float(r['STRUCT_k_supply']) / gap,
                   demand_target_over_capital=float(r['STRUCT_k_demand']) / gap,
                   target_over_capital=float(r['M25C_target']) / gap,
                   capital_over_capacity=gap / float(r['M25C_target_capacity']))
        x = float(r['M25C_expansion_wanted'])
        row['direct_reason'] = ('expansion ordered' if x > 1e-9 else
                                'target not above capital and orders' if float(r['M25C_target']) <= gap + 1e-9
                                else 'gap offset by orders on hand or ceiling')
        rows.append(row)
with open(sys.argv[1], 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print(len(rows))
