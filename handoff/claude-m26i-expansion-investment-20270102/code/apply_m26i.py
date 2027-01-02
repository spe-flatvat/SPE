#!/usr/bin/env python3
"""Apply the M-26i research patch to a copy of the M-26h stage.  Usage: apply_m26i.py <stage_dir>"""
import shutil, sys
from pathlib import Path

stage = Path(sys.argv[1])
shutil.copy(Path(__file__).with_name("M26I.py"), stage / "M26I.py")
path = stage / "AgentYear.py"
src = path.read_text()


def patch(old, new):
    global src
    if src.count(old) != 1:
        raise SystemExit(("patch anchor not unique", old, src.count(old)))
    src = src.replace(old, new)


# 1. expected inflation from accepted earlier years
patch('            __import__("M26C").open_year(year, annual)\n',
      '            __import__("M26C").open_year(year, annual)\n'
      '            __import__("M26I").open_year(year, annual)\n')
# 2. real user cost in the target capital ratio
patch("        import M26C\n        signal = M26C.signal(signal)\n",
      "        import M26C\n        signal = M26C.signal(signal)\n        import M26I\n        v = M26I.target_ratio(v)\n")
patch("        trace = M26C.trace(M25C.trace(dict(trace), cap, yexp, k_gap, dep, share, phi, capital_target))\n",
      "        trace = M26I.trace(M26C.trace(M25C.trace(dict(trace), cap, yexp, k_gap, dep, share, phi, capital_target)))\n")
# 3. allocation contrast (inserted after the export-sharing patches of the behaviour source)
patch("    if XD.shift():    # M24k control: no consumption-to-replacement-investment shift\n",
      "    if __import__(\"M26I\").invest_first():\n"
      "        line_ = \"            hh_c_r, i_hh_r, firm_r = hh_c_ok * s, i_hh_ok * s, firm_ok * s\\n\"\n"
      "        # household consumption carries the same price-wedge weight as in the rationing denominator (de_)\n"
      "        w_ = '1.0 + m*(1.0-1.0/float(iv.get(\"import_tax_factor\",1.)))/(1-m)' if ImportTax.mode() else '1.0'\n"
      "        src=exact_patch(src, line_,\n"
      "            \"            wh_ = \" + w_ + \"; base_ = wh_*hh_c_ok + i_hh_ok; pool_ = s*(base_ + firm_ok)\\n\"\n"
      "            \"            firm_r = min(firm_ok, pool_); hh_s_ = (pool_ - firm_r)/base_ if base_ > 0 else 1.0\\n\"\n"
      "            \"            hh_c_r, i_hh_r = hh_c_ok * hh_s_, i_hh_ok * hh_s_\\n\"\n"
      "            \"            d.update(M26I_household_fill=hh_s_, M26I_firm_fill=firm_r / firm_ok if firm_ok > 0 else 1.0)\\n\")\n"
      "    if XD.shift():    # M24k control: no consumption-to-replacement-investment shift\n")
# 4. supply envelope with the price wedge
patch('                    iv["native_supply"] = cap * d\n',
      '                    iv["native_supply"] = cap * d\n'
      '                    if __import__("M26I").wedge_supply():\n'
      '                        iv["m26i_wedge_share"] = wedge_share\n')
patch('        supply = float(trial.I.loc[year,"native_supply"]) - remainder\n',
      '        supply = float(trial.I.loc[year,"native_supply"]) - remainder\n'
      '        if "m26i_wedge_share" in trial.I.columns:\n'
      '            share_ = float(trial.I.loc[year,"m26i_wedge_share"])\n'
      '            first_ = settle(trial.cash_result["ledger"], trial.cash_result["repayments"],\n'
      '                            getattr(trial,"native_trade_credit",{}), getattr(trial,"native_trade_orders",{}),\n'
      '                            int(os.environ["SPE_TRADE_DAYS"]), supply + share_ * row["HH_market_consumption"])\n'
      '            added_ = share_ * (row["HH_market_consumption"] - first_[2]["household_orders"])\n'
      '            row.update(M26I_supply_wedge=added_, M26I_supply_without_wedge=supply)\n'
      '            supply += added_\n')
path.write_text(src)
print("M-26i patch applied")
