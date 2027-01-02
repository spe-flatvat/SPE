"""Call the price classes used by the research runs and print the effective demand coefficient.
usage: price_coef_check.py <stage dir with StructPrice.py> <dir with Price.py>"""
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path[:0] = [sys.argv[1], sys.argv[2]]
os.environ['SPE_RISK_OPTIONS'] = json.dumps(dict(b103_external_reference=0.02, b103_real_feedback=True,
                                                 inflation=[0.0] * 40))
from Price import DomesticPricePath  # noqa: E402
from StructPrice import StructPricePath  # noqa: E402

for name, path in (('engine DomesticPricePath', DomesticPricePath({})),
                   ('research runs SPE_STRUCT_PRICE=0.08', StructPricePath({}, 0.08)),
                   ('sensitivity SPE_STRUCT_PRICE=0.26', StructPricePath({}, 0.26))):
    path.begin(2026, 1.0)
    path.signed_gap = 0.10
    state = path.begin(2027, 1.0)
    print('%s: gap 0.10 -> demand_log_inflation %.5f (coefficient %.3f)'
          % (name, state['demand_log_inflation'], state['demand_log_inflation'] / 0.10))
