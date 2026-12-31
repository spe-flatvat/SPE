"""Wire PriceWage into a copy of the integrated stage.  Usage: python3 PriceWage_Patch.py <stage/bank_cb>"""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])
shutil.copy(Path(__file__).with_name("PriceWage.py"), stage / "PriceWage.py")


def patch(name, old, new, count=1):
    path = stage / name
    text = path.read_text()
    if text.count(old) != count:
        raise SystemExit(f"{name}: expected {count} of {old[:60]!r}, found {text.count(old)}")
    path.write_text(text.replace(old, new))


# 1. year parameters, after the price of the year is formed
patch("AgentYear.py", '''            ps=pp.begin(year,ANCHOR); d=ps["adjusted_deflator"]
''', '''            ps=pp.begin(year,ANCHOR); d=ps["adjusted_deflator"]
            import PriceWage
            from NativeDebtRoll import SHARE as PW_SHARE
            pw = PriceWage.begin(year, ps, annual, PW_SHARE) if PriceWage.ACTIVE else None
''')
# 2. wage: replace the contract factor by the wage rule
patch("AgentYear.py", '''income_state=formation(dict(alpha=float(os.getenv("SPE_WAGE_PRODUCTIVITY_ELAST") or .5),wage_reset_factor=ps["wage_reset_factor"]),
                                       year,''', '''pw_alpha = float(os.getenv("SPE_WAGE_PRODUCTIVITY_ELAST") or .5)
                pw_reset = ps["wage_reset_factor"]
                if pw and PriceWage.WAGE:
                    pw_alpha = PriceWage.WAGE["alpha"]
                    pw_core = real-wedge_share*max(0.,c-p["owner_service_ratio"]*real*d)/d
                    pw_prod = pw_core/580./(caprow["labor"]/labor0)
                    pw_reset = pw["PW_omega"]/pw_prod**pw_alpha
                income_state=formation(dict(alpha=pw_alpha,wage_reset_factor=pw_reset),
                                       year,''')
# 3. public purchases under a nominal budget (before the policy block)
patch("AgentYear.py", '''                rules={s:fq["components"](fa.loc[s],idx,"CENTRAL_ESTIMATE") for s in SCOPES}
''', '''                rules={s:fq["components"](fa.loc[s],idx,"CENTRAL_ESTIMATE") for s in SCOPES}
                pw_gov_cut = 0.
                if pw and pw["PW_gov_factor"] < 1.:
                    for v in rules.values():
                        gross_ = v["depreciation"] + v["net_fixed_capital"]
                        cut_ = (1. - pw["PW_gov_factor"]) * (max(0., v["supplies"]) + max(0., gross_))
                        pw_gov_cut += cut_
                        v["supplies"] -= (1. - pw["PW_gov_factor"]) * max(0., v["supplies"])
                        v["net_fixed_capital"] -= (1. - pw["PW_gov_factor"]) * max(0., gross_)
''')
# 4. values handed to the household, firm and interest code
patch("AgentYear.py", '''                iv["policy_merchant_price_factor"]=HouseholdPrice.budget_factor(price_factor)
''', '''                iv["policy_merchant_price_factor"]=HouseholdPrice.budget_factor(price_factor)
                if pw:
                    for key_ in ("PW_c_factor","PW_inv_factor","PW_wealth_add_nominal","PW_dep_add","PW_loan_add"):
                        iv[key_.lower()] = pw[key_]
''')
# 5. consumption and housing investment
patch("AgentYear.py", '''            hh_c_des *= price_factor
''', '''            hh_c_des *= price_factor
            pw_c_base = hh_c_des
            hh_c_des = max(0., hh_c_des*iv.get("pw_c_factor",1.) + iv.get("pw_wealth_add_nominal",0.)*price_factor)
            i_hh_des *= iv.get("pw_inv_factor",1.)
            d.update(PW_C_before=pw_c_base, PW_C_after=hh_c_des, HH_I_desired=i_hh_des)
            hh_c_limit = max(0., hh_c_limit + (hh_c_des - pw_c_base)/price_factor)
''')
# 6. firm investment orders
patch("AgentYear.py", '''d.update(STRUCT_k_supply=ks_, STRUCT_k_demand=kd_, STRUCT_ratio=v_); d.update(itrace)\')''',
      '''d.update(STRUCT_k_supply=ks_, STRUCT_k_demand=kd_, STRUCT_ratio=v_); d.update(itrace); repl_w *= iv.get("pw_inv_factor",1.); exp_w *= iv.get("pw_inv_factor",1.)\')''')
# 7. interest: rate change booked through the existing bank-income route (both counterparties)
patch("AgentYear.py", '''        plan = replacement(L, envelope, k, P["interest_limits"], par["r_dep"], par["r_loan"])''',
      '''        plan = replacement(L, envelope, k, P["interest_limits"], par["r_dep"], par["r_loan"],
                           (iv.get("pw_dep_add", 0.), iv.get("pw_loan_add", 0.)))''')
patch("AgentYear.py", '''        self.interest_claims = match_property(L, prop, gdp, self.gdpO, P["interest_limits"],
                                              par["r_dep"], par["r_loan"])""")
        if BANK_INCOME:''', '''        self.interest_claims = match_property(L, prop, gdp, self.gdpO, P["interest_limits"],
                                              par["r_dep"], par["r_loan"])""")
        if not BANK_INCOME and os.getenv("SPE_PW_RULE"):
            raise ValueError("SPE_PW_RULE needs the bank income route")
        if BANK_INCOME:''')
patch("NativeBankIncome.py", "def replacement(ledger, envelope, scale, caps, deposit_rate, loan_rate):",
      "def replacement(ledger, envelope, scale, caps, deposit_rate, loan_rate, extra=(0., 0.)):")
patch("NativeBankIncome.py", '''            claims.append((payer, payee, kind, stock, new_rate, potential, new))''',
      '''            add = extra[0] if kind == "deposit" else extra[1]
            if add:   # rate change on the whole opening stock; a cut lowers the booked amount, never below zero
                new = max(0., new + stock * add)
                new_rate += add
                potential = max(new, potential + stock * add)
            claims.append((payer, payee, kind, stock, new_rate, potential, new))''')

# 8. government rate
patch("Research_Closure.py", '''def effective_rate(base, year):
    if GOV_RATE is None:
        return base''', '''def effective_rate(base, year):
    import PriceWage
    base += PriceWage.gov_add(year)
    if GOV_RATE is None:
        return base''')
# 9. record the year's values on the accepted row
patch("AgentYear.py", '''            if investment_signal is not None:
                row.update(research_realized_volume=real_volume, research_desired_volume=desired_volume)
''', '''            if investment_signal is not None:
                row.update(research_realized_volume=real_volume, research_desired_volume=desired_volume)
            if pw:
                pw_row = dict(pw)
                pw_row["PW_prod"] = real_volume/580./(caprow["labor"]/labor0)
                row.update(pw_row)
''')
# 10. one-off price shock (diagnostic)
patch("StructPrice.py", '''        rate = domestic + shock_log
''', '''        probe = os.getenv("SPE_PRICE_SHOCK", "")
        if probe and year == int(probe.split(":")[0]):
            shock_log += float(probe.split(":")[1])
        rate = domestic + shock_log
''')
patch("StructPrice.py", '''import math
''', '''import math
import os
''')
print("patched", stage)
