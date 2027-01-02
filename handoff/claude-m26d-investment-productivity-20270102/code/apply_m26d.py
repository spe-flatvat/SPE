#!/usr/bin/env python3
"""apply_m26d.py <stage>: add the M-26d research hooks to a copy of the M-26c research stage (apply once)."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])


def patch(name, old, new):
    p = stage / name
    s = p.read_text()
    if s.count(old) != 1:
        raise SystemExit('patch anchor not unique: %s %r (%d)' % (name, old[:60], s.count(old)))
    p.write_text(s.replace(old, new))


shutil.copyfile(Path(__file__).with_name('M26D.py'), stage / 'M26D.py')
A = 'AgentYear.py'
# 1. production function: labour augmentation and removal of the labour-saving stock from the capital term
patch('M25E.py', '        output0 = growth.INITIAL_OUTPUT * state["disruption"]\n',
      '        market *= __import__("M26D").augment(year, market, kp, beta_m, alpha_m)\n'
      '        output0 = growth.INITIAL_OUTPUT * state["disruption"]\n')
# 2. investment rule: productive capital without the labour-saving stock, orders on the way, labour-saving orders
patch(A, '        import M25C\n        v, cap, yexp, k_gap, u_star, phi, signal = M25C.adjust(',
      '        import M25C, M26D\n        K, dep = M26D.productive(K, dep, share, M25E.rates()["B"])\n'
      '        v, cap, yexp, k_gap, u_star, phi, signal = M25C.adjust(')
patch(A, 'gross = max(0.0, (dep + phi * (capital_target - k_gap)) * share)',
      'B = M26D.on_order()\n        gross = max(0.0, (dep + phi * (capital_target - k_gap - B)) * share + B)')
patch(A, 'return min(dep * share, gross), max(0.0, gross - dep * share), ks, kd, v, trace',
      'ls = M26D.labour_saving_order()\n'
      '        exp_ = max(0.0, gross - dep * share - B)\n'
      '        M26D.note_expansion(exp_, ls)\n'
      '        return min(dep * share + B, gross), exp_ + ls, ks, kd, v, trace')
# 3. opening of the year, wage bill, accepted year
patch(A, '__import__("M26C").open_year(year, annual)\n',
      '__import__("M26C").open_year(year, annual)\n'
      '            __import__("M26D").open_year(year, annual, M25E.CTX["s0"])\n')
patch(A, 'comp=wage_scale*income_state["wage_bill"]\n',
      'comp=wage_scale*income_state["wage_bill"]*__import__("M26D").wage_factor(year)\n')
patch(A, '            annual.append(dict(**row,real_gdp=real,',
      '            __import__("M26D").settle(year, row, investment_rows[-1] if INVEST_MODE else None, M25E.rates()["B"])\n'
      '            annual.append(dict(**row,real_gdp=real,')
print('patched', stage)
