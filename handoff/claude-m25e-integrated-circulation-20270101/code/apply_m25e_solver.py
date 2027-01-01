#!/usr/bin/env python3
"""M-25e solver fix (research, default OFF): cash boundary of the FIN dividend limit (issue m25-i028).

Usage: apply_m25e_solver.py <stage folder>
Switch: SPE_M25E_DIVSOLVE=1. Tolerances and iteration limits are not changed.
"""
import sys
from pathlib import Path

stage = Path(sys.argv[1])
p = stage / "NativeCredit.py"
s = p.read_text()
old = '''        own_cash = trial.cash_state["dep"]["FIN"] + dividend_cash + acquisition
        dividend_limit = min(dividend_limit, max(0., own_cash))
'''
new = '''        own_cash = trial.cash_state["dep"]["FIN"] + dividend_cash + acquisition
        if os.getenv("SPE_M25E_DIVSOLVE") == "1":
            # The FIN bid for the ROW security is set aside before settlement, so it is not cash that
            # dividends can use; claims rationed in this trial must be paid before the boundary.
            from Enterprise import KEY as dividend_item
            short = math.fsum(a - p for _, payer, _, item, a, p in trial.cash_result["ledger"]
                              if payer == "FIN" and item != dividend_item)
            own_cash = trial.cash_state["dep"]["FIN"] + dividend_cash - short
            result.update(fin_dividend_boundary_short=short, fin_dividend_reserved_excluded=acquisition)
        dividend_limit = min(dividend_limit, max(0., own_cash))
'''
assert s.count(old) == 1, "anchor"
p.write_text(s.replace(old, new))
print("applied")
