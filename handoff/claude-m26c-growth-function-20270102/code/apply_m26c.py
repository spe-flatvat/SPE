#!/usr/bin/env python3
"""apply_m26c.py <stage>: add the M-26c research hooks to a copy of the M-26b research stage (apply once)."""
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


shutil.copyfile(Path(__file__).with_name('M26C.py'), stage / 'M26C.py')
# 1. expected growth (patched into the behaviour runner source, same mechanism as the other research switches)
patch('AgentYear.py', '    if st_cfc:\n        src=exact_patch(src,',
      '    src=exact_patch(src, \'g_e = bp["g_ema"] * st.get("g", 0.0) + (1 - bp["g_ema"]) * g_prev; Yexp\', '
      '\'g_e = __import__("M26C").growth(st, t, bp["g_ema"], g_prev); Yexp\')\n'
      '    if st_cfc:\n        src=exact_patch(src,')
# 2. investment rule: lasting unmet demand and shortage premium
patch('AgentYear.py', 'ks = K * (v * cap / K) ** (1.0 / (1.0 - __import__("M26A").target_alpha(.35)))',
      'import M26C\n        signal = M26C.signal(signal)\n'
      '        ks = M26C.profit_target(K, v, cap, __import__("M26A").target_alpha(.35))')
patch('AgentYear.py', 'trace = M25C.trace(dict(trace), cap, yexp, k_gap, dep, share, phi, capital_target)',
      'trace = M26C.trace(M25C.trace(dict(trace), cap, yexp, k_gap, dep, share, phi, capital_target))')
patch('AgentYear.py', 'M25C.open_year(year, caprow, recovery.backlog() if recovery else 0., annual)\n',
      'M25C.open_year(year, caprow, recovery.backlog() if recovery else 0., annual)\n'
      '            __import__("M26C").open_year(year, annual)\n')
# 3. diagnostic shocks
patch('AgentYear.py', 'labor=float(demo.loc[year,"L_used"])\n',
      'labor=__import__("M26C").labor(year, float(demo.loc[year,"L_used"]))\n')
patch('AgentYear.py', '__import__("M26A").fiscal(year, rules)\n',
      '__import__("M26A").fiscal(year, rules)\n                __import__("M26C").probe(year, rules, state.adapter)\n')
patch('IncomeProbe.py', 'return self.appropriation if year == 2035 else 0.',
      'return __import__("M26C").probe_amount(year, self.appropriation)')
print('patched', stage)
