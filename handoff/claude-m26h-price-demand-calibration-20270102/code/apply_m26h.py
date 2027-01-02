#!/usr/bin/env python3
"""apply_m26h.py <stage>: add the M-26h default-OFF price switches to a copy of the M-26g research stage (apply once)."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])


def patch(name, pairs):
    p = stage / name
    s = p.read_text()
    for old, new in pairs:
        assert s.count(old) == 1, (name, old, s.count(old))
        s = s.replace(old, new)
    p.write_text(s)


shutil.copyfile(Path(__file__).with_name('M26H.py'), stage / 'M26H.py')
patch('StructPrice.py', [
    ('from Price import DomesticPricePath\n', 'from Price import DomesticPricePath\nimport M26H\n'),
    ('        domestic = state["domestic_log_inflation"] - state["demand_log_inflation"] + demand\n',
     '        idle = M26H.idle(state["idle_log_inflation"], self.utilization)\n'
     '        idle_change = idle - state["idle_log_inflation"]\n'
     '        state["idle_log_inflation"] = idle\n'
     '        domestic = state["domestic_log_inflation"] - state["demand_log_inflation"] + demand + idle_change\n'),
    ('        extra = demand - state["demand_log_inflation"] + .25 * self.previous_extra\n',
     '        extra = demand - state["demand_log_inflation"] + idle_change + .25 * self.previous_extra\n'),
    ('        state.update(adjusted_deflator=current,',
     '        wage_relative = M26H.wage_contract(year, prev, inertia_prev, state["contract_price"]) / current\n'
     '        state.update(adjusted_deflator=current,'),
    ('wage_reset_factor=relative ** .5 if self.real_feedback else 1.0,',
     'wage_reset_factor=wage_relative ** .5 if self.real_feedback else 1.0,'),
])
patch('AgentYear.py', [
    ('    struct_level=1.0\n    if os.getenv("SPE_STRUCT_PRICE"):\n',
     '    struct_level=1.0\n'
     '    if __import__("M26H").active() and not os.getenv("SPE_STRUCT_PRICE"):\n'
     '        raise ValueError("M26H switches need SPE_STRUCT_PRICE")\n'
     '    if os.getenv("SPE_STRUCT_PRICE"):\n'),
])
