#!/usr/bin/env python3
"""Apply the m25-i042 switch.  usage: apply_m25h.py <stage folder>   (after apply_m25g.py)

With SPE_M25F_OWNER_COST unset no statement of the composed kernel changes."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])
path = stage / "AgentYear.py"
src = path.read_text()


def patch(old, new):
    global src
    if src.count(old) != 1:
        raise ValueError((old, src.count(old)))
    src = src.replace(old, new)


patch('    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))',
      '''    if os.getenv("SPE_M25F_OWNER_COST"):   # research switch m25-i042, default OFF
        src=exact_patch(src, 'os_hh + cfc["HH"] - owner_os - owner_cfc); pay("NFC", "FIN",',
                        'os_hh + cfc["HH"] - owner_os - owner_cfc); from M25H import post as m25h_post; m25h_post(pay, owner_service); pay("NFC", "FIN",')
        src=exact_patch(src, 'hh_committed = repay + iv["credit_repay_hh"] + max(0.,iv.get("external_hh_spend",0.))',
                        'hh_committed = repay + iv["credit_repay_hh"] + max(0.,iv.get("external_hh_spend",0.)); from M25H import rule_inputs as m25h_rule; hh_cash_current, hh_committed = m25h_rule(hh_cash_current, hh_committed, owner_service)')
    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))''')
patch('        m25g_accounts(row, trial.P)\n',
      '        m25g_accounts(row, trial.P)\n'
      '    if os.getenv("SPE_M25F_OWNER_COST"):\n'
      '        from M25H import accounts as m25h_accounts\n'
      '        m25h_accounts(row)\n')
path.write_text(src)
shutil.copy(Path(__file__).with_name("M25H.py"), stage / "M25H.py")
print("applied")
