import sys
p=sys.argv[1]+'/AgentYear.py'; s=open(p).read()
old='                if losses["domestic_cash_over_capacity"] > TOL:\n'
assert s.count(old)==1
new='''                import math as _m
                _led=trial.cash_result["ledger"]
                from NativeTrade import is_purchase as _ip
                _gd=_m.fsum(o for _,_,se,it,o,_ in _led if se=="NFC" and _ip(it))
                _cd=_m.fsum(pd_ for _,_,se,it,_,pd_ in _led if se=="NFC" and _ip(it))
                _ns=float(trial.I.loc[year,"native_supply"])
                print("DIAG", year, "over", repr(float(losses["domestic_cash_over_capacity"])), "gdp_exp", repr(float(row["gdp_expenditure_side"])), "gdp_nom", repr(float(row["gdp_nominal"])), "native_supply", repr(_ns), "gross_dom", _gd, "cash_dom", _cd, "s", row.get("RAT_scale"), "s_priv", row.get("EX_private_only_scale"), "clamp", row.get("EX_supply_clamp"), "lost_x", row.get("RAT_unrealised_X"), "X", row.get("X"), "C", row.get("HH_market_consumption"), "If", row.get("I_firm"), "Igg", row.get("I_gg"), "G", row.get("G_cash"), "factor", float(price_factor), "d", float(d), "gov_cut", row.get("STRUCT_gov_unexecuted"), "fill", row.get("STRUCT_gov_fill"), flush=True)
'''
s=s.replace(old,new+old); open(p,'w').write(s)
