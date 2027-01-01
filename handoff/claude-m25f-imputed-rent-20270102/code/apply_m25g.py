#!/usr/bin/env python3
"""Apply the m25-i039 switch.  usage: apply_m25g.py <stage folder>   (after apply_m25f.py)

With SPE_M25F_IMPUTED unset every patched statement evaluates as before."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])


def patch(name, old, new):
    path = stage / name
    src = path.read_text()
    if src.count(old) != 1:
        raise ValueError((name, old, src.count(old)))
    path.write_text(src.replace(old, new))


patch("M25E.py", '        p["owner_os_share"] = p["m25e_os0"] * mult\n        p["owner_cfc_share"] = p["m25e_cfc0"] * mult\n',
      '        import M25G\n'
      '        split = 1.0 if M25G.cash_split_at_base() else mult\n'
      '        p["owner_os_share"] = p["m25e_os0"] * split\n'
      '        p["owner_cfc_share"] = p["m25e_cfc0"] * split\n'
      '        if M25G.mode():\n'
      '            p["m25f_stock_multiplier"] = mult\n')
patch("InitialAlign.py", '    rent = P["owner_service_ratio"] * P["gdp_gdp"]\n    surplus = P["owner_os_share"] * P["HH_os_net"]\n',
      '    from M25G import rent_and_surplus\n    rent, surplus = rent_and_surplus(P)\n')
patch("AgentYear.py", '    row["HH_cash_resource"] = row["HH_disposable"] + trial.cash_gap["HH"] - row.get("owner_os", 0.0)\n',
      '    row["HH_cash_resource"] = row["HH_disposable"] + trial.cash_gap["HH"] - row.get("owner_os", 0.0)\n'
      '    if os.getenv("SPE_M25F_IMPUTED"):\n'
      '        from M25G import accounts as m25g_accounts\n'
      '        m25g_accounts(row, trial.P)\n')
shutil.copy(Path(__file__).with_name("M25G.py"), stage / "M25G.py")
print("applied")
