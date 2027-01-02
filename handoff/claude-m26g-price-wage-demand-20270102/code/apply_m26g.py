#!/usr/bin/env python3
"""apply_m26g.py <stage>: add the M-26g research hooks to a copy of the M-26f research stage (apply once)."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])
if (stage / 'M26G.py').exists():
    raise SystemExit('already applied')


def patch(name, old, new):
    p = stage / name
    text = p.read_text()
    assert text.count(old) == 1, (name, old, text.count(old))
    p.write_text(text.replace(old, new))


shutil.copyfile(Path(__file__).with_name('M26G.py'), stage / 'M26G.py')
# household target: optional price level for the income average
patch('NativeHousehold.py', 'def consumption(st, current, old_cash, cash_deposits, commitments, apc, holdings):',
      'def consumption(st, current, old_cash, cash_deposits, commitments, apc, holdings, level=None):')
patch('NativeHousehold.py', '    income = permanent_income(history, P["weights_recent_first"])\n',
      '    income = permanent_income(history, P["weights_recent_first"])\n'
      '    if level is not None:   # M-26g (default OFF)\n'
      '        import M26G\n'
      '        income = M26G.permanent(st, history[0], level, P["weights_recent_first"], permanent_income)\n')
# kernel: pass the price level and, under TAXREAL, do not multiply the target by the tax factor again
patch('AgentYear.py', """            hh_c_des, hh_c_limit, hh_available_cash, hh_trace = consumption(
                st, hh_cash_current, iv["hh_old_cash"], dep_h, hh_committed, propensity(self.apc0, P)[0], L.A["HH"]["BOND"])
            price_factor = iv.get("policy_merchant_price_factor",1.)
""", """            import M26G
            level = M26G.price(float(iv["m26g_deflator"]), float(iv["m26g_factor"])) if M26G.active() else None
            hh_c_des, hh_c_limit, hh_available_cash, hh_trace = consumption(
                st, hh_cash_current, iv["hh_old_cash"], dep_h, hh_committed, propensity(self.apc0, P)[0], L.A["HH"]["BOND"],
                level=level)
            price_factor = iv.get("policy_merchant_price_factor",1.)
            if level is not None:
                hh_trace = dict(hh_trace, HH_m26g_price_level=level)
                if M26G.taxreal():
                    price_factor = 1.
""")
patch('AgentYear.py', '                iv["policy_merchant_price_factor"]=HouseholdPrice.budget_factor(price_factor)\n',
      '                iv["policy_merchant_price_factor"]=HouseholdPrice.budget_factor(price_factor)\n'
      '                if __import__("M26G").active():\n'
      '                    if HouseholdPrice.rule(): raise ValueError("M26G switches replace SPE_HH_PRICE_RULE")\n'
      '                    iv["m26g_deflator"], iv["m26g_factor"] = d, price_factor\n')
# diagnostic shocks
patch('AgentYear.py', 'comp=wage_scale*income_state["wage_bill"]*__import__("M26D").wage_factor(year)',
      'comp=wage_scale*income_state["wage_bill"]*__import__("M26D").wage_factor(year)*__import__("M26G").wage_probe(year)')
patch('AgentYear.py', '    os.environ["SPE_RISK_OPTIONS"]=json.dumps(opts)\n',
      '    opts=__import__("M26G").cost_probe(opts)\n    os.environ["SPE_RISK_OPTIONS"]=json.dumps(opts)\n')
patch('tax_policy.py', """def rate_policy(policy, year, cat, n3_executed=None):
    if policy == "SQ": return rate_sq(year, cat)
""", """def rate_policy(policy, year, cat, n3_executed=None):
    import M26G   # diagnostic rate probe, default OFF
    return M26G.rate_probe(year, _rate_policy(policy, year, cat, n3_executed))

def _rate_policy(policy, year, cat, n3_executed=None):
    if policy == "SQ": return rate_sq(year, cat)
""")
print('applied M-26g')
