#!/usr/bin/env python3
"""apply_m26a.py <stage dir>  -- add the default-OFF M-26a hooks to a built base stage (exact single-match patches)."""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def patch(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise SystemExit('patch target not unique/absent in %s: %d x %r' % (path.name, text.count(old), old))
    path.write_text(text.replace(old, new))


def main():
    stage = Path(sys.argv[1])
    shutil.copy(HERE / 'M26A.py', stage / 'M26A.py')
    agent = stage / 'AgentYear.py'
    patch(agent, 'rules["CENTRAL"]["net_fixed_capital"] += float(os.getenv("SPE_REAL_ORDER_PROBE", "0"))',
          'rules["CENTRAL"]["net_fixed_capital"] += float(os.getenv("SPE_REAL_ORDER_PROBE", "0"))\n'
          '                __import__("M26A").fiscal(year, rules)')
    patch(agent, 'ks = K * (v * cap / K) ** (1.0 / (1.0 - .35))',
          'ks = K * (v * cap / K) ** (1.0 / (1.0 - __import__("M26A").target_alpha(.35)))')
    patch(agent, 'gross = max(0.0, (dep + phi * (capital_target - k_gap)) * share)\n        trace = M25C.trace(',
          'gross = max(0.0, (dep + phi * (capital_target - k_gap)) * share)\n'
          '        gross += __import__("M26A").once("ORDER")\n'
          '        trace = M25C.trace(')
    patch(stage / 'CorporateFunding.py', 'own_cash = max(0., residual)',
          'own_cash = max(0., residual) * __import__("M26A").factor("OWNCASH") * __import__("M26A").factor("OWNCASH_INYEAR")')
    patch(agent, 'legacy_room=old_room_n, approval=max(0.,iv["credit_approve_nfc"])*DIAG_BANK)',
          'legacy_room=old_room_n, approval=max(0.,iv["credit_approve_nfc"])*DIAG_BANK*__import__("M26A").factor("CREDIT"))')
    patch(stage / 'StagedNFC.py', '    expected = expected_cash(history, None, rule)\n',
          '    expected = expected_cash(history, None, rule)\n'
          '    own_factor = __import__("M26A").factor("OWNCASH")  # the ex-ante application sees the same removal\n'
          '    opening, expected = opening * own_factor, expected * own_factor\n')
    patch(stage / 'M25E.py', '        exponent = 1.0 / (1.0 - s) if tfp else 1.0\n',
          '        state["technology"] = __import__("M26A").technology(year, state["technology"])\n'
          '        exponent = 1.0 / (1.0 - s) if tfp else 1.0\n')


main()
