"""Exact decomposition of the formal supply-side target ratio ln(K*/K) from the control runs.
usage: decompose.py RUNS_DIR OUT_CSV
K* = K (v cap / K)^(1/0.65), cap = 580 A D L^0.65 ((K - damage)/Kref)^0.35, v = v0 p0/p, Kref = 580 v0.  Hence
ln(K*/K) = ln(Kref/K) + ln L + [ln A + ln D + ln(v/v0)]/0.65 + (0.35/0.65) ln(1 - damage/K)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

runs, out = Path(sys.argv[1]), sys.argv[2]
rows = []
for case in ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']:
    k = pd.read_csv(runs / f'X_OFF_{case}' / 'Kernel_ON_Annual.csv')
    k = k[k.year >= 2027]
    K, ref = k.b10_capital_open, k.capital_scope_opening_reference
    v0 = ref / 580.0
    t = pd.DataFrame(dict(case=case, year=k.year, capital_open=K, target_supply=k.STRUCT_k_supply,
                          target_demand=k.STRUCT_k_demand, target_used=k.research_target_capital,
                          ln_target_supply_over_capital=np.log(k.STRUCT_k_supply / K),
                          part_capital_below_reference=np.log(ref / K), part_labour=np.log(k.capacity_labor_index),
                          part_nonlabour_technology=np.log(k.capacity_technology) / 0.65,
                          part_temporary_disruption=np.log(k.capacity_disruption) / 0.65,
                          part_capital_goods_price=np.log(k.STRUCT_ratio / v0) / 0.65,
                          part_current_damage=0.35 / 0.65 * np.log(1 - k.b10_damage / K)))
    t['residual'] = t.ln_target_supply_over_capital - t[[c for c in t if c.startswith('part_')]].sum(axis=1)
    t['target_supply_above_capital_without_disruption_and_damage'] = (
        t.ln_target_supply_over_capital - t.part_temporary_disruption - t.part_current_damage) > 0
    rows.append(t)
d = pd.concat(rows)
d.to_csv(out, index=False, lineterminator='\n')
print('max residual', d.residual.abs().max(), 'rows', len(d))
print('years K*>K as is', int((d.ln_target_supply_over_capital > 0).sum()), ' without disruption/damage',
      d.groupby('case').target_supply_above_capital_without_disruption_and_damage.sum().to_dict())
print(d[(d.case.isin(['ZERO_SQ', 'M05_SQ'])) & d.year.isin([2027, 2031, 2035, 2045, 2055])].round(3)
      [['case', 'year', 'ln_target_supply_over_capital'] + [c for c in d if c.startswith('part_')]].to_string(index=False))
