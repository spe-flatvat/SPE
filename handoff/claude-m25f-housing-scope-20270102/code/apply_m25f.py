#!/usr/bin/env python3
"""Apply the M-25f owner-occupier reconstruction hooks.  usage: apply_m25f.py <stage folder>

Apply after apply_m25e.py.  Exact-match patches.  With SPE_M25F_HH_RECON unset the household and firm orders,
the year-step source and every output table are unchanged."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])
path = stage / "AgentYear.py"
src = path.read_text()


def patch(old, new):
    global src
    if src.count(old) != 1:
        raise ValueError(("anchor", src.count(old), old))
    src = src.replace(old, new)


# 1. year-step source: owner-occupiers' own reconstruction order; mortgage ratio applies to ordinary investment only
patch('    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))',
      '''    if os.getenv("SPE_M25F_HH_RECON"):
        src=exact_patch(src, "i_hh_des = self.hous_ratio * Yp",
            'm25f_rec = float(iv.get("native_hh_recon", 0.)) * iv.get("native_investment_quote", defl); '
            'i_hh_des = self.hous_ratio * Yp + m25f_rec; d["RISK_hh_recon_order_nominal"] = m25f_rec')
        if m25_theta:
            src=exact_patch(src, "+M25_THETA*i_hh_des, M25A_mortgage_request=M25_THETA*i_hh_des)",
                '+M25_THETA*(i_hh_des-d["RISK_hh_recon_order_nominal"]), '
                'M25A_mortgage_request=M25_THETA*(i_hh_des-d["RISK_hh_recon_order_nominal"]))')
            src=exact_patch(src, "M25_THETA*i_hh_r)\\n",
                'M25_THETA*i_hh_r*(1.0-(d["RISK_hh_recon_order_nominal"]/i_hh_des if i_hh_des > 0 else 0.0)))\\n')
    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))''')
# 2. split of the private half between owner-occupiers and firms
patch('                    iv["native_private_recon"]=recon_private\n',
      '                    iv["native_private_recon"]=recon_private*(1.0-m25f_share)\n'
      '                    if m25f_share:\n'
      '                        iv["native_hh_recon"]=recon_private*m25f_share\n')
patch("rplan = recovery.plan(opts,year) if recovery else None; recon_private = 0.",
      "rplan = recovery.plan(opts,year) if recovery else None; recon_private = 0.\n"
      "            m25f_share = M25E.hh_recon_share(opening, rplan[\"damage\"]) if rplan else 0.0")
# 3. delivery and ledger
patch("                    invest -= delivered_p\n                    planned = recon_order + recon_private\n                    fraction = (recon_delivered + delivered_p) / planned if planned > 0 else 1.\n",
      "                    invest -= delivered_p\n"
      "                    order_h = row.get(\"RISK_hh_recon_order_nominal\", 0.) or 0.\n"
      "                    share_h = order_h / row[\"HH_I_desired\"] if order_h else 0.\n"
      "                    delivered_h = min(scope_row[\"capital_housing_real\"] * share_h, invest)\n"
      "                    invest -= delivered_h\n"
      "                    planned = recon_order + recon_private\n"
      "                    fraction = (recon_delivered + delivered_p + delivered_h) / planned if planned > 0 else 1.\n")
patch("                        private_recon_delivered_real=delivered_p, capital_price=investment_quote)\n",
      "                        private_recon_delivered_real=delivered_p + delivered_h, capital_price=investment_quote)\n"
      "                    if M25E.hh_recon_mode():\n"
      "                        recon_extra.update(hh_recon_share=m25f_share, hh_recon_order_nominal=order_h,\n"
      "                            hh_recon_financed_nominal=row[\"HH_I_financed\"] * share_h, hh_recon_delivered_real=delivered_h)\n")
path.write_text(src)
shutil.copy(Path(__file__).with_name("M25E.py"), stage / "M25E.py")
print("applied")
