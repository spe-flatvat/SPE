"""SQ annual agent solver dispatched from the scoped M21 native stage."""
import importlib.util
from copy import deepcopy
import csv
import json
import math
import os
from pathlib import Path
import runpy
import sys

from Settlement import settle
import NativeRisk
from CapitalScope import MODE as CAPITAL_SCOPE, initialise as initialise_scope, account as capital_account
from NativeBankIncome import MODE as BANK_INCOME, Audit as BankIncomeAudit
from NativeReproduction import ENABLED as FIN_REPRODUCTION, Audit as ReproductionAudit
from NativeAnchorTransfer import ENABLED as ANCHOR_FORMATION, AnchorFormation
from NativeOpeningAudit import ENABLED as OPENING_AUDIT, NativeOpeningAudit, snapshot
from NativeUnderwriting import ENABLED as UNDERWRITING_AUDIT, Audit as UnderwritingAudit
from NativeGovernmentFunds import ENABLED as GOV_FUNDS, NativeGovernmentFunds
from NativeInvestmentPrice import MODE as INVEST_MODE, InvestmentPrice, realised
from CorporateTax import MODE as CORP_MODE, controls as corp_controls, profile as corp_profile
from MedicalLink import initialize as initialize_medical
from tempfile import TemporaryDirectory

import pandas as pd

TOL = 1e-8  # predeclared: absolute real/nominal trillion yen residual
CASH_TOL = 1e-8
PRICE_TOL = 1e-12
ANCHOR = 600/580
SCOPES = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")
YEARS = tuple(range(2026,2056))
DEM = "9dcf953e949593e773bab906eb72577f0efec73e"
DX = "handoff/chatgpt-common-macro-demography-labor-productivity-diagnostic-20261123"


def pinned(repo, pin, path):
    import subprocess
    return subprocess.check_output(["git","-C",str(repo),"cat-file","blob",pin+":"+path])


def fixed(cache, pin, pattern):
    paths = list((cache/pin).glob(pattern))
    if len(paths)!=1:
        raise ValueError((pin,pattern,paths))
    return paths[0]


def exact_patch(src, old, new):
    if src.count(old)!=1:
        raise ValueError(f"Unexpected fixed anchor: {old}")
    return src.replace(old,new)


def build_agent(claude, opening, anchor, p):
    sys.path.insert(0,str(claude/"Code"))
    import behavior_run
    import run_income, BaseAccount
    BaseAccount.apply(run_income)
    src=(claude/"Code/behavior_run.py").read_text()
    if CORP_MODE:
        src=exact_patch(src, 'ctx_n = ctx * P["NFC_tax"] / (P["NFC_tax"] + P["FIN_tax"])',
                        'ctx_n = iv.get("native_nfc_corporate_tax", ctx * P["NFC_tax"] / (P["NFC_tax"] + P["FIN_tax"]))')
    # Approved orders enter the supply allocator before delivery. Finance is drawn for deliveries only.
    src=exact_patch(src,"firm_ok = firm_fin * dr; firm_borrow = max(0.0, (fin_repl + fin_exp) * dr - avail_n)",
                    "firm_ok = firm_fin; firm_borrow = 0.0")
    src=exact_patch(src,"        # ---------- (3)-(5) settlement ----------",
                    """        if par["hh_beh"]:
            hh_borrow = min(room_h, max(0., hh_c_r+i_hh_r-avail_h))
        if par["firm_beh"]:
            firm_borrow = min(room_n, max(0., firm_r*self.sh_bus-avail_n))
            d.update(F_delivery_ratio=s, F_delivered=firm_r, F_borrow_plan=firm_borrow,
                     F_undelivered=firm_fin-firm_r)
        d["HH_borrow_plan"] = hh_borrow
        # ---------- (3)-(5) settlement ----------""")
    src=exact_patch(src,"        # ---------- (3)-(5) settlement ----------",
                    """        # Native allocation preserves total domestic orders when shifting consumption to replacement.
        if par["firm_beh"]:
            from Growth import allocate
            firm_replacement = min(firm_fin, d["F_fin_repl"])
            transfer, _, _ = allocate(gdp, s, firm_fin, firm_replacement, dep_real*iv.get("native_investment_quote",defl),
                                       max(0.,hh_c_ok),0.)
            firm_r += transfer
            hh_c_r -= transfer
            firm_borrow = min(room_n, max(0., firm_r*self.sh_bus-avail_n))
            hh_borrow = min(room_h, max(0., hh_c_r+i_hh_r-avail_h))
            d.update(F_delivered=firm_r,F_borrow_plan=firm_borrow,
                     F_undelivered=firm_fin-firm_r,HH_borrow_plan=hh_borrow,
                     RAT_unrealised_C_hh=hh_c_ok-hh_c_r,
                     RAT_unrealised_I_firm=firm_fin-firm_r,native_replacement_transfer=transfer)
        # ----------""")
    src=exact_patch(src,'L.settle_year(borrow_sectors=("NFC", "HH", "NPISH"), loan_limit=lim or None)',
                    'L.settle_year(borrow_sectors=(), loan_limit=lim)')
    src=exact_patch(src,'W_repl, W_exp = repl_w * defl, exp_w * defl',
                    """investment_quote = iv.get("native_investment_quote",defl)
            W_repl, W_exp = repl_w * investment_quote, exp_w * investment_quote
            if "native_authorized" in iv:
                ceiling = float(iv["native_authorized"]) * iv.get("native_investment_quote", defl) * bp.get("firm_cash_limit",1.)
                W_repl = min(W_repl, ceiling)
                W_exp = min(W_exp, max(0.,ceiling-W_repl))
            if iv.get("native_private_recon", 0.) > 0:   # M24aj (default OFF): private reconstruction is replacement demand outside the ordinary ceiling
                recon_p = float(iv["native_private_recon"]) * investment_quote
                W_repl = W_repl + recon_p
                d["RISK_private_recon_order_nominal"] = recon_p""")
    if os.getenv("SPE_FISCAL_CASH") == "ON":
        src=exact_patch(src, 'Yd = hh_disp * (1 + bp["income_shock"])',
                        'Yd = max(1e-8, hh_disp + iv["household_cash_gap"]) * (1 + bp["income_shock"])')
        src=exact_patch(src, 'cash_in = hh_disp + cfc["HH"] - repay',
                        'cash_in = hh_disp + iv["household_cash_gap"] + cfc["HH"] - repay')
        src=exact_patch(src, 'hh_c_ok = min(hh_c_des, fund_h)',
                        'hh_c_ok = min(hh_c_des, max(0., fund_h))')
        src=exact_patch(src, 'avail_n = max(0.0, IF)',
                        'avail_n = max(0.0, IF + iv["firm_cash_gap"])')
    if os.getenv("SPE_SS_EMPLOYER_INCIDENCE") == "FIRM":   # M24u: compensation rises with the employers' premium change
        src=exact_patch(src, 'wages = comp - emp; dep_nom',
                        'comp = comp + (float(iv["ss_firm_emp"]) if "ss_firm_emp" in iv.index else 0.0); wages = comp - emp; dep_nom')
    if os.getenv("SPE_CLOSURE") == "ON":
        src=exact_patch(src, 'fund_h = avail_h + room_h',
                        'avail_h = max(0., avail_h - iv["cash_hold_hh"]); fund_h = avail_h + room_h')
        src=exact_patch(src, 'fund_n = avail_n + room_n',
                        'avail_n = max(0., avail_n - iv["cash_hold_nfc"]); fund_n = avail_n + room_n')
    if os.getenv("SPE_REAL_INCOME_PROBE") or (os.getenv("SPE_F_REBATE") == "ON" and (os.getenv("SPE_NATIVE_TAX_POLICY") == "F" or os.getenv("SPE_F_REBATE_TEST_ANY_POLICY") == "ON")):
        # the rebate is a GOV->HH cash benefit booked through the engine's adapter hook; it is not part of the identified/unidentified outlay plug
        src=exact_patch(src, 'gov_ext = float(gg["primary_expenditure"]) - ben',
                        'gov_ext = float(gg["primary_expenditure"]) - ben - (self.adapter.rebate_total(t) if self.adapter is not None and hasattr(self.adapter, "rebate_total") else 0.0)')
    if os.getenv("SPE_GOV_UPSTREAM") == "ON":
        src=exact_patch(src, "i_gg = self.gg_gfcf_ratio * gdp;",
                        'i_gg = float(iv["fiscal_gross_capital"]);')
        src=exact_patch(src, "gov_part = G_np - ss_part; gov_unid = rest - gov_part;",
                        'gov_part = float(iv["fiscal_payroll"] + iv["fiscal_supplies"]); G_np = ss_part + gov_part; gov_unid = rest - gov_part;')
        src=exact_patch(src, 'buy("GOV", "gov_goods_services_and_staff_via_producer_aggregate", gov_part);',
                        'pay("GOV", "NFC", "gov_payroll_via_producer_aggregate", float(iv["fiscal_payroll"])); buy("GOV", "gov_supplies_via_producer_aggregate", float(iv["fiscal_supplies"]));')
        src=exact_patch(src, "Ytot_dem = (1 - m) * (Dpriv + ext) + noncash_g",
                        'domestic_payroll = float(iv["fiscal_payroll"]); Ytot_dem = (1 - m) * (Dpriv + ext) + noncash_g + m * domestic_payroll')
        src=exact_patch(src, "(gdp - noncash_g) / (1 - m) - ext",
                        "(gdp - noncash_g - m * domestic_payroll) / (1 - m) - ext")
        src=exact_patch(src, "M_imp = m * (hh_c_r + i_hh_r + firm_r + ext)",
                        "M_imp = m * (hh_c_r + i_hh_r + firm_r + ext - domestic_payroll)")
    if os.getenv("SPE_GOV_INCOME") in ("PAYROLL", "FULL"):
        src=exact_patch(src, '        pay = L.pay; frac_dom = 1 - m',
                        """        from IncomeProduction import payroll_split
        gov_wage, gov_emp, gov_imputed = payroll_split(float(iv["fiscal_payroll"]), comp, emp, imp)
        d.update(gov_compensation=float(iv["fiscal_payroll"]), gov_wage=gov_wage,
                 gov_employer=gov_emp, gov_imputed=gov_imputed,
                 private_wage=wages-gov_wage-gov_imputed, private_employer=emp-gov_emp,
                 gov_intermediate=float(iv["fiscal_supplies"]), gov_cfc=cfc["GG"],
                 gov_output_cost=float(iv["fiscal_payroll"]+iv["fiscal_supplies"])+cfc["GG"],
                 gov_final_before_sales=G_cash+cfc["GG"], gov_fiscal_cfc=float(iv["fiscal_depreciation"]))
        pay = L.pay; frac_dom = 1 - m""")
        src=exact_patch(src, 'pay("GOV", "NFC", "gov_payroll_via_producer_aggregate", float(iv["fiscal_payroll"]));',
                        'pay("GOV", "HH", "government_cash_wage", gov_wage); pay("GOV", "SS", "employer_contribution", gov_emp); pay("GOV", "HH", "government_imputed_compensation", gov_imputed);')
        src=exact_patch(src, 'pay("NFC", "HH", "wage", wages); pay("NFC", "SS", "employer_contribution", emp);',
                        'pay("NFC", "HH", "wage", wages-gov_wage-gov_imputed); pay("NFC", "SS", "employer_contribution", emp-gov_emp);')
    if os.getenv("SPE_GOV_INCOME") == "FULL":
        src=exact_patch(src, '        # ---------- (2) desired demand ----------',
                        """        owner_os = os_hh * P["owner_os_share"]
        owner_cfc = cfc["HH"] * P["owner_cfc_share"]
        owner_service = gdp * P["owner_service_ratio"]
        noncash_g += owner_service
        # ---------- (2) desired demand ----------""")
        src=exact_patch(src, 'hh_c_des = max(0.0, hh_c_des);',
                        'hh_c_des = max(0.0, hh_c_des-owner_service);')
        src=exact_patch(src, 'cash_in = hh_disp + iv["household_cash_gap"] + cfc["HH"] - repay',
                        'cash_in = hh_disp + iv["household_cash_gap"] + cfc["HH"] - owner_os - owner_cfc - repay')
        src=exact_patch(src, 'os_hh + cfc["HH"]); pay("NFC", "FIN",',
                        'os_hh + cfc["HH"] - owner_os - owner_cfc); pay("NFC", "FIN",')
        src=exact_patch(src, '        gdp_exp = (hh_c_r + npish_c',
                        '        gdp_exp = (owner_service + hh_c_r + npish_c')
        src=exact_patch(src, 'if par["hh_beh"]: st["C"] = hh_c_r',
                        'if par["hh_beh"]: st["C"] = hh_c_r + owner_service')
        src=exact_patch(src, 'HH_consumption=hh_c_r, HH_housing_inv=',
                        'HH_consumption=hh_c_r + owner_service, HH_market_consumption=hh_c_r, owner_service=owner_service, owner_os=owner_os, owner_cfc=owner_cfc, HH_housing_inv=')
        src=exact_patch(src, 'HH_saving=hh_disp - hh_c_r,',
                        'HH_saving=hh_disp - hh_c_r - owner_service,')
        src=exact_patch(src, 'pay("UNID", "GOV", "other_revenue_unclassified_payer", other_rev)',
                        """total_classified_revenue = 0.0
        for label, share in P["other_revenue_shares"].items():
            classified = min(max(0., other_rev-total_classified_revenue), iv["fiscal_other_revenue"]*share)
            pay("UNID", "GOV", label, classified)
            total_classified_revenue += classified
        pay("UNID", "GOV", "other_revenue_unclassified_payer", other_rev-total_classified_revenue)""")
    if os.getenv("SPE_FINANCE") in ("INTEREST", "FULL"):
        src=exact_patch(src,
                        'for s_, (r_, p_) in prop.items(): pay("CLR", s_, "property_income_received", r_); pay(s_, "CLR", "property_income_paid", p_)',
                        """from Finance import match_property
        self.interest_claims = match_property(L, prop, gdp, self.gdpO, P["interest_limits"],
                                              par["r_dep"], par["r_loan"])""")
        if not BANK_INCOME and os.getenv("SPE_PW_RULE"):
            raise ValueError("SPE_PW_RULE needs the bank income route")
        if BANK_INCOME:
            src=exact_patch(src, '        ben = float(ss["primary_expenditure"]);', """        from NativeBankIncome import replacement, post
        envelope = {"HH": (ph_rec + di, ph_pay + dlh),
                    "NFC": (pr("NFC_prop_rec") + dn, pr("NFC_prop_pay") + dl),
                    "FIN": (pr("FIN_prop_rec") + dl + dlh, pr("FIN_prop_pay") + di + dn),
                    "NPISH": (pr("NPISH_prop_rec"), pr("NPISH_prop_pay"))}
        plan = replacement(L, envelope, k, P["interest_limits"], par["r_dep"], par["r_loan"],
                           (iv.get("pw_dep_add", 0.), iv.get("pw_loan_add", 0.)))
        interest_delta = plan[2]
        ben = float(ss["primary_expenditure"]);""")
            src=exact_patch(src, '(ph_rec + di - ph_pay - dlh) - itx',
                            '(ph_rec + di - ph_pay - dlh + interest_delta["HH"]) - itx')
            src=exact_patch(src, ' + dn - dl) - ctx_n', ' + dn - dl + interest_delta["NFC"]) - ctx_n')
            src=exact_patch(src, 'self.interest_claims = match_property(L, prop, gdp, self.gdpO, P["interest_limits"],\n                                              par["r_dep"], par["r_loan"])',
                            'self.interest_claims = post(L, plan)')
        src=exact_patch(src, 'hh_disp + iv["household_cash_gap"]) * (1 + bp["income_shock"])',
                        'hh_disp + iv["household_cash_gap"] - iv["hh_old_cash"]) * (1 + bp["income_shock"])')
    if os.getenv("SPE_NATIVE_FIN"):
        src=exact_patch(src, 'repay = bp["amort_h"] * loan_h;',
            'repay = bp["amort_h"] * max(0., loan_h - iv.get("credit_inc_hh",0.));')
        src=exact_patch(src,'        d = dict(year=t)','        active_credit = "credit_approve_hh" in iv and not pd.isna(iv["credit_approve_hh"])\n        d = dict(year=t)\n        if active_credit:\n            old = L._open\n')
        src=exact_patch(src,'            hh_c_ok = min(hh_c_des, max(0., fund_h));', '            if active_credit:\n                old_room_h = room_h\n                cash_h = max(0., old[("HH","DEP")][0] - repay)\n                avail_h -= iv["credit_repay_hh"]+max(0.,iv.get("external_hh_spend",0.))\n                room_h += max(0.,iv["credit_approve_hh"])\n                fund_h = avail_h + room_h\n                d.update(credit_request_hh=max(0., hh_c_des+i_hh_des-avail_h-old_room_h),\n                         credit_funds_hh=cash_h)\n            hh_c_ok = min(hh_c_des, max(0., fund_h));')
        src=exact_patch(src,'            fin_repl = min(W_repl * self.sh_bus, fund_n);', '            if active_credit:\n                old_room_n = room_n\n                avail_n = max(0., avail_n + max(0.,iv.get("external_nfc_cash",0.)) - iv["credit_repay_nfc"] - max(0.,iv.get("gov_primary_nfc",0.)))\n                room_n += max(0.,iv["credit_approve_nfc"])\n                fund_n = avail_n + room_n\n                d.update(credit_request_nfc=max(0., (W_repl+W_exp)*self.sh_bus-avail_n-old_room_n),\n                         credit_funds_nfc=max(0.,old[("NFC","DEP")][0]))\n            fin_repl = min(W_repl * self.sh_bus, fund_n);')
        src=exact_patch(src,'        from IncomeProduction import payroll_split', '        if active_credit:\n            for sector, legacy_room, draw in (("HH",old_room_h,hh_borrow),("NFC",old_room_n,firm_borrow)):\n                key=sector.lower()\n                new_draw = max(0., draw-legacy_room)\n                principal = max(0.,iv["credit_repay_"+key])\n                d["credit_draw_"+key] = new_draw\n                d["credit_paid_"+key] = principal\n                L.repay_loan(sector,principal)\n        from IncomeProduction import payroll_split')
    if os.getenv("SPE_CORPORATE_FUNDING_PLAN") == "ON":
        if not os.getenv("SPE_NATIVE_FIN") or not os.getenv("SPE_DISCONTINUITY"):
            raise ValueError("firm plan requires the native credit and cash route")
        start = '                avail_n = max(0., avail_n + max(0.,iv.get("external_nfc_cash",0.))'
        a = src.index(start)
        b = src.index('            fin_repl = ', a)
        src = src[:a] + """                from CorporateFunding import plan as corporate_plan
                floor_open = bp["floor_n"] * (P["NFC_dep_obs"] if "NFC_dep_obs" in P else 367.9669) / 600.0 * iv["funding_prior_nominal"]
                funding_inputs = dict(opening=max(0.,old[("NFC","DEP")][0]), restricted=DIAG_RESTRICT(max(0.,old[("NFC","DEP")][0]),floor_open),
                    floor=floor_open, commitments=max(0.,iv["credit_repay_nfc"])+max(0.,iv.get("gov_primary_nfc",0.)),
                    operating_cash=IF+iv["firm_cash_gap"], maintenance=W_repl*self.sh_bus,
                    expansion=W_exp*self.sh_bus, legacy_room=old_room_n, approval=max(0.,iv["credit_approve_nfc"])*DIAG_BANK)
                funds = corporate_plan(**funding_inputs)
                application = iv.get("workingcap_opening")
                request = funds["credit_request"]
                if application is not None:
                    from StagedNFC import execute
                    funds, request = execute(funding_inputs, funds, application)
                    d["CFP_opening_application"] = request
                    d["CFP_opening_planned_own"] = application["investment_self_funds"]
                    d["CFP_opening_planned_investment"] = application["planned"]
                    d["CFP_opening_contract_shortfall"] = application["unfunded_prior_uses"]
                avail_n = funds["investment_self_funds"]
                room_n = funds["investment_budget"] - avail_n
                fund_n = funds["investment_budget"]
                d.update(credit_request_nfc=request,
                         credit_funds_nfc=max(0.,old[("NFC","DEP")][0]))
                d.update({"CFP_"+key:value for key,value in funds.items()})
                d["CFP_expected_operating_cash_lagged"] = iv["funding_prior_cash"]
                d["CFP_legacy_floor_at_trial_gdp"] = floor_n
""" + src[b:]
    if os.getenv("SPE_HOUSEHOLD") in ("H1","H3"):
        src=exact_patch(src, "            hh_c_ok = min(hh_c_des, max(0., fund_h));",
                        """            from NativeHousehold import consumption
            from InitialAlign import propensity
            ALIGN_APC = lambda a0, P_: propensity(a0, P_)[0]
            hh_cash_current = hh_disp + iv["household_cash_gap"] - iv["hh_old_cash"] - owner_os
            hh_committed = repay + iv["credit_repay_hh"] + max(0.,iv.get("external_hh_spend",0.))
            hh_c_des, hh_c_limit, hh_available_cash, hh_trace = consumption(
                st, hh_cash_current, iv["hh_old_cash"], dep_h, hh_committed, ALIGN_APC(self.apc0, P), L.A["HH"]["BOND"])
            price_factor = iv.get("policy_merchant_price_factor",1.)
            hh_c_des *= price_factor
            pw_c_base = hh_c_des
            hh_c_des = max(0., hh_c_des*iv.get("pw_c_factor",1.) + iv.get("pw_wealth_add_nominal",0.)*price_factor)
            i_hh_des *= iv.get("pw_inv_factor",1.)
            d.update(PW_C_before=pw_c_base, PW_C_after=hh_c_des, HH_I_desired=i_hh_des)
            hh_c_limit = max(0., hh_c_limit + (hh_c_des - pw_c_base)/price_factor)
            hh_c_limit = min(hh_available_cash, hh_c_limit * price_factor)
            # The enlarged withdrawal pool covers consumption only. Housing retains its legacy funding envelope.
            avail_h = max(hh_c_limit, min(max(0.,avail_h), hh_available_cash))
            fund_h = avail_h + room_h
            d.update(hh_trace, credit_request_hh=max(0.,hh_c_limit+i_hh_des-avail_h-old_room_h))
            hh_c_ok = min(hh_c_limit, max(0., fund_h));""")
    # 2026 remains the unchanged anchor. No baseline future-year rows enter BehRun.
    if os.getenv("SPE_GOV_MARKET"):
        src=exact_patch(src, '        if iss: L.issue_bond("GOV", "FIN", iss)', """        primary_hh = float(iv.get("gov_primary_hh",0.))
        if primary_hh: L.issue_bond("GOV", "HH", primary_hh)
        primary_nfc = float(iv.get("gov_primary_nfc",0.))
        if primary_nfc: L.issue_bond("GOV", "NFC", primary_nfc)
        if iss-primary_hh-primary_nfc: L.issue_bond("GOV", "FIN", iss-primary_hh-primary_nfc)""")
    if os.getenv("SPE_DISCONTINUITY"):
        src=exact_patch(src, '            fin_repl = min(W_repl * self.sh_bus, fund_n);',
                        """            d.update(D_nfc_deposit_open=dep_n,D_nfc_loan_open=loan_n,
                     D_nfc_operating_cash_raw=IF+iv["firm_cash_gap"],
                     D_nfc_cash_gap=iv["firm_cash_gap"],D_nfc_deposit_draw=bp["dd_n"]*max(0.,dep_n-floor_n),
                     D_nfc_cash_before_credit=avail_n,
                     D_legacy_credit_room=old_room_n,D_native_credit_approval=iv["credit_approve_nfc"],
                     D_external_sale_cash=iv.get("external_nfc_cash",0.),
                     D_principal=iv["credit_repay_nfc"],D_nfc_gov_purchase=iv.get("gov_primary_nfc",0.),
                     D_nfc_investment_budget=fund_n,D_business_share=self.sh_bus,
                     D_hh_cash_before_credit=avail_h,D_hh_cash_gap=iv["household_cash_gap"],
                     D_hh_deposit_open=dep_h,D_hh_credit_room=room_h,
                     D_hh_external_and_bond_spend=iv.get("external_hh_spend",0.))
            fin_repl = min(W_repl * self.sh_bus, fund_n);""")

    if os.getenv("SPE_S1_INTERVENTION") == "EXPORTS":
        src=exact_patch(src, "X = self.x_ratio * gdp",
                        "X = self.x_ratio * gdp * (0.25 if t == 2027 else 1.0)")
    if os.getenv("SPE_S1_CASH_DELIVERY") == "DIAGNOSTIC":
        src=exact_patch(src,"            if Ytot_dem > gdp:",
                        """            gross_order_ceiling = gdp + iv["cash_delivery_wedge"]
            if Ytot_dem > gross_order_ceiling:""")
        src=exact_patch(src,"(gdp - noncash_g - m * domestic_payroll) / (1 - m) - ext",
                        "(gross_order_ceiling - noncash_g - m * domestic_payroll) / (1 - m) - ext")
    import ImportTax
    if ImportTax.mode():
        f_ = 'float(iv.get("import_tax_factor",1.))'
        src=exact_patch(src, 'buy("HH", "consumption_incl_vat", hh_c_r)',
                        'hh_imp = m*hh_c_r/'+f_+'; pay("HH","NFC","consumption_incl_vat",hh_c_r-hh_imp); pay("HH","ROW","consumption_incl_vat_import_content",hh_imp)')
        src=exact_patch(src, "M_imp = m * (hh_c_r + i_hh_r + firm_r + ext - domestic_payroll)",
                        "M_imp = m * (hh_c_r/"+f_+" + i_hh_r + firm_r + ext - domestic_payroll)")
        src=exact_patch(src, "+ noncash_g + m * domestic_payroll", "+ noncash_g + m * domestic_payroll + m*hh_c_ok*(1.0-1.0/"+f_+")")
        src=exact_patch(src, "/ Dpriv) if Dpriv > 0", "/ (Dpriv + m*hh_c_ok*(1.0-1.0/"+f_+")/(1-m))) if Dpriv > 0")
        if ImportTax.m_consistent():
            # The engine moves consumption orders to replacement investment "preserving total domestic orders". With the
            # ex-tax household import a yen of consumption carries (1-m/f) of domestic orders and a yen of investment (1-m),
            # so the consumption cut is gain/k, k=(1-m/f)/(1-m), and GDP imports are restated at the post-shift quantities.
            src=exact_patch(src, "            transfer, _, _ = allocate(", "            transfer, donor_, _ = allocate(")
            src=exact_patch(src, "            firm_r += transfer\n            hh_c_r -= transfer\n",
                            "            k_ = (1.0-m/"+f_+")/(1.0-m) if par['gov_id'] else 1.0\n"
                            "            transfer = min(transfer, donor_*k_); cut_ = transfer/k_\n"
                            "            firm_r += transfer\n            hh_c_r -= cut_\n"
                            "            if par['gov_id']:\n                M_imp += m*(transfer - cut_/"+f_+"); d['M'] = M_imp\n")
        extra_=[]
        if ImportTax.npish():
            # NPISH consumption = ratio x household consumption (tax inclusive), so its foreign payment moved with the domestic rate.
            src=exact_patch(src, 'buy("NPISH", "consumption", npish_c - (cfc["NPISH"] if par["gov_id"] else 0.0))',
                            'n_imp = m*(npish_c/'+f_+' - cfc["NPISH"]); pay("NPISH","NFC","consumption",(npish_c - cfc["NPISH"])-n_imp); pay("NPISH","ROW","consumption_import_content",n_imp)')
            src=exact_patch(src, "M_imp = m * (hh_c_r/"+f_+" + i_hh_r + firm_r + ext - domestic_payroll)",
                            "M_imp = m * (hh_c_r/"+f_+" + i_hh_r + firm_r + ext - domestic_payroll) - m*npish_c*(1.0-1.0/"+f_+")")
            src=exact_patch(src, "+ noncash_g + m * domestic_payroll + m*hh_c_ok*(1.0-1.0/"+f_+")",
                            "+ noncash_g + m * domestic_payroll + m*hh_c_ok*(1.0-1.0/"+f_+") + m*npish_c*(1.0-1.0/"+f_+")")
            src=exact_patch(src, "(1 - m) - ext) / (Dpriv", "(1 - m) - ext - m*npish_c*(1.0-1.0/"+f_+")/(1-m)) / (Dpriv")
            extra_.append('IMPORT_RATE('+f_+', float(iv.get("import_tax_food_share",0.0)))*m*(npish_c/'+f_+' - cfc["NPISH"])')
        if ImportTax.route_shares():
            extra_.append('ROUTE_TAX(float(iv["import_tax_standard_rate"]), ROUTE_SHARES, {"HH_CAPEX":m*i_hh_r,"NFC_CAPEX":m*biz_nfc,"FIN_CAPEX":m*biz_fin,"GOV_CAPEX":m*i_gg,"NPISH_CAPEX":m*i_np,'
                          '"GOV_SUPPLIES":m*float(iv["fiscal_supplies"]),"EXPORT_CONTENT":m*X})')
        extra_=' + '.join(extra_) or '0.0'
        src=exact_patch(src, 'pay("NFC", "GOV", "consumption_tax", vat);',
                        'it_, cr_, dom_, ref_ = IMPORT_SPLIT(vat, m*hh_c_r/'+f_+', IMPORT_RATE('+f_+', float(iv.get("import_tax_food_share",0.0))), '+extra_+'); '
                        'pay("NFC", "GOV", "consumption_tax", dom_); pay("NFC", "GOV", "import_consumption_tax", it_); pay("GOV", "NFC", "consumption_tax_refund", ref_) if ref_ > 0 else None;')
    import ExportDemand as XD
    if XD.demand():   # M24k: export orders from a policy-common real path instead of the same-year nominal GDP ratio
        src=exact_patch(src, "X = self.x_ratio * gdp", "X = EXPORT_REAL(t, self.x_ratio)*defl")
        src=exact_patch(src, "            hh_c_r, i_hh_r, firm_r = hh_c_ok * s, i_hh_ok * s, firm_ok * s\n",
                        "            d.update(EX_real_orders=X/defl, EX_order_nominal=X)\n"
                        "            hh_c_r, i_hh_r, firm_r = hh_c_ok * s, i_hh_ok * s, firm_ok * s\n")
    import InvestFunds   # M24m (default OFF): patches apply only when a switch is set
    if InvestFunds.active():
        src=exact_patch(src, "                old_room_n = room_n\n", "                old_room_n = INV_ROOM(room_n); room_n = old_room_n\n")
        src=exact_patch(src, "fin_repl = min(W_repl * self.sh_bus, fund_n); fin_exp = min(W_exp * self.sh_bus, fund_n - fin_repl)",
                        "fin_repl, fin_exp = INV_ORDERS(W_repl * self.sh_bus, W_exp * self.sh_bus, fund_n, self.m_ratio)")
    import RowSettlement
    if RowSettlement.credit_years() is not None:   # M24l diagnostic: trade-credit limit on export deliveries
        xl_ = "X = EXPORT_REAL(t, self.x_ratio)*defl" if XD.demand() else "X = self.x_ratio * gdp"
        src=exact_patch(src, xl_, xl_+"; X_ord = X; X = CREDIT_LIMITED(X_ord, float(iv['export_exposure_open'])); "
                        "d.update(EX_credit_order=X_ord, EX_unfilled_credit=X_ord - X, EX_exposure_open=float(iv['export_exposure_open']))")
    if XD.supply():   # M24k: capacity shortage falls on exports and private domestic demand in the same proportion
        de_ = "Dpriv"
        if ImportTax.mode():
            de_ = '(Dpriv + m*hh_c_ok*(1.0-1.0/float(iv.get("import_tax_factor",1.)))/(1-m))'
        src=exact_patch(src, "            hh_c_r, i_hh_r, firm_r = hh_c_ok * s, i_hh_ok * s, firm_ok * s\n",
                        "            s2_ = EXPORT_SHARE(s, "+de_+", X); lost_ = X*(1.0-s2_) if s2_ != s else 0.0\n"
                        "            d.update(RAT_unrealised_X=lost_, EX_private_only_scale=s, EX_supply_clamp=int(s <= 0.0))\n"
                        "            X -= lost_; ext -= lost_; s = s2_\n"
                        "            hh_c_r, i_hh_r, firm_r = hh_c_ok * s, i_hh_ok * s, firm_ok * s\n")
    if XD.shift():    # M24k control: no consumption-to-replacement-investment shift
        src=exact_patch(src, "            from Growth import allocate\n", "            from ExportDemand import shift_none as allocate\n")
    if XD.npish_investment():   # M24k: NPISH investment = base-year real volume x investment price
        src=exact_patch(src, "i_np = self.npish_i_ratio * gdp",
                        'i_np = NPISH_VOLUME(self.npish_i_ratio)*float(iv.get("native_investment_quote",defl))')
    st_cfc = os.getenv("SPE_STRUCT_CFC", "")
    st_cap = os.getenv("SPE_STRUCT_CAPITAL", "")
    st_eps = float(os.getenv("SPE_STRUCT_EXPORT_ELAST", "0") or 0)
    st_ratio = float(os.getenv("SPE_STRUCT_CAPITAL_RATIO", "1") or 1)
    demand_weight = float(os.getenv("SPE_DEMAND_INVESTMENT_WEIGHT", "0"))
    if not 0 <= demand_weight <= 1 or demand_weight and st_cap != "USER_COST":
        raise ValueError("Demand investment requires USER_COST and a weight in [0, 1]")
    from InvestmentResponse import target as response_target
    if st_cfc not in ("", "REPLACEMENT_COST") or st_cap not in ("", "USER_COST") or not 0 <= st_eps <= 2 or not .7 <= st_ratio <= 1.3:
        raise ValueError("SPE_STRUCT switch out of range")
    if st_cfc:
        src=exact_patch(src, 'dep_nom = float(iv["depreciation"]) * defl', 'dep_nom = float(iv["depreciation"]) * float(iv.get("native_investment_quote", defl))')
        src=exact_patch(src, 'r_e = (os_nfc + os_fin) / (float(iv["capital_open"]) * defl)', 'r_e = (os_nfc + os_fin) / (float(iv["capital_open"]) * float(iv.get("native_investment_quote", defl)))')
    if st_cap:
        src=exact_patch(src, 'repl_w = dep_real * (cs["NFC"] + cs["FIN"]); exp_w = bp["phi_e"] * self.vK * max(0.0, Yexp - bp["u_star"] * defl_cap) * psi',
                        'repl_w, exp_w, ks_, kd_, v_, itrace = STRUCT_ORDERS(st, iv.get("research_investment_signal"), self.vK, float(iv["capital_open"]), defl_cap, Yexp, dep_real, cs["NFC"] + cs["FIN"], float(iv.get("native_investment_quote", defl)) / defl, bp, float(iv.get("research_capacity_disruption", 1.0))); d.update(STRUCT_k_supply=ks_, STRUCT_k_demand=kd_, STRUCT_ratio=v_); d.update(itrace); repl_w *= iv.get("pw_inv_factor",1.); exp_w *= iv.get("pw_inv_factor",1.)')
        src=exact_patch(src, 'dep_real*iv.get("native_investment_quote",defl),', 'd["F_repl_wanted"],')
    if st_eps:
        src=exact_patch(src, "X = EXPORT_REAL(t, self.x_ratio)*defl", "X = EXPORT_REAL(t, self.x_ratio)*STRUCT_EXPORT(t, defl)*((float(iv['capacity'])/580.0) if DIAG_EXPORT else 1.0)*defl")
    def struct_orders(st, signal, vk, K, cap, yexp, dep, share, rel, bp, disruption=1.0):
        # SPE_TARGET_CAPACITY=EX_DISRUPTION: the long-run capital target ignores the temporary, scheduled event loss.
        cap, yexp = cap / disruption, yexp / disruption
        import Growth  # capital scope reference: the capital at which the production function gives 580
        v0 = Growth.INITIAL_CAPITAL / 580.0
        if not 3.0 < v0 < 4.5:
            raise ValueError(("unexpected capital reference", v0))
        rel0 = st.setdefault("struct_rel0", rel)
        v = v0 * st_ratio * rel0 / rel
        sigma = os.getenv("SPE_INVEST_SUBSTITUTION", "")
        if sigma:   # research: desired capital-output ratio responds to the relative capital price with elasticity sigma
            sigma = float(sigma)
            if not 0.0 < sigma <= 1.5:
                raise ValueError("SPE_INVEST_SUBSTITUTION out of range (0, 1.5]")
            v = v0 * st_ratio * (rel0 / rel) ** sigma
        ks = K * (v * cap / K) ** (1.0 / (1.0 - .35))
        kd = v * yexp / bp["u_star"]
        import WageScarcity
        ws_ks, ws_kd = WageScarcity.capital_factors()
        if ws_ks != 1.0:
            ks, kd = ks * ws_ks, kd * ws_kd
        legacy_target = min(ks, kd)
        capital_target, trace = response_target(
            signal, demand_weight, legacy_target, K, cap, yexp, v, bp["u_star"], ks
        )
        if os.getenv("SPE_DIAG_INVEST") and signal is not None:
            realized_, orders_, prior_capacity_ = signal[0], signal[1], signal[2]
            capital_target = v * (yexp + min(max(0.0, orders_ - realized_), 0.3 * prior_capacity_)) / bp["u_star"]
            trace["research_target_capital"] = capital_target
        gross = max(0.0, (dep + bp["phi_e"] * (capital_target - K)) * share)
        return min(dep * share, gross), max(0.0, gross - dep * share), ks, kd, v, trace
    def struct_export(t, price):
        import json
        ref = float(json.loads(os.environ["SPE_RISK_OPTIONS"])["b103_external_reference"])
        import ExternalGov as EG
        return (price / ((600.0 / 580.0) * (1.0 + ref) ** (t - 2026) * EG.fx(t))) ** (-st_eps)
    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))
    ns=dict(vars(behavior_run),DIAG_EXPORT=DIAG_EXPORT,DIAG_BANK=0.0 if os.getenv("SPE_DIAG_CREDIT")=="OFF" else 1.0,DIAG_RESTRICT=(lambda o,f: max(0.,o-f)) if os.getenv("SPE_DIAG_LIQUIDITY") else (lambda o,f: 0.),STRUCT_ORDERS=struct_orders,STRUCT_EXPORT=struct_export,CREDIT_LIMITED=RowSettlement.credit_limited,INV_ROOM=InvestFunds.room,INV_ORDERS=InvestFunds.orders,EXPORT_REAL=(__import__('ExternalGov').real_orders if os.getenv('SPE_XD_WORLD') else XD.real_orders),EXPORT_SHARE=XD.share,NPISH_VOLUME=XD.npish_volume,IMPORT_SPLIT=ImportTax.split,IMPORT_RATE=ImportTax.basket_rate,ROUTE_TAX=ImportTax.route_tax,ROUTE_SHARES=ImportTax.route_shares())
    exec(compile(src,str(claude/"Code/behavior_run.py"),"exec"),ns)
    return ns["BehRun"](str(anchor),str(opening),p,
        {"hh_beh":True,"firm_beh":True,"gov_id":True}, label="M21_AGENT_ON")


def configure(a):
    sys.path.insert(0,str(a.work/"Code"))
    from Connect import load_baseline
    d=load_baseline(a.income/"Data/Baseline_Intake_2026.json")
    contract=json.loads((a.claude/"Data/Demand_Formation_Contract.json").read_text())
    assert contract["schema"]=="spe-demand-formation-v1" and contract["model_year_range"]==[2026,2055]
    sys.path.insert(0,str(a.claude/"Code"))
    from income_model import build_params
    from observed_loader import Obs
    p=build_params(Obs(str(a.statistics)))
    obs={r["item"]:r["value"] for r in d["observed_accounts"] if r["status"]=="OBSERVED"}
    common=set(p)&set(obs)
    assert {"gdp_gdp","HH_comp","HH_disp","HH_cons"} <= common
    assert all(math.isclose(p[k],obs[k],rel_tol=0,abs_tol=TOL) for k in common)
    print("Baseline and demand contracts linked",len(common),flush=True)
    return p


def plotless_demography(repo):
    import io
    demo=pd.read_csv(io.BytesIO(pinned(repo,DEM,DX+"/SQ_Annual_Population_Labor_A_Core_GDP_2026_2055.csv"))).set_index("year")
    cells=pd.read_csv(io.BytesIO(pinned(repo,DEM,DX+"/SQ_Age_Sex_Employment_Cells_2026_2055.csv")))
    out=demo[["population","L_used","elderly","japanese","foreign","under15","working_age"]].copy()
    out["age75"]=cells.loc[cells.age_lower>=75].groupby("year").persons.sum()
    import Extend
    return Extend.demography(out,cells)


def supply_basis():
    """M24ae: "VOLUME" puts the capacity ceiling on quantities (consumer price factor removed).  Default OFF."""
    v = os.getenv("SPE_SUPPLY_BASIS", "")
    if v not in ("", "VOLUME"):
        raise ValueError("SPE_SUPPLY_BASIS must be VOLUME or unset")
    if v and os.getenv("SPE_IMPORT_TAX", "") != "SEPARATE":
        raise ValueError("SPE_SUPPLY_BASIS=VOLUME needs SPE_IMPORT_TAX=SEPARATE")
    return v == "VOLUME"


def elderly_labor_bound(cells, year, mode):
    """M24ae upper-bound sensitivity (not a policy effect): 65-74 year olds not yet receiving the pension are
    employed at the observed 60-64 rate of the same nationality and sex."""
    from NativeSSPolicy import start_age
    c = cells.loc[cells.year == year]
    ref = c.loc[c.age_lower == 60].set_index(["nationality", "sex"]).employment_rate
    total = 0.0
    for low in (65, 70):
        not_paid = sum(1.0 - min(1.0, max(0.0, a + 1 - start_age(year - (a - 65), mode))) for a in range(low, low + 5)) / 5.0
        band = c.loc[c.age_lower == low].set_index(["nationality", "sex"])
        total += float((band.persons * (ref - band.employment_rate)).sum()) * not_paid
    return total


def isolated(state, year, n, iv, fiscal):
    trial=deepcopy(state)
    trial.N=pd.DataFrame([n],index=[year])
    trial.I=pd.DataFrame([iv],index=[year])
    trial.A=pd.DataFrame([{"gg_pb":fiscal["GENERAL_GOVERNMENT"]["pb"]}],index=[year])
    trial.F={s:pd.DataFrame([row],index=[year]) for s,row in fiscal.items()}
    if iv.get("ss_benefit_link"):   # M24r: per-year shares, always re-derived from the unchanged anchor shares
        trial.ss_share_base = getattr(state, "ss_share_base", None) or (state.cash_share, state.mk_share)
        trial.cash_share, trial.mk_share = iv["ss_benefit_link"]
    if iv.get("ss_policy_obs"):
        trial.ss_policy_obs = iv["ss_policy_obs"]
    if iv.get("ss_burden_obs"):
        trial.ss_burden_obs = iv["ss_burden_obs"]
    ledger_basis = iv.get("ss_ledger")   # M24s: ledger-only adjustment of the funds' row; fiscal books are unchanged
    if ledger_basis or iv.get("ss_own_revenue") is not None:
        row = trial.F["SOCIAL_SECURITY"]
        if ledger_basis:
            trial.cash_share, trial.mk_share, netted = ledger_basis
            row.loc[year, "primary_expenditure"] -= netted
            row.loc[year, "primary_revenue"] -= netted
        if iv.get("ss_own_revenue") is not None:
            row.loc[year, "primary_revenue"] += iv["ss_own_revenue"]
    trial.year(year)
    trial.patient_claim = iv.get("patient_claim")
    trial.fin_dividend_limit = iv.get("credit_dividend_limit")
    trial.external_bank_room = iv.get("external_bank_room")
    trial.asset_sale_room = iv.get("asset_sale_room")
    trial.gov_plan = iv.get("gov_plan")
    trial.pension_quote = iv.get("pension_quote")
    trial.ss_fund_quote = iv.get("ss_fund_quote")
    trial.f_repay = iv.get("f_repay",0.)
    trial.f_repay_cash = iv.get("f_repay_cash")
    trial.surplus_redeem = iv.get("surplus_redeem",0.)
    trial.ss_finance = iv.get("ss_finance")
    trial.ss_link_row = iv.get("ss_link_row") or {}
    trial.cb_receipt = iv.get("cb_receipt",0.)
    if os.getenv("SPE_FISCAL_CASH") == "ON":
        apply_cash(trial, getattr(state, "cash_state", None), year)
    else:
        settle_trial(trial,year)
    return trial


def settle_trial(trial,year):
    ledger = trial.led
    accrued = trial.rows[-1]
    # Project booked expenses into cash and bilateral outstanding claims.
    # Reopen only this year's snapshots. Preserve the same opening state.
    ledger.snapshots = [r for r in ledger.snapshots if r[0] != year]
    unpaid, funding = settle(ledger)
    trial.unpaid.extend(unpaid)
    trial.funding.extend(funding)
    for _, debtor, creditor, _, _, value in unpaid:
        ledger.L[debtor]["ARREARS"] += value
        ledger.A[creditor]["ARREARS"] += value
    if os.getenv("SPE_CROSS_LOSS"):
        from NativeLoss import bond_postings
        bond_postings(ledger)
    ledger.end_year()
    for sector in ledger.A:
        accrued["DEP_"+sector] = ledger.A[sector]["DEP"]
        accrued["AP_"+sector] = ledger.L[sector]["ARREARS"]
        accrued["AR_"+sector] = ledger.A[sector]["ARREARS"]
        nw = trial._nw(sector)
        assert abs(nw-accrued["NW_"+sector]) <= TOL
        trial.nw_prev[sector] = nw
    return trial


def apply_cash(trial, opening, year):
    from CashBridge import FUN, cash_trial

    ledger = trial.led
    row = trial.rows[-1]
    if os.getenv("SPE_HH_ASSET") == "ON" and "hh_asset_scheduled_principal" in trial.I.columns:
        row["HH_asset_scheduled_principal"] = float(trial.I.loc[year, "hh_asset_scheduled_principal"])
    mode = os.getenv("SPE_ENTERPRISE", "")
    basis = None
    if mode:
        from Enterprise import MODES, SECTORS
        if mode not in MODES or os.getenv("SPE_CLAUDE_PROPERTY") != "JOINT":
            raise ValueError("Enterprise trial needs the fixed JOINT routing")
        basis = {
            sector: (row["os_" + sector.lower()],
                     row["cfc_model_nominal"] * trial.P[sector + "_CFC"] / trial.P["gdp_cfc"],
                     sum(value for y, payer, _, label, value in ledger.flows
                         if y == year and payer == sector and label.startswith("capex_purchase")))
            for sector in SECTORS
        }
    external_config = None
    if getattr(trial,"external_bank_room",None) is not None:
        external_config = dict(bank_room=trial.external_bank_room, floor=row["HH_floor"],
            hh_draw=ledger.sector_acct[(year,"HH")].get("fin:loan_draw",0.))
        if trial.asset_sale_room is not None:
            external_config["sale_room"]=trial.asset_sale_room
        if getattr(trial,"gov_plan",None) is not None:
            external_config["gov_plan"]=trial.gov_plan
            external_config["hh_target"]=row["HH_C_desired"]
            external_config["nfc_floor"]=row["F_floor"]
            if getattr(trial,"cb_state",None) is not None:
                external_config["cb_receipt"]=trial.cb_receipt
    pension_draw = pension_drawn = pension_forgone = 0.
    fund_quote = getattr(trial,"ss_fund_quote",None)
    if fund_quote:
        import NativePensionDraw
        NativePensionDraw.post(ledger, math.fsum(fund_quote["draw"].values()))
    if getattr(trial,"pension_quote",None):
        import NativePensionDraw
        pension_draw = trial.pension_quote["draw"]
        pension_drawn = trial.pension_quote["drawn_cumulative"] - pension_draw
        NativePensionDraw.post(ledger, pension_draw)
        pension_forgone = trial.pension_quote["income_forgone"]
    # research fix (latent in the fixed code): a year without redemption must not inherit the previous year's paid amounts
    trial.f_repay_paid, trial.surplus_paid = {}, {}
    if getattr(trial,"f_repay",0.):
        from NativeDebtRoll import post_redemption
        trial.f_repay_paid = post_redemption(ledger, trial.f_repay, getattr(trial,"f_repay_cash",None))
    if getattr(trial,"surplus_redeem",0.):   # M24ag (default OFF): refunding reduced by accumulated government cash
        from NativeDebtRoll import post_redemption
        trial.surplus_paid = post_redemption(ledger, trial.surplus_redeem)
    trial.cash_state, trial.cash_result, trial.cash_gap = cash_trial(
        ledger, opening, row["gdp_nominal"], getattr(trial, "patient_claim", None),
        row.get("os_nfc",0.)+row.get("os_fin",0.)-float(trial.N.loc[year,"corporate_tax"]),
        row.get("os_nfc",0.)+row.get("os_fin",0.), basis, mode, getattr(trial, "fin_dividend_limit", None), external_config, getattr(trial,"anchor_formation",None) if year==2026 else None,
        pension_draw, pension_drawn, pension_forgone, getattr(trial,"ss_finance",None), fund_quote)
    if getattr(trial,"fin_sector_book",None) is not None:
        from NativeSector import coupon_allocation
        trial.cash_result["sector_coupon"]=coupon_allocation(
            trial.fin_sector_book, ledger._open[("FIN","BOND")][0], trial.cash_result["ledger"])
    if getattr(trial,"cb_state",None) is not None:
        import NativeCB as CB
        trial.cash_result["cb_plan"]=CB.trial(os.environ["SPE_CB_INCOME"],trial.cb_state,
                                 trial.fin_sector_book,trial.cash_result["sector_coupon"])
    if os.getenv("SPE_HOUSEHOLD") in ("H2","H3"):
        row.update({"HH_choice_"+key:value for key,value in trial.cash_result.get("household_choice",{}).items()})
    if "native_supply" in trial.I.columns:
        from NativeTrade import commit_contingent_orders, is_purchase, post_accrual, settle
        gross_domestic = math.fsum(order for _, _, seller, item, order, _ in trial.cash_result["ledger"]
                                   if seller == "NFC" and is_purchase(item))
        # Reserve modeled own-account production and net exports before allocating
        # the domestic purchase envelope. Import content has its own counterparty.
        remainder = row["gdp_expenditure_side"] - gross_domestic
        supply = float(trial.I.loc[year,"native_supply"]) - remainder
        trade = settle(trial.cash_result["ledger"], trial.cash_result["repayments"],
                       getattr(trial,"native_trade_credit",{}), getattr(trial,"native_trade_orders",{}),
                       int(os.environ["SPE_TRADE_DAYS"]), supply)
        trial.native_trade_trial = trade
        cuts = commit_contingent_orders(year,trial.cash_state,trial.cash_result,trade[3])
        post_accrual(ledger, row, cuts)
        for payer, payee, item, amount in cuts:
            if not item.startswith(("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")):
                trial.cash_gap[payer] -= amount
                trial.cash_gap[payee] += amount
    if os.getenv("SPE_HH_ASSET") == "ON":
        from NativeHHAsset import quote
        plan = getattr(trial, "gov_plan", None)
        detail = quote(ledger, opening, trial.cash_state, trial.cash_result, row, plan)
        trial.cash_result["hh_asset"] = detail
        if os.getenv("SPE_ROW_FA_HH"):   # D series (default OFF): carried to next year's ROW funding bid
            trial.cash_state["hh_foreign_demand_prior"] = detail["foreign_demand"]
        if plan is not None:
            market = trial.cash_result["government_market"]
            market["hh_wish"] = detail["bond_approval"]
            market["combined_wish"] = detail["bond_demand"]
            market["hh_cash"] = detail["investable"]
    deposits = trial.cash_state["dep"]
    ledger.snapshots = [entry for entry in ledger.snapshots if entry[0] != year]
    for sector in ledger.A:
        if sector == "FIN":
            continue
        cash = sum(deposits[key] for key in FUN.values()) if sector == "SS" else deposits.get(sector, 0.)
        ledger._dep(sector, cash - ledger.A[sector]["DEP"], "cash_projection")
        row["DEP_" + sector] = cash
    def outstanding(sector, side):
        names = FUN.values() if sector == "SS" else (sector,)
        return sum(line["out"] for line in trial.cash_state["arrears"] if line[side] in names)

    if os.getenv("SPE_CROSS_LOSS"):
        from NativeLoss import bond_postings
        bond_postings(ledger)
    ledger.end_year()
    for sector in ledger.A:
        row["AP_" + sector] = outstanding(sector, "payer")
        row["AR_" + sector] = outstanding(sector, "payee")
        trial.nw_prev[sector] = trial._nw(sector)
    if external_config is not None:
        ext = trial.cash_result["external_positions"]
        for sector,key in (("HH","investor_close"),("FIN","bank_close")):
            row["AR_"+sector] += ext[key]
            row["AR_NFC"] -= ext[key]
        row["HH_networth_with_external_claim"] = trial._nw("HH")+ext["investor_close"]
        row["NFC_networth_with_reassigned_claims"] = trial._nw("NFC")-ext["investor_close"]-ext["bank_close"]
    row["HH_cash_resource"] = row["HH_disposable"] + trial.cash_gap["HH"] - row.get("owner_os", 0.0)
    trial.hh_old_cash = sum(amount*((payee=="HH")-(payer=="HH"))
                            for _,payer,payee,_,_,amount in trial.cash_result["repayments"])
    if os.getenv("SPE_HOUSEHOLD") in ("H1","H3"):
        from NativeHousehold import current_cash
        trial.hh_cash_target = current_cash(trial.cash_result["ledger"]) - row["HH_disposable"] + row.get("owner_os",0.) + trial.hh_old_cash
    if "row_funding" in trial.cash_result:
        funding = trial.cash_result["row_funding"]
        trial.hh_cash_target += funding["hh_coupon"]
        row["HH_cash_resource"] += funding["hh_coupon"]
        for holder,prefix in (("HH","hh"),("NFC","nfc")):
            row["AR_"+holder] += funding[prefix+"_bond_face"]
        row["AP_ROW"] += funding["row_bond_face"] + funding["coupon_overdue"]
    if os.getenv("SPE_FINANCE") in ("INTEREST", "FULL"):
        row["HH_old_arrears_net_cash"] = trial.hh_old_cash


def main(a):
    from time import monotonic
    start=monotonic()
    p=configure(a)
    demo,cells=plotless_demography(a.repo)
    growth_path=a.native_stage/"Growth.py"
    source=exact_patch(growth_path.read_text(),"        realized = uniform+transfer",
                       "        realized = state.get('agent_realized',uniform+transfer)")
    if os.getenv("SPE_AC_TECH_SERIES"):  # M24 diagnostic candidate (default OFF): per-year technology growth list replaces the scalar
        source=exact_patch(source,'self.technology *= 1. + self.options["b10_technology_growth"]',
                           'self.technology *= 1. + (self.options["b10_technology_growth"][i-1] if isinstance(self.options["b10_technology_growth"], list) else self.options["b10_technology_growth"])')
    growth_path.write_text(source)
    sys.path.insert(0,str(growth_path.parent))
    spec=importlib.util.spec_from_file_location("Growth",growth_path)
    Growth=importlib.util.module_from_spec(spec)
    sys.modules["Growth"]=Growth
    spec.loader.exec_module(Growth)
    if CAPITAL_SCOPE:
        initialise_scope(Growth)
    from Price import DomesticPricePath
    from Income import formation
    fs=fixed(a.cache,"f6861604ce1107a42247b6407b877f704798c744","handoff/*/Run.py")
    fq=runpy.run_path(str(fs))
    sim=runpy.run_path(str(fixed(a.cache,"656fe2b9e686e22bab3de449dbafb20c69a61ca7","handoff/*/Fiscal_Overlay.py")))["simulate"]
    fa=pd.read_csv(fs.parent/"Annual.csv")
    fa=fa.loc[(fa.year==2026)&(fa.condition=="C")&(fa.variant=="CENTRAL_ESTIMATE")].set_index("scope")
    import NativeSSBasis
    fa=NativeSSBasis.bridge_anchor(fa)   # M24s: unchanged unless SPE_SS_BRIDGE=SAME_BASIS
    if NativeSSBasis.inkind_id():   # M24v (default OFF)
        import CashBridge
        fa=NativeSSBasis.reclass_anchor(fa,CashBridge.SHARES)
    ss_kappa=NativeSSBasis.cash_part_of_other() if NativeSSBasis.ledger_on() else None
    assert set(SCOPES)<=set(fa.index)
    opts=a.native_options
    ROUTE = os.getenv("SPE_AC_ROUTE","C_NEGATIVE_M05")
    assert opts["b10_technology_growth"] == (.01 if ROUTE.endswith("BASE_1PCT") else -.005)
    if os.getenv("SPE_AC_TECH_SERIES"):  # list of 29 annual growth rates from the fixed old M20 factors (Config/Tech_Series_*.json)
        opts = deepcopy(opts); opts["b10_technology_growth"] = [float(x) for x in json.loads(Path(os.environ["SPE_AC_TECH_SERIES"]).read_text())]
        assert len(opts["b10_technology_growth"]) == 29
    if os.getenv("SPE_AC_GROWTH"):  # M24 limited candidate (default OFF): constant non-labour technology growth rate for the whole horizon; only this scalar is replaced
        opts = deepcopy(opts); opts["b10_technology_growth"] = float(os.environ["SPE_AC_GROWTH"])
    assert len(opts["capital"]) == a.through - 2025 or a.through < 2055
    os.environ["SPE_RISK_OPTIONS"]=json.dumps(opts)
    if os.getenv("SPE_AC_TRACE"):  # diagnostic only, default OFF
        try:
            sys.path.insert(0, str(Path("/home/claude/m22w/run-x/stages/bank_cb")))
            import AcTrace; AcTrace.install(os.environ["SPE_AC_TRACE"])
        except BaseException:
            import traceback; Path("/tmp/ac_err.txt").write_text(traceback.format_exc()); raise
    if os.getenv("SPE_AC_OPTIONS_DUMP"):  # diagnostic only, default OFF: record the effective route options
        Path(os.environ["SPE_AC_OPTIONS_DUMP"]).write_text(json.dumps(opts,sort_keys=True,default=str))
    price=DomesticPricePath(opts["b4_inputs"]["b7"])
    struct_level=1.0
    if os.getenv("SPE_STRUCT_PRICE"):
        from StructPrice import StructPricePath
        price=StructPricePath(opts["b4_inputs"]["b7"], float(os.environ["SPE_STRUCT_PRICE"]))
    os.environ["SPE_B102_MODE"]="ON"
    medical=initialize_medical(a.fiscal_model.root,demo,cells,ANCHOR)
    med_anchor=medical.step(2026)["baseline_insurance_and_public_model_trn"]
    prod=Growth.production_model(float(demo.loc[2026,"L_used"]))
    annual=[]; fiscal_out=[]; history=[]
    cash_delivery = os.getenv("SPE_S1_CASH_DELIVERY") == "DIAGNOSTIC"
    trade_days = os.getenv("SPE_TRADE_DAYS")
    trade_rows, trade_roll, tax_base_rows = [], [], []
    trade_enabled = trade_days is not None
    if trade_enabled and not cash_delivery:
        raise ValueError("trade recognition requires the delivery diagnostic")
    if cash_delivery:
        from CashDelivery import delivery_losses
    if trade_enabled:
        from NativeTrade import tax_sources
    cash_enabled = os.getenv("SPE_FISCAL_CASH") == "ON"
    upstream = os.getenv("SPE_GOV_UPSTREAM") == "ON"
    accounting = os.getenv("SPE_GOV_ACCOUNTING") == "ON"
    if (upstream or accounting) and (not cash_enabled or os.getenv("SPE_CLOSURE") != "ON"):
        raise ValueError("Government improvements require the preceding cash closure")
    bridge_rows = []
    source_rows = []
    income_mode = os.getenv("SPE_GOV_INCOME", "")
    if income_mode not in ("", "PAYROLL", "FULL") or income_mode and not (upstream and accounting):
        raise ValueError("Government income needs the verified government accounting route")
    if income_mode == "FULL":
        from IncomeProduction import observed_cells, revenue_shares
        p.update(observed_cells(a.statistics))
        p["other_revenue_shares"] = revenue_shares(pinned(a.repo,"747273674daed0d648c58aa8fdc07ebe203e6046",
            "handoff/chatgpt-national-fiscal-closure-20261121/SNA2024_GFS.xlsx"))
    finance_mode = os.getenv("SPE_FINANCE", "")
    if finance_mode not in ("", "INTEREST", "FULL") or finance_mode and income_mode != "FULL":
        raise ValueError("Financial improvements require the predecessor income route")
    external_mode = os.getenv("SPE_EXTERNAL", "")
    if external_mode not in ("", "OPENING", "FULL") or external_mode and finance_mode != "FULL":
        raise ValueError("External settlement requires the no-automatic-funding finance route")
    interest_rows = []
    if finance_mode:
        from Finance import limits
        p["interest_limits"] = limits(a.statistics)
    cash_rows = []
    public_ss_annual, public_ss_bilateral = [], []
    cash_tables = {k: [] for k in ("ledger", "repayments", "unpaid_lines", "memo_closure_residual",
                                   "noncash", "negative_funding", "reserve_drawn")}
    if os.getenv("SPE_PRINCIPAL_BOOKING",""):   # M24aq
        cash_tables["principal_sequence"]=[]
    asset_mode=os.getenv("SPE_ASSET", "")
    if asset_mode not in ("","OPENING","FULL") or asset_mode and os.getenv("SPE_PRIMARY")!="FULL":
        raise ValueError("Asset-linked stage needs the primary-income improvement")
    loss_mode = os.getenv("SPE_CROSS_LOSS", "")
    if loss_mode not in ("", "D1", "D2"):
        raise ValueError(loss_mode)
    bank_cb_mode = os.getenv("SPE_BANK_CB", "")
    if bank_cb_mode not in ("", "M1", "M2") or bank_cb_mode and loss_mode != "D2":
        raise ValueError("Bank-CB integration needs D2")
    if bank_cb_mode:
        cash_tables["Bank_Reserve_Entries"]=[]
    if loss_mode:
        cash_tables["Claim_Roll"]=[]
    if asset_mode:
        cash_tables["domestic_coupon_basis"]=[]
        cash_tables["external_asset_income_basis"]=[]
    if os.getenv("SPE_CLAUDE_PROPERTY"):
        cash_tables["holder_equity"]=[]
    enterprise_mode = os.getenv("SPE_ENTERPRISE", "")
    native_credit = os.getenv("SPE_NATIVE_FIN", "")
    ext_native = os.getenv("SPE_EXT_NATIVE","")
    native_liq = os.getenv("SPE_NATIVE_ASSET","")
    asset_rows = []
    choice_mode = os.getenv("SPE_CREDIT_CHOICE", "")
    choice_rows, capacity_rows = [], []
    market_mode = os.getenv("SPE_GOV_MARKET","")
    sector_mode = os.getenv("SPE_FIN_SECTOR","")
    pension_mode = os.getenv("SPE_INS_PENSION","")
    cb_mode = os.getenv("SPE_CB_INCOME","")
    cb_rows, cb_entries = [], []
    if cb_mode:
        import NativeCB as CB
        if cb_mode not in ("J1","J2","J2B") or pension_mode!="P2":
            raise ValueError("BOJ income requires P2 and J1/J2/J2B")
    pension_rows, pension_entries = [], []
    if pension_mode:
        import NativePension as Pension
        if pension_mode not in ("P1","P2","P3") or sector_mode!="K3":
            raise ValueError("Insurance diagnoses require K3")
    separated = sector_mode in ("K1","K3")
    buyers = sector_mode in ("K2","K3")
    sector_rows, coupon_rows = [], []
    if sector_mode and (sector_mode not in ("K1","K2","K3") or market_mode!="G1"):
        raise ValueError("Financial sector diagnostics require a G1 base")
    if separated:
        from NativeSector import close_book, opening_book
        from fin_sector import Session as SectorSession
        sector_session = SectorSession()
        def capture_book(year, book):
            for sector in ("BANK","BOJ","INS_PENSION","OTHER_FIN","GOV","HH"):
                sector_rows.extend((year,sector,key,v["A"],v["L"]) for key,v in book.get(sector,{}).items())

    market_rows, market_entries, market_payments = [], [], []
    hh_asset_rows = []
    hh_asset_mode = os.getenv("SPE_HH_ASSET") == "ON"
    if market_mode:
        from NativeGov import cap_issue, clear
        if market_mode not in ("G1","G2") or choice_mode not in ("C1","C2"):
            raise ValueError("Government market requires G1/G2 on C1/C2")
    if choice_mode:
        from NativeChoice import MODES as CHOICE_MODES
        if native_liq != "L3" or choice_mode not in CHOICE_MODES:
            raise ValueError("Credit choice requires L3 and C1–C4")
    if native_liq:
        from NativeAsset import sale_need
        if ext_native!="E2" or native_liq not in ("L2","L3"):
            raise ValueError("Finite sale diagnostic scoped to E2")
    if ext_native:
        from NativeExternal import MODES, bank_quote, envelope
        if ext_native not in MODES or native_credit!="STANDARD" or os.getenv("SPE_REPAYMENT")!="R2":
            raise ValueError("External assignment requires scoped R2")
        external_rows, external_entries, external_acquisitions, external_books = [],[],[],[]
    if native_credit:
        import NativeCredit
        credit_rows = []
        cohort_rows = []
    if enterprise_mode:
        from Enterprise import SCHEMA as ENTERPRISE_SCHEMA, TAX_RATES
        cash_tables["enterprise_profit"] = []
    else:
        TAX_RATES = {}
    diagnosis = enterprise_mode in TAX_RATES
    if os.getenv("SPE_NATIVE_ROW",""):
        cash_tables["row_servicing"]=[]
    if os.getenv("SPE_PRIMARY"):
        cash_tables["reinvest_equity"]=[]
    if os.getenv("SPE_CLR_BASIS"):   # M24aa (default OFF)
        cash_tables["clearing_basis"]=[]
    if external_mode:
        cash_tables["trade_offset"]=[]
    if accounting:
        cash_tables["accounting_journal"] = []
    _route = os.getenv("SPE_AC_ROUTE","C_NEGATIVE_M05")
    # The 2026 opening anchor is read through the fixed C_NEGATIVE_M05 loader defaults; route files are added when different.
    names=("Annual.csv","Investment.csv","Native_Annual_C_NEGATIVE_M05__BACKGROUND.csv",
           "Native_Fiscal_C_NEGATIVE_M05__BACKGROUND.csv")
    if _route != "C_NEGATIVE_M05":
        names += (f"Native_Annual_{_route}__BACKGROUND.csv", f"Native_Fiscal_{_route}__BACKGROUND.csv")
    with TemporaryDirectory() as tmp:
        anchor=Path(tmp)
        for name in names:
            df=pd.read_csv(a.base/name)
            df.loc[df.year==2026].to_csv(anchor/name,index=False)
        state=build_agent(a.claude,a.claude/"Data/Opening_Balance_Sheet_BOJ2026Q1.csv",anchor,p)
        allowed={"SPE_DIAG_GOV_SCALE":("","CAPACITY"),"SPE_DIAG_EXPORT_SCALE":("","CAPACITY"),"SPE_DIAG_WEALTH":("","OFF"),
                 "SPE_DIAG_LIQUIDITY":("","LOCKED"),"SPE_DIAG_CREDIT":("","OFF"),"SPE_DIAG_INVEST":("","DEMAND_ONLY")}
        for key_,values_ in allowed.items():
            if os.getenv(key_,"") not in values_:
                raise ValueError((key_,os.getenv(key_)))
        if os.getenv("SPE_DIAG_WEALTH"):
            state.bp["c_wealth"]=0.0
        grow_sigma=float(os.getenv("SPE_IMPORT_ELAST","0") or 0)
        if not 0.0<=grow_sigma<=2.0:
            raise ValueError("SPE_IMPORT_ELAST outside [0,2]")
        import InitialAlign
        align_payroll = float(fa.loc[list(SCOPES),"payroll"].sum())/600.
        state.m_ratio, align_import_trace = InitialAlign.import_share(state.m_ratio, state.P, align_payroll)
        align_apc_trace = InitialAlign.propensity(state.apc0, state.P)[1]
        grow_m0=state.m_ratio
        if CAPITAL_SCOPE:
            state.Kc = prod.capital
        if a.firm_test:
            class Artificial:
                def extra_transfers(self, year, ctx):
                    return []

                def behavior_overrides(self, year, ctx):
                    return {"firm_cash_limit": .55} if year==2027 else {}

            state.adapter=Artificial()
        if external_mode:
            from ExternalSettlement import apply_opening, row_opening
            apply_opening(state, row_opening(a.statistics))
        if asset_mode:
            from AssetIncome import reclassify_bonds, domestic_bonds
            reclassify_bonds(state,domestic_bonds(a.statistics))
        opening_audit = NativeOpeningAudit() if OPENING_AUDIT else None
        if opening_audit:
            if not (cash_enabled and accounting):
                raise ValueError("Opening audit requires native settlement and cash accounting")
            opening_audit.capture("2026_OPEN_POST_EXISTING_MAPPING",snapshot(state.led))
        state.year(2026)
        if opening_audit:
            opening_audit.capture("2026_PRE_CLEAR_ACCRUAL",snapshot(state.led))
        state.unpaid=[]
        state.funding=[]
        closure = os.getenv("SPE_CLOSURE") == "ON"
        shock = os.getenv("SPE_CLOSURE_CASH_TEST", "")
        shock_hold = float(os.getenv("SPE_FIN_TEST_HOLD", "340")) if shock else 0.
        if shock not in ("", "HH", "NFC") or (shock and not closure):
            raise ValueError("cash test requires closure and a single target sector")
        if closure:
            state.patient_claim = medical.rows[-1]["baseline_patient_model_trn"]
        anchor_formation = None
        if ANCHOR_FORMATION:
            if not (cash_enabled and accounting and opening_audit):
                raise ValueError("Anchor formation requires native cash settlement and opening-BS validation")
            central_local=fa.loc[["CENTRAL","LOCAL"]]
            anchor_formation=AnchorFormation(float(central_local.payroll.sum()),
                float(central_local.supplies.sum()),state.m_ratio,
                float(fa.loc[list(SCOPES),"other_revenue"].sum()),state.P["other_revenue_shares"])
            state.anchor_formation=anchor_formation
        financial_movements = []
        if cash_enabled:
            apply_cash(state, None, 2026)
            if hh_asset_mode:
                from NativeHHAsset import accept as accept_household_asset
                hh_asset_rows.append(accept_household_asset(state.cash_result["hh_asset"],
                                                            None, None, state, 2026))
            if anchor_formation:
                del state.anchor_formation
            if opening_audit:
                opening_audit.initialise(state.led)
                opening_audit.accept(2026,state.led,state.cash_result)
            if loss_mode:
                from NativeLoss import claims_roll, loan_roll
                state.cash_result["Claim_Roll"] = claims_roll(2026,{},state.cash_state,state.cash_result,loss_mode)
                state.cash_result["Claim_Roll"] += loan_roll(2026,state.led,{},{},{},loss_mode)
            cash_rows.append(state.cash_result["annual"])
            public_ss_annual.extend(state.cash_result.get("public_ss_annual",[]))
            public_ss_bilateral.extend(state.cash_result.get("public_ss_bilateral",[]))
            for key in cash_tables:
                cash_tables[key].extend(state.cash_result.get(key, []))
        else:
            settle_trial(state,2026)
        def capture_financial_movements(ledger):
            for sector in ledger.A:
                account = ledger.sector_acct[(ledger.year, sector)]
                financial_movements.append((ledger.year, sector,
                    account.get("fin:loan_draw", 0.), account.get("fin:loan_repay", 0.),
                    account.get("fin:bond_issue", 0.),
                    ledger._flow[(sector, "BOND")] if not (loss_mode and sector == "GOV") else 0.))
        capture_financial_movements(state.led)
        if separated:
            state.fin_sector_book=opening_book(state.led)
            if pension_mode:
                Pension.start(state.fin_sector_book)
            if cb_mode:
                state.cb_state=CB.opening()
            capture_book(2026,state.fin_sector_book)
        if native_credit:
            credit_session = NativeCredit.setup(state, native_credit)
            credit_rows.append(dict(year=2026, status="FIXED_ANCHOR"))
        reference=state.N.loc[2026]
        assert (reference.real_gdp_trn,reference.nominal_gdp_trn)==(580.,600.)
        ps=price.begin(2026,ANCHOR)
        labor0=float(demo.loc[2026,"L_used"])
        comp0=p["gdp_comp"]/p["gdp_gdp"]*600
        wage_scale=comp0/360.
        emp_ratio=reference.b5_employer_contribution/reference.social_contributions
        hh_ratio=reference.b5_household_contribution/reference.social_contributions
        price.close(ps,580,580,580,580,dict(wage_bill=comp0-reference.b5_employer_contribution,
                    employer_contribution=reference.b5_employer_contribution,wage_bill_before_gap=comp0,effective_labor=labor0))
        income0=state.rows[-1]["HH_disposable"]
        cons0=state.rows[-1]["HH_consumption"]
        if trade_enabled:
            tax_base_rows.extend(tax_sources(2026, state.cash_result))
            profit_anchor = sum(entry[8] for entry in state.cash_result["enterprise_profit"])
            tax_anchor = fa.loc[list(SCOPES),"corporate_tax"].sum()
            assert profit_anchor > 0 and tax_anchor > 0
            central_share = fa.loc["CENTRAL","corporate_tax"] / tax_anchor
        corp_rows = []
        if CORP_MODE and (not trade_enabled or (CORP_MODE != "COMMON" and os.getenv("SPE_NATIVE_TAX_POLICY") != "F")):
            raise ValueError("Corporate diagnostic requires native trade and F-specific cases require F")
        annual.append(dict(**state.rows[-1],real_gdp=580,capital_open=prod.capital,
                           capital_close=prod.capital,capacity=580,formation_real=state.rows[-1].get("BASE_formation_real",0),
                           depreciation_real=state.rows[-1].get("BASE_depreciation_real",0),
                           labor=labor0,interpretation="2026_FIXED_ANCHOR"))
        fin={s:state.F[s].loc[2026].to_dict() for s in (*SCOPES,"GENERAL_GOVERNMENT")}
        fiscal_out.extend(dict(row,year=2026,scope=s) for s,row in fin.items())
        eq=a.out
        eq.mkdir(parents=True,exist_ok=True)
        import tax_policy as tp
        policy=os.getenv("SPE_NATIVE_TAX_POLICY","OFF")
        if policy not in ("OFF","SQ","F","N3"):
            raise ValueError(policy)
        REB=None
        if os.getenv("SPE_F_REBATE")=="ON":
            import NativeRebate
            if policy=="OFF":
                raise ValueError("F rebate requires a native tax policy run")
            REB=NativeRebate.Rebate(policy)
            if REB.active:
                if state.adapter is not None:
                    raise ValueError("adapter already in use")
                state.adapter=NativeRebate.Adapter()
        if os.getenv("SPE_REAL_INCOME_PROBE"):
            from IncomeProbe import HouseholdBenefit
            state.adapter = HouseholdBenefit(state.adapter, float(os.environ["SPE_REAL_INCOME_PROBE"]))
        food_share=.25
        FBI=None
        if os.getenv("SPE_F_BASE_CSV"):
            import FBaseInput
            if policy not in ("SQ","F"):
                raise ValueError("SPE_F_BASE_CSV applies to policies SQ and F only")
            FBI=FBaseInput.load(os.environ["SPE_F_BASE_CSV"])
        fbi_rows=[]
        import TaxAudit
        AUDIT=TaxAudit.enabled() and policy!="OFF"; audit_rows=[]
        import TaxSettlement, HouseholdPrice, VolumeMeasure, ImportTax
        IMPORT=ImportTax.mode() if policy!="OFF" else ""; FEEDBACK=ImportTax.feedback() if policy!="OFF" else (); IMPORT_AUDIT=ImportTax.enabled() and policy!="OFF"
        import_rows=[]; import_lines=[]; prev_volume=580.0
        VOLUME=VolumeMeasure.enabled() and policy!="OFF"; volume_rows=[]
        if HouseholdPrice.rule() and policy=="OFF": raise ValueError("SPE_HH_PRICE_RULE needs a policy")
        PRICE=HouseholdPrice.enabled() and policy!="OFF"; price_rows=[]; SETTLE=None
        CBI=None; cbi_rows=[]
        copay_exempt=os.getenv("SPE_COPAY_EXEMPT","")   # M24aq (default OFF)
        if copay_exempt not in ("","ON"): raise ValueError("SPE_COPAY_EXEMPT must be ON or unset")
        copay_share_prev=0.0
        if os.getenv("SPE_COMMON_BASE_CSV"):
            import CommonBase
            if FBI is not None or policy=="OFF":
                raise ValueError("SPE_COMMON_BASE_CSV cannot be combined with SPE_F_BASE_CSV or policy OFF")
            CBI=CommonBase.load(policy,food_share)
        elif os.getenv("SPE_COMMON_BASE_MODE") or os.getenv("SPE_F_BROADEN_COMMON") or os.getenv("SPE_F_BROADEN_CREDIT"):
            raise ValueError("common base options need SPE_COMMON_BASE_CSV")
        if policy!="OFF":
            reference_tax=pd.read_csv(os.environ["SPE_TAX_FIXED_DIAGNOSTIC"])
            held=reference_tax.loc[(reference_tax.policy=="SQ") &
                (reference_tax.food_share_diag==food_share)].set_index("year").vat_remainder_unidentified_held
            import Extend
            held=Extend.held(held)
        from PersonalTax import MODES as personal_modes, income_sources, profile, settlement, total_base
        import PersonalTax
        n3_lines = PersonalTax.extra_lines()   # M24ah (default OFF)
        if n3_lines and (policy != "N3" or os.getenv("SPE_PERSONAL_TAX", "") not in ("BOTH", "HALF")):
            raise ValueError("SPE_N3_INCOME_LINES applies to the N3 route with the N3 personal tax only")
        n3_share = PersonalTax.dividend_share(a.statistics) if n3_lines else 0.
        personal_mode = os.getenv("SPE_PERSONAL_TAX", "")
        personal_rows, personal_sources = [], []
        if personal_mode:
            if (personal_mode not in personal_modes or not CORP_MODE or
                    (personal_mode != "COMMON" and policy != "N3")):
                raise ValueError("Personal tax requires corporate common and N3 for policy diagnostics")
            anchor_items = income_sources(state.cash_result, state.rows[-1])
            anchor_tax = settlement(state.cash_result)
            effective = anchor_tax["accrued"] / total_base(anchor_items)
            personal_seed = anchor_tax["accrued"]
            personal_rows.append(dict(year=2026, **anchor_tax))
            personal_sources.append(dict(year=2026, **anchor_items))
        from NativeTransmissionDiagnostic import Diagnostic
        diagnostic = Diagnostic(policy, personal_mode)
        diagnostic_rows = []
        n3_state={"rate":.10,"queue":[]}
        income_history={2026:state.rows[-1].get("HH_cash_resource",income0)/ANCHOR}
        policy_rows=[]
        risk_rows=[]
        shock_price_level=1.
        med_overlay=policy=="F" and os.getenv("SPE_F_MED_DIAGNOSTIC")=="ON"
        from FBroadening import medical_tax, care_tax
        care_on=os.getenv("SPE_F_CARE_INKIND","")
        if care_on not in ("","ON"): raise ValueError("SPE_F_CARE_INKIND must be ON or unset")
        care_overlay=policy=="F" and care_on=="ON"
        if care_overlay and not med_overlay: raise ValueError("SPE_F_CARE_INKIND needs the F medical overlay")
        care_theta=float(os.getenv("SPE_CARE_INPUT_SHARE","0"))
        if not 0.<=care_theta<1.: raise ValueError("SPE_CARE_INPUT_SHARE")
        from f_base import medical_year
        theta=float(os.getenv("SPE_MED_INPUT_SHARE","0"))
        if theta not in (0.,.46,.59):
            raise ValueError("unsupported medical input share")
        if GOV_FUNDS and not (cash_enabled and upstream):
            raise ValueError("Government funds diagnostics require native treasury and cash settlement")
        bank_income_audit = BankIncomeAudit() if BANK_INCOME else None
        reproduction_audit = ReproductionAudit() if FIN_REPRODUCTION else None
        underwriting_audit = None
        if UNDERWRITING_AUDIT:
            if not (market_mode and choice_mode and pension_mode):
                raise ValueError("Underwriting audit requires the scoped FIN and insurer placement")
            underwriting_audit = UnderwritingAudit(credit_session.p)
        government_funds = NativeGovernmentFunds(state.cash_state) if GOV_FUNDS else None
        if TaxSettlement.enabled():
            SETTLE=TaxSettlement.Register(policy,state.cash_state["arrears"])
        investment_prices = InvestmentPrice(ANCHOR)
        investment_rows = []
        from Intraperiod import ENABLED as TIMING_TRACE, Timing, WINDOW as TIMING_WINDOW
        timing_audit = Timing() if TIMING_TRACE else None
        external_finance_observe = os.getenv("SPE_EXTERNAL_FINANCE_OBSERVE") == "1"
        corporate_funding_active = os.getenv("SPE_CORPORATE_FUNDING_PLAN") == "ON"
        wc_expect = os.getenv("SPE_WORKINGCAP") in ("EXPECT", "BOTH")
        wc_bridge = os.getenv("SPE_WORKINGCAP") in ("BRIDGE", "BOTH")
        if wc_expect and not corporate_funding_active:
            raise ValueError("working capital requires the fixed corporate funding route")
        if corporate_funding_active:
            corporate_funding_rows = []
        if wc_bridge:
            workingcap_gaps, workingcap_transactions = [], []
        if os.getenv("SPE_SS_INSTITUTION") == "S1":
            from ssalloc import TrialLedger
            from SSInstitution import accept as accept_ss
            ss_memo_ledger, ss_probes = TrialLedger(), []
        else:
            ss_memo_ledger = None
        row_capacity_rows, row_capacity_lines = [], []
        row_funding_active = bool(os.getenv("SPE_ROW_FUNDING"))
        if row_funding_active:
            funding_rows, funding_cohorts, funding_claims = [], [], []
        if external_finance_observe:
            from ExternalFinance import accepted as capture_external_finance
            external_finance_annual, external_finance_journal = [], []
        debt_trace = []
        eq_probe = []
        from EquilibriumAudit import project, regime
        eq_seed = float(os.getenv("SPE_EQ_SEED","1"))
        eq_damping = float(os.getenv("SPE_EQ_DAMPING",".35"))
        eq_disable = os.getenv("SPE_EQ_NO_STEPPER") == "1"
        eq_project = os.getenv("SPE_EQ_PROJECT") == "1"
        eq_active = os.getenv("SPE_EQ_AUDIT") == "1"
        sensitivity = os.getenv("SPE_DEBT_SOLVE", "")
        if sensitivity not in ("", "LOW_SEED", "LOW_DAMPING"):
            raise ValueError(sensitivity)
        if INVEST_MODE and (diagnostic.mode or not trade_enabled):
            raise ValueError("Investment price route requires native deliveries and has its own scenario")
        import NativeDebtRoll, NativePensionDraw   # M24q (both default OFF)
        debt_roll_rows, debt_roll_entries, pension_draw_rows = [], [], []
        import NativeSurplusRedeem   # M24ag (default OFF)
        surplus_months, surplus_rows = NativeSurplusRedeem.months(), []
        import NativeSSFinance, CashBridge   # M24r (all default OFF)
        ss_finance_rows, ss_addon = [], {}
        ss_basis_rows = []
        import NativeSSPolicy
        ss_history, ss_policy_rows = {2026:(1.0,1.0)}, []
        import NativeSSBurden
        ss_revision_total, ss_burden_rows = {}, []
        delivery_rows, dividend_rows = [], []
        import NativeSSCompare   # M24ap (default OFF)
        ss_cmp_state, ss_cmp_rows = NativeSSCompare.opening_state(), []
        ss_basis = NativeSSFinance.Basis(CashBridge.ROOT, CashBridge.SHARES) if NativeSSFinance.enabled() else None
        pension_drawn_total = 0.
        recovery = NativeRisk.Recovery() if NativeRisk.settings()["recon"] == "FUNDED" else None   # M24aj
        for year in range(2027,a.through+1):
            if os.getenv("SPE_RESEARCH_DIV_RULE"):   # research only (default OFF): fixed before the year is solved
                if bank_income_audit is None:
                    raise ValueError("the dividend rule needs the bank income route")
                import Enterprise
                prior_bank = getattr(bank_income_audit, "last", None)
                Enterprise.rule_share(year, prior_bank, credit_session.p["k_min"])
            f_reserved = 0.
            if REB is not None and REB.alloc:   # M24ak (default OFF)
                reb_amt = 0.
                if REB.active:
                    gov_free = max(0., min(sum(fin[k].get("unallocated_cash",0.) for k in ("CENTRAL","LOCAL")),
                        float(state.cash_state["dep"]["GOV"])-math.fsum(x["out"] for x in state.cash_state["arrears"] if x["payer"]=="GOV")))
                    maturing = NativeDebtRoll.SHARE*(fin["CENTRAL"]["debt_close"]+fin["LOCAL"]["debt_close"])
                    book = getattr(state,"fin_sector_book",None)
                    if book is not None:   # same FIN holder cap as the common surplus redemption
                        alloc_bonds = {h: state.led.A[h]["BOND"] for h in ("HH","NFC","FIN")}
                        if alloc_bonds["FIN"] > 0:
                            from NativeAsset import SALE_SHARE
                            maturing = min(maturing, max(0.,book["BANK"]["BOND"]["A"]-SALE_SHARE*alloc_bonds["FIN"])*math.fsum(alloc_bonds.values())/alloc_bonds["FIN"])
                    suspended = bool(REB.suspend) and recovery is not None and recovery.backlog() > 1e-8   # model tolerance
                    reb_amt = REB.amount_formal(year, gov_free, maturing, suspended)
                    state.adapter.amt[year]=reb_amt
                    f_reserved = min(gov_free, reb_amt+REB.repay_due)
                f_repay = REB.repay_due if REB.active else 0.
            else:
                reb_amt=REB.amount(year,sum(fin[k].get("unallocated_cash",0.) for k in ("CENTRAL","LOCAL"))) if REB is not None else 0.0
                if REB is not None and REB.active:
                    state.adapter.amt[year]=reb_amt
                f_repay = REB.repay_due if REB is not None and REB.active and REB.repay_mode=="ON" else 0.
                if f_repay:   # M24am: the M24q route gets the same cash, maturity and bank-holding limits as the M24ak route
                    cash_room = float(state.cash_state["dep"]["GOV"])-math.fsum(x["out"] for x in state.cash_state["arrears"] if x["payer"]=="GOV")-reb_amt
                    maturing = NativeDebtRoll.SHARE*(fin["CENTRAL"]["debt_close"]+fin["LOCAL"]["debt_close"])
                    book = getattr(state,"fin_sector_book",None)
                    if book is not None:
                        _bonds = {h: state.led.A[h]["BOND"] for h in ("HH","NFC","FIN")}   # not `held`: that name is the SQ tax series
                        if _bonds["FIN"] > 0:
                            from NativeAsset import SALE_SHARE
                            maturing = min(maturing, max(0.,book["BANK"]["BOND"]["A"]-SALE_SHARE*_bonds["FIN"])*math.fsum(_bonds.values())/_bonds["FIN"])
                    f_repay = REB.repay_due = max(0., min(f_repay, cash_room, maturing))
                    REB.rows[-1]["repayment_cash_limit"] = f_repay
            # research switch (default OFF): an extra redemption is due only if free cash also exists on the accrual ledger
            if os.getenv("SPE_F_REPAY_FUNDABLE") and f_repay:
                if os.getenv("SPE_F_REPAY_FUNDABLE") != "LEDGER":
                    raise ValueError("SPE_F_REPAY_FUNDABLE must be LEDGER or unset")
                f_repay_cash = max(0., float(state.led.A["GOV"]["DEP"]))
                f_repay = REB.repay_due = max(0., min(f_repay, f_repay_cash))
            red_quote = None
            if surplus_months is not None:
                if not market_mode:
                    raise ValueError("surplus redemption needs the government market route")
                book = getattr(state,"fin_sector_book",None)
                holders = None
                if book is not None:
                    bonds_held = {h: state.led.A[h]["BOND"] for h in ("HH","NFC","FIN")}
                    holders = (book["BANK"]["BOND"]["A"], bonds_held["FIN"], math.fsum(bonds_held.values()))
                red_quote = NativeSurplusRedeem.quote(year,state.cash_state,state.cash_result,
                    fin["CENTRAL"]["debt_close"],fin["LOCAL"]["debt_close"],surplus_months,holders,
                    f_reserved,f_repay if REB is not None and REB.alloc else 0.)
            pen_quote = None
            if NativePensionDraw.enabled():
                if os.getenv("SPE_FISCAL_CASH")!="ON" or not os.getenv("SPE_PUBLIC_SS") or not choice_mode:
                    raise ValueError("pension draw needs the cash, public SS and common capacity routes")
                prior = capacity_rows[-1] if capacity_rows and capacity_rows[-1]["year"]==year-1 else None
                pen_quote = NativePensionDraw.quote(year,state.cash_state,pension_drawn_total,prior,
                    credit_session.p["liq_min"]+credit_session.p["leak"],credit_session.p["k_min"])
                # income on assets already sold no longer belongs to SS (opening basis, same yield as the fiscal block)
                pen_quote["income_forgone"] = float(fa.loc["SOCIAL_SECURITY","asset_yield"])*pension_drawn_total
            cmp_quote = None
            if NativeSSCompare.enabled():
                prior = capacity_rows[-1] if capacity_rows and capacity_rows[-1]["year"]==year-1 else None
                cmp_quote = NativeSSCompare.quote(year,state.cash_result["ledger"],state.cash_state["arrears"],ss_cmp_state,prior,
                    pen_quote["draw"] if pen_quote else 0.,
                    credit_session.p["liq_min"]+credit_session.p["leak"],credit_session.p["k_min"],
                    float(fa.loc["CENTRAL","borrowing_rate"]),float(fa.loc["SOCIAL_SECURITY","asset_yield"]),
                    float(fin["SOCIAL_SECURITY"]["assets_close"]),CashBridge.SHARES["capital_share"],ss_revision_total)
            ss_quote = None
            if ss_basis is not None:
                if os.getenv("SPE_FISCAL_CASH")!="ON" or not os.getenv("SPE_PUBLIC_SS"):
                    raise ValueError("social insurance connections need the cash and public SS routes")
                ss_quote = dict(addon=NativeSSFinance.premium_quote(year,state.cash_result["ledger"],ss_addon)
                                if NativeSSFinance.premium_balance() else {},
                                nonmarket=ss_basis.admin_share if NativeSSFinance.nonmarket_admin() else None)
            ss_link_row = {}
            executed, reason, growth, next_n3 = n3_state["rate"],"NOT_N3",None,n3_state
            if policy=="N3":
                executed,reason,growth,next_n3=tp.n3_review(n3_state,year,income_history,
                    NativeRisk.freeze_flag(policy,year,recovery.backlog() if recovery else (opts["capital"][year-2027]["backlog_real_trn"] if NativeRisk.settings()["freeze"]=="BACKLOG_OPEN" else 0.)))
            local_review_growth = growth
            local_review_reason = reason
            executed,reason,growth,next_n3 = diagnostic.review(year,executed,reason,growth,next_n3)
            def bases(gross):
                return {tp.STD:gross*(1-food_share),tp.FOOD:gross*food_share,
                        tp.EDU:None,tp.LAND:None,tp.RENT:None}
            if policy!="OFF":
                rates=[tp.rate_policy(policy,year,k,executed) for k in (tp.STD,tp.FOOD)]
                price_factor=(1+(1-food_share)*rates[0]+food_share*rates[1])/(1.1-.02*food_share)
                if CBI is not None:
                    if copay_exempt:
                        price_factor=CBI.price_factor(year,rates,price_factor,copay_share_prev,
                            os.getenv("SPE_F_MED_DIAGNOSTIC")=="ON",float(os.getenv("SPE_MED_INPUT_SHARE","0")))
                    else:
                        price_factor=CBI.price_factor(year,rates,price_factor)
            else:
                price_factor=1.

            opening=deepcopy(prod)
            labor=float(demo.loc[year,"L_used"])
            labor_extra=0.0
            if os.getenv("SPE_LABOR_SENS",""):
                if os.getenv("SPE_LABOR_SENS")!="N3_AGE_BOUND" or policy!="N3" or not os.getenv("SPE_N3_PENSION_AGE",""):
                    raise ValueError("SPE_LABOR_SENS=N3_AGE_BOUND applies to N3 with SPE_N3_PENSION_AGE only")
                labor_extra=elderly_labor_bound(cells,year,os.environ["SPE_N3_PENSION_AGE"])
                labor+=labor_extra
            wedge_share=(1.0-1.0/price_factor) if supply_basis() else 0.0
            caprow=opening.open(year,labor,math.nan)
            review_scale=float(os.getenv("SPE_REVIEW_CAPACITY_SCALE","1"))   # diagnostic only (slack-capacity comparison)
            if not 0.5 <= review_scale <= 2.0:
                raise ValueError("SPE_REVIEW_CAPACITY_SCALE outside [0.5,2]")
            caprow["capacity"] *= review_scale
            recon_order = NativeRisk.public_reconstruction_real(opts,year); recon_delivered = 0.
            rplan = recovery.plan(opts,year) if recovery else None; recon_private = 0.
            if rplan:
                if not CAPITAL_SCOPE:
                    raise ValueError("SPE_RISK_RECON=FUNDED needs the capital scope route")
                recon_order, recon_private = rplan["public"], rplan["private"]
            cap=caprow["capacity"]; dep=Growth.DEPRECIATION*opening.capital
            investment_signal = None
            if float(os.getenv("SPE_DEMAND_INVESTMENT_WEIGHT", "0")):
                prior = annual[-1]
                investment_signal = (
                    prior.get("research_realized_volume", prior["real_gdp"]),
                    prior.get("research_desired_volume", prior["real_gdp"]),
                    prior["capacity"],
                    (prior["os_nfc"] + prior["os_fin"]) /
                    (prior["capital_open"] * prior.get("capital_price", prior["defl"])),
                    (annual[0]["os_nfc"] + annual[0]["os_fin"]) /
                    (annual[0]["capital_open"] * annual[0]["defl"]),
                )
            if os.getenv("SPE_FX_BOP"):
                import ExternalGov as EG
                EG.set_prior(year, annual[-1])
            import PriceCost
            pc_trace = PriceCost.begin(year, annual[-1])
            pp=deepcopy(price)
            ps=pp.begin(year,ANCHOR); d=ps["adjusted_deflator"]
            import PriceWage
            from NativeDebtRoll import SHARE as PW_SHARE
            pw = PriceWage.begin(year, ps, annual, PW_SHARE) if PriceWage.ACTIVE else None
            import WageScarcity
            ws_trace = WageScarcity.begin(year, annual[-1])
            grow_rel=1.0
            if grow_sigma:
                grow_ref=float(json.loads(os.environ["SPE_RISK_OPTIONS"])["b103_external_reference"])
                import ExternalGov as EG
                grow_rel=d/((600.0/580.0)*(1.0+grow_ref)**(year-2026)*EG.fx(year))
                state.m_ratio=min(0.6,grow_m0*grow_rel**grow_sigma)
            investment_quote = investment_prices.quote(year,d)
            capital_contract = investment_prices.contract(year,ps)
            if NativeRisk.settings()["invest_price"]:   # M24ai (default OFF): the external price shock also reaches capital goods
                if investment_prices.growth is None:
                    raise ValueError("SPE_RISK_INVEST_PRICE needs the exogenous capital-price path")
                shock_price_level *= math.exp(ps["shock_log_inflation"])
                investment_quote *= shock_price_level
                capital_contract = dict(capital_contract, contract_price=capital_contract["contract_price"]*shock_price_level)
            if os.getenv("SPE_STRUCT_PRICE"):
                struct_level *= math.exp(ps["struct_extra_log"])
                investment_quote *= struct_level
                capital_contract = dict(capital_contract, contract_price=capital_contract["contract_price"]*struct_level)
            _link = os.getenv("SPE_INVEST_PRICE_LINK","")   # diagnostic: capital goods priced like output
            if _link not in ("","GENERAL"):
                raise ValueError("SPE_INVEST_PRICE_LINK must be GENERAL or unset")
            if _link:
                investment_quote = d
                capital_contract = dict(capital_contract, contract_price=d)
            cap_trace = {}
            import CapitalPrice
            if CapitalPrice.MODE:
                if investment_prices.growth is None or _link:
                    raise ValueError("SPE_CAPITAL_PRICE replaces the SNA trend path; do not combine with the diagnostic link")
                import ExternalGov as EG
                investment_quote, cap_trace = CapitalPrice.quote(year, ANCHOR, d, state.m_ratio,
                    float(json.loads(os.environ["SPE_RISK_OPTIONS"])["b103_external_reference"]), EG.fx(year), shock_price_level)
                capital_contract = dict(capital_contract, contract_price=investment_quote)
            opening.reprice(caprow,capital_contract)
            if os.getenv("SPE_S1_INTERVENTION") == "INVESTMENT" and year == 2027:
                caprow["ordinary_authorized"] *= 0.5
            medical.deflators[year-2026]=d
            # The native price is predetermined within the annual fixed point.
            # Keep this trial state separate until economic convergence.
            next_medical=deepcopy(medical)
            med=next_medical.step(year)
            med_index=med["baseline_insurance_and_public_model_trn"]/med_anchor
            previous=None
            guess=[min(cap,annual[-1]["real_gdp"]), cons0, income0]
            if cash_enabled:
                guess += [getattr(state,"hh_cash_target",state.cash_gap["HH"]), state.cash_gap["NFC"]]
            if finance_mode:
                guess.append(state.hh_old_cash)
            if CORP_MODE:
                last = getattr(state,"corporate_profile",None)
                if last:
                    guess.extend(corp_controls(last))
                else:
                    for entry in state.cash_result["enterprise_profit"]:
                        seed_tax = entry[ENTERPRISE_SCHEMA.split().index("tax_accrued")]
                        guess.extend((seed_tax*central_share, seed_tax*(1-central_share)))
            elif diagnosis or trade_enabled:
                prior_profit = sum(entry[8] for entry in state.cash_result["enterprise_profit"])
                guess.append(max(0.,prior_profit) * tax_anchor / profit_anchor if trade_enabled else prior_profit)
            if finance_mode == "FULL":
                from Finance import FixedPointStep
                stepper = FixedPointStep()
            if native_credit:
                credit_offset=len(guess)
                guess.extend(NativeCredit.before(credit_session))
            if ext_native:
                guess.extend([0.,0.,envelope(annual[-1]["gdp_nominal"]) if ext_native!="E1" and choice_mode not in ("C2","C3","C4") else 0.])
            if native_liq:
                guess.append(0.)
            if market_mode:
                previous_market = market_rows[-1] if market_rows else {}
                guess.extend([previous_market.get("fin_actual",0.),previous_market.get("hh_actual",0.)])
                if buyers:
                    guess.append(previous_market.get("nfc_actual",0.))
            if pension_mode:
                guess.append(pension_rows[-1]["ins_actual"] if pension_rows else 0.)
            if cb_mode:
                guess.append(cb_rows[-1]["treasury_receipt"] if cb_rows else 0.)
            import GovDelivery, NativePayPolicy   # post-M24 candidates (default OFF)
            delivery = None
            if os.getenv("SPE_NATIVE_FIN") and GovDelivery.on():
                prior_lines = [r for r in state.cash_result["ledger"] if r[0] == year-1]
                if not prior_lines:
                    raise ValueError(("supplier credit needs the previous year's ledger", year))
                delivery = GovDelivery.ratios(year, prior_lines, state.cash_state["arrears"])
            dividend_trace = None
            if NativePayPolicy.dividend_rule() == "FREE" and state.cash_state.get("nfc_ocf_prior") is not None \
                    and "credit_paid_nfc" in state.rows[-1] and "CFP_maintenance_demand" in state.rows[-1]:
                cap_free, dividend_trace = NativePayPolicy.free_cash_cap(
                    state.cash_state["nfc_ocf_prior"], state.cash_state["nfc_capex_prior"], state.rows[-1],
                    state.cash_state["dep"]["NFC"])
                state.cash_state["nfc_ocf_prior"] = cap_free
                dividend_trace.update(year=year, div_cap=cap_free)
            if NativePayPolicy.dividend_rule() == "LINTNER" and year > 2026:
                dividend_trace = NativePayPolicy.lintner_plan(
                    year, state.cash_state["nfc_div_prior"],
                    corporate_funding_rows[-1] if corporate_funding_rows else None, state.cash_state["dep"]["NFC"])
                if os.getenv("SPE_RESEARCH_NFC_COVENANT") == "ON":
                    before_cov = dividend_trace["div_declared"]
                    cap_cov = before_cov
                    if credit_session is not None and credit_session.s.get("arrears_nfc", 0.) > 1e-8:
                        cap_cov = 0.
                    elif corporate_funding_rows and credit_rows:
                        cap_cov = max(0., float(corporate_funding_rows[-1]["operating_cash"])
                                      - float(credit_rows[-1].get("scheduled_nfc", 0.)))
                    dividend_trace["div_declared"] = min(before_cov, cap_cov)
                    dividend_trace["research_covenant_withheld"] = before_cov - dividend_trace["div_declared"]
                state.cash_state["nfc_div_plan"] = dict(dividend_trace)
            converged=False
            opening_receipt=(len(state.rows),len(state.led.flows),state.Kc)
            hh_trial_restart = os.getenv("SPE_HOUSEHOLD") in ("H1","H3")
            if loss_mode and year == int(os.getenv("SPE_LOSS_START_YEAR","0")):
                seed = float(os.getenv("SPE_LOSS_START","0"))
                guess[3] += seed
                guess[4] -= seed
                credit_start = 6 + (4 if CORP_MODE else int(bool(diagnosis or trade_enabled)))
                guess[credit_start] = max(0.,guess[credit_start] + abs(seed))
                guess[credit_start + 1] = max(0.,guess[credit_start + 1] + abs(seed))
            if med_overlay:
                guess.append(0.)
            if personal_mode:
                guess.append(personal_seed)
            if cash_delivery:
                guess.append(0.)
            workingcap_opening = None
            if wc_expect and corporate_funding_rows:
                from credit_engine import cohort_step, cohort_new
                from fin_credit import P0
                from StagedNFC import opening_application
                pars = {**P0, **credit_session.p}
                due, _ = cohort_step(credit_session.s.get("cohorts_nfc", cohort_new()), year, 0., 0.,
                                     int(pars["maturity"]), pars["loss_given_arrears"])
                prior_funds = corporate_funding_rows[-1]
                workingcap_opening = opening_application(
                    prior=(__import__("expbank").prior_history(
                               [r["operating_cash"] for r in corporate_funding_rows],
                               __import__("expbank").expect_form()),
                           prior_funds["maintenance_demand"],
                           prior_funds["expansion_demand"], prior_funds["legacy_room"]),
                    rule=__import__("expbank").expect_form(),
                    opening=max(0., state.led.A["NFC"]["DEP"]), floor=prior_funds["operating_floor"]
                    * state.rows[-1]["gdp_nominal"] / state.rows[-2]["gdp_nominal"],
                    scheduled=due["due_total"])
            if hh_asset_mode:
                from credit_engine import cohort_new, cohort_step
                from fin_credit import P0 as credit_defaults
                scheduled, _ = cohort_step(
                    credit_session.s.get("cohorts_hh", cohort_new()), year, 0., 0.,
                    term=credit_session.p.get("maturity", credit_defaults["maturity"]))
                hh_scheduled_principal = scheduled["due_total"]
            def evaluate(guess, delivery_wedge):
                personal_guess = guess[-1] if personal_mode else None
                if personal_mode:
                    guess = guess[:-1]
                medical_vat_guess=guess[-1] if med_overlay else 0.
                if med_overlay:
                    guess=guess[:-1]
                without_cb = guess[:-1] if cb_mode else guess
                base_guess = without_cb[:-1] if pension_mode else without_cb
                cb_receipt = 0.
                if cb_mode:
                    from fin_sector import get
                    cb_receipt = min(max(0.,guess[-1]),max(0.,get(state.fin_sector_book,"BOJ","COUPON_CUSTODY","A")))
                core_guess = base_guess[:-(3 if buyers else 2)] if market_mode else base_guess
                real,c,inc=guess[:3]
                # Existing nominal wage contract factor; starting compensation is observed-share based.
                pw_alpha = float(os.getenv("SPE_WAGE_PRODUCTIVITY_ELAST") or .5)
                pw_reset = ps["wage_reset_factor"]
                if pw and PriceWage.WAGE:
                    pw_alpha = PriceWage.WAGE["alpha"]
                    pw_core = real-wedge_share*max(0.,c-p["owner_service_ratio"]*real*d)/d
                    pw_prod = pw_core/580./(caprow["labor"]/labor0)
                    pw_reset = pw["PW_omega"]/pw_prod**pw_alpha
                if ws_trace:
                    pw_reset = pw_reset * ws_trace["WS_premium"]
                if pc_trace:
                    pw_reset = pw_reset * pc_trace["PC_wage_factor"]
                income_state=formation(dict(alpha=pw_alpha,wage_reset_factor=pw_reset),
                                       year,real-wedge_share*max(0.,c-p["owner_service_ratio"]*real*d)/d,caprow["labor"],labor0,d,0.,0.)
                comp=wage_scale*income_state["wage_bill"]
                scale=demo.loc[year]/demo.loc[2026]
                idx=dict(n=real*d/600,household_resource=max(0.,inc)/income0,
                         consumption=(max(0.,c-p["owner_service_ratio"]*real*d)/
                                      (cons0-p["owner_service_ratio"]*600.) if income_mode=="FULL" else max(0.,c)/cons0),
                         prices=d/ANCHOR,
                         wage_bill=comp/comp0,wage=(comp/comp0)/(labor/labor0),
                         population=scale.population,age65=scale.elderly,age75=scale.age75,
                         medical=med_index)
                rules={s:fq["components"](fa.loc[s],idx,"CENTRAL_ESTIMATE") for s in SCOPES}
                if os.getenv("SPE_PUBCAP"):
                    import ExternalGov as EG
                    rules = EG.public_capital(rules, year, annual, float(scale.population), float(d))
                pw_gov_cut = 0.
                if pw and pw["PW_gov_factor"] < 1.:
                    for v in rules.values():
                        gross_ = v["depreciation"] + v["net_fixed_capital"]
                        cut_ = (1. - pw["PW_gov_factor"]) * (max(0., v["supplies"]) + max(0., gross_))
                        pw_gov_cut += cut_
                        v["supplies"] -= (1. - pw["PW_gov_factor"]) * max(0., v["supplies"])
                        v["net_fixed_capital"] -= (1. - pw["PW_gov_factor"]) * max(0., gross_)
                if year == 2035:
                    rules["CENTRAL"]["other_benefits"] += state.adapter.income_amount(year) if hasattr(state.adapter, "income_amount") else 0.
                    rules["CENTRAL"]["net_fixed_capital"] += float(os.getenv("SPE_REAL_ORDER_PROBE", "0"))
                if policy!="OFF":
                    gross=max(0.,c-p["owner_service_ratio"]*real*d)
                    vat=tp.vat_year(policy,year,bases(gross),executed)
                    cbt=CBI.terms(year,gross,rates[0]) if CBI is not None else None
                    fbt=FBI.terms(policy,year,gross,food_share,executed) if FBI is not None else None
                    base_adjust=cbt["adjust"] if cbt is not None else fbt["adjust"] if fbt is not None else 0.
                    vat_total=vat["total"]+float(held.loc[year])+base_adjust+max(0.,medical_vat_guess)
                    before=sum(v["consumption_tax"] for v in rules.values())
                    for v in rules.values():
                        v["consumption_tax"] *= vat_total/before
                    if os.getenv("SPE_M23_LTG") or os.getenv("SPE_M23_LTG_COST"):
                        grant=tp.local_special_grant(year,bases(gross)[tp.FOOD])
                        rules["CENTRAL"]["transfer_out"]+=grant   # symmetric bilateral transfer CENTRAL -> LOCAL, eliminated on consolidation
                        rules["LOCAL"]["transfer_in"]+=grant
                    if reb_amt:
                        rules["CENTRAL"]["other_benefits"]+=reb_amt   # cash benefit to households (GOV->HH leg is booked through the engine adapter)
                ss_split = None
                ss_link_row = {}
                if ss_quote is not None:
                    if NativeSSFinance.benefit_link_on():
                        ss_split = NativeSSFinance.benefit_link(rules,fa,CashBridge.SHARES,
                            *(getattr(state,"ss_share_base",None) or (state.cash_share,state.mk_share)))
                    if NativeSSFinance.state_link():
                        ss_link_row = NativeSSFinance.apply_state_link(rules,fa,idx["prices"],ss_basis.national_share)
                    rules["SOCIAL_SECURITY"]["social_contributions"] += math.fsum(ss_quote["addon"].values())
                ss_policy_row = None
                if NativeSSPolicy.enabled():   # M24t (all default OFF): changes the year's fiscal rows before the ledger composition
                    ss_policy_row = NativeSSPolicy.apply(rules,year,ss_history,demo,hh_ratio,CashBridge.SHARES,
                                                         skip_relief=NativeSSBurden.enabled())
                ss_burden_row = None
                if NativeSSBurden.enabled() or NativeSSCompare.bond_on():   # M24u (all default OFF)
                    total = {}
                    if NativeSSBurden.settings()["revision"] and year >= NativeSSBurden.REVISION_FIRST:
                        total = NativeSSFinance.premium_quote(year,state.cash_result["ledger"],ss_revision_total)
                        if NativeSSBurden.settings()["pension"]:   # M24v (default OFF)
                            total.update(NativeSSBurden.other_schemes(year,state.cash_result["ledger"],ss_revision_total,
                                state.cash_state["arrears"],pen_quote["draw"] if pen_quote else 0.))
                    if cmp_quote is not None and total:
                        total = NativeSSCompare.revision_total(total,cmp_quote)
                    ss_burden_row = NativeSSBurden.apply(rules,year,total,CashBridge.SHARES,hh_ratio,ss_kappa,
                        cmp_quote if cmp_quote is not None and NativeSSCompare.bond_on() else None)
                    if cmp_quote is not None and NativeSSCompare.bond_on():
                        for k in NativeSSBurden.SCHEMES:
                            ss_burden_row.update({"bridge_"+k:cmp_quote["bridge"][k],"surcharge_"+k:cmp_quote["surcharge"][k]})
                if copay_exempt and policy!="OFF":   # M24aq: applied after the year's patient charge is known
                    if CBI is None: raise ValueError("SPE_COPAY_EXEMPT needs the common base table")
                    pc_sq=med["baseline_patient_model_trn"]
                    pc=pc_sq+(ss_burden_row["patient_extra"] if ss_burden_row else 0.)
                    cp_delta=CBI.add_copay(cbt,year,pc,pc_sq,rates[0],os.getenv("SPE_F_MED_DIAGNOSTIC")=="ON",
                                           float(os.getenv("SPE_MED_INPUT_SHARE","0")))
                    cp_before=sum(v["consumption_tax"] for v in rules.values())
                    for v in rules.values():
                        v["consumption_tax"] *= (cp_before+cp_delta)/cp_before
                    base_adjust+=cp_delta; vat_total+=cp_delta
                delivery_cut = None
                if delivery is not None:   # post-M24 A-2 (default OFF): suppliers' delivery, from opening information only
                    delivery_cut = GovDelivery.apply(rules, delivery)
                ss_comp = None
                if NativeSSBasis.ledger_on():
                    if NativeSSFinance.benefit_link_on():
                        raise ValueError("SNA_SS composition replaces the benefit link; set only one")
                    ss_comp = NativeSSBasis.composition(rules["SOCIAL_SECURITY"],CashBridge.SHARES,ss_kappa)
                if CORP_MODE:
                    nfc_central,nfc_local,fin_central,fin_local = (max(0., x) for x in guess[6:10])
                    rules["CENTRAL"]["corporate_tax"] = nfc_central + fin_central
                    rules["LOCAL"]["corporate_tax"] = nfc_local + fin_local
                    rules["SOCIAL_SECURITY"]["corporate_tax"] = 0.
                elif diagnosis or trade_enabled:
                    old_tax = sum(v["corporate_tax"] for v in rules.values())
                    if old_tax <= 0.:
                        raise ValueError("Missing existing fiscal allocation weights")
                    for v in rules.values():
                        v["corporate_tax"] *= max(0., guess[6]) / old_tax
                if personal_mode:
                    old_income = sum(v["income_tax"] for v in rules.values())
                    if old_income <= 0.:
                        raise ValueError("missing fixed personal tax fiscal shares")
                    for v in rules.values():
                        v["income_tax"] *= max(0., personal_guess) / old_income
                if recon_order:   # M24ai (default OFF)
                    recon_add = recon_order*(investment_quote if rplan else d)
                    if delivery is not None:
                        delivery_cut["cut_capital"] += (1.-delivery["gov_delivery_ratio"])*recon_add
                        recon_add *= delivery["gov_delivery_ratio"]
                    rules["CENTRAL"]["net_fixed_capital"] += recon_add
                struct_cut=0.0; struct_fill=1.0
                if os.getenv("SPE_STRUCT_ALLOC"):
                    mode_=os.environ["SPE_STRUCT_ALLOC"]
                    if mode_ not in ("SYMMETRIC","SYMMETRIC_ALL"):
                        raise ValueError("SPE_STRUCT_ALLOC")
                    fill_=state.rows[-1].get("RAT_scale",1.0)
                    struct_fill=1.0 if not fill_==fill_ else min(1.0,max(0.0,float(fill_)))
                    for scope_,v in rules.items():
                        social_=scope_=="SOCIAL_SECURITY"
                        if social_ and mode_!="SYMMETRIC_ALL":
                            continue
                        if v["supplies"]>0:
                            struct_cut+=(1.0-struct_fill)*v["supplies"]; v["supplies"]*=struct_fill
                        gross_=v["depreciation"]+v["net_fixed_capital"]
                        if gross_>0:
                            struct_cut+=(1.0-struct_fill)*gross_; v["net_fixed_capital"]=struct_fill*gross_-v["depreciation"]
                        if social_:
                            for key_ in ("medical","care"):
                                if v[key_]>0:
                                    struct_cut+=(1.0-struct_fill)*v[key_]; v[key_]*=struct_fill
                struct_box=(struct_cut,struct_fill)
                if os.getenv("SPE_DIAG_GOV_SCALE"):
                    k_=caprow["capacity"]/580.0
                    for scope_,v in rules.items():
                        if scope_=="SOCIAL_SECURITY":
                            continue
                        if v["supplies"]>0:
                            v["supplies"]*=k_
                        gross_=v["depreciation"]+v["net_fixed_capital"]
                        if gross_>0:
                            v["net_fixed_capital"]=k_*gross_-v["depreciation"]
                ratio=sum(v["transfer_out"] for v in rules.values())/sum(v["transfer_in"] for v in rules.values())
                fiscal={}
                taxes=("income_tax","consumption_tax","corporate_tax","other_tax")
                for s,v in rules.items():
                    tax=sum(v[k] for k in taxes)
                    rec=tax+v["social_contributions"]+v["other_revenue"]+v["transfer_in"]*ratio+max(-v["other_nonfinancial"],0.)
                    if cb_mode and s=="CENTRAL":
                        rec+=cb_receipt
                    exp=sum(v[k] for k in ("pension","medical","care","other_benefits","payroll","supplies","depreciation","net_fixed_capital","other_expense","transfer_out"))+max(v["other_nonfinancial"],0.)
                    debt=fin[s]["debt_close"]; assets=fin[s]["assets_close"]
                    r=float(fa.loc[s,"borrowing_rate"]); y=float(fa.loc[s,"asset_yield"])
                    if s in ("CENTRAL","LOCAL"):
                        from Research_Closure import effective_rate
                        r=effective_rate(r,year)
                    gov_frame=os.getenv("SPE_GOV_FRAME","")   # M24p limited sensitivity of the common convenience frame
                    if gov_frame not in ("","REF_FY19","REF_FY21","OFF_FIXED","GDP_LINK","CAPOFF"):
                        raise ValueError("SPE_GOV_FRAME")
                    gov_need=os.getenv("SPE_GOV_NEED","")
                    if gov_need not in ("","ARREARS"):
                        raise ValueError("SPE_GOV_NEED must be ARREARS or unset")
                    fiscal_mode=dict(a.fiscal_mode,frame=gov_frame) if gov_frame else a.fiscal_mode
                    frame=a.fiscal_model.frame(fiscal_mode,real*d,0.) if s=="CENTRAL" else 0.
                    ip,ir=r*debt,y*assets
                    if pen_quote is not None and s=="SOCIAL_SECURITY":
                        ir-=pen_quote["income_forgone"]
                    if cmp_quote is not None and s=="SOCIAL_SECURITY":
                        ir-=math.fsum(cmp_quote["fund_forgone"].values())
                    step=sim([year],[rec-exp-ip+ir],[debt],[assets],[debt],debt,assets,r,y,frame,
                             dict(s=None,excess=True,dyn=True,shift=0.,order="ASSETS_FIRST"),
                             a_floor=float(fa.loc[s,"conditional_opening_assets"]))[0]
                    if market_mode and s=="CENTRAL":
                        step["frame_cap_nominal"]=frame
                        fin_guess, hh_guess = base_guess[-3:-1] if buyers else base_guess[-2:]
                        arrears_need=0.
                        if gov_need:
                            arrears_need=max(0.,sum(x["out"] for x in state.cash_state["arrears"] if x["payer"]=="GOV")
                                             -state.cash_state["dep"]["GOV"])
                        placement = cap_issue(step,fin_guess,hh_guess if market_mode=="G2" or buyers else 0.,
                                              state.cash_state["dep"]["HH"],base_guess[-1] if buyers else 0.,
                                              state.cash_state["dep"]["NFC"],extra_need=arrears_need)
                        if pension_mode:
                            # Cap the supplemental order before the recognized issue is posted.
                            budget=Pension.opening_budget(state.fin_sector_book,credit_session.s["reserves"],real*d,
                                pension_rows[-1]["benefit_unpaid_diag"] if pension_rows else 0.)
                            order=min(max(0.,without_cb[-1]),budget["investable"],budget["willing"],placement["unabsorbed"])
                            for name in ("net_financing","net_issuance","ordinary_issuance","debt_close","net_debt","unallocated_cash"):
                                step[name]+=order
                            placement["ins_actual"]=order
                            placement["unabsorbed"]-=order
                        if arrears_need>0.:   # current-year accrual first; the rest is arrears finance, not current funding
                            af=max(0.,step["net_issuance"]-placement["accrual_offer"])
                            step["arrears_financing"]=af
                            step["unallocated_cash"]-=af
                            placement["arrears_financing"]=af
                    if f_repay and s=="CENTRAL":
                        # M24am: one booking for every additional repayment (M24q and M24ak routes): maturing bonds redeemed from the
                        # opening cash stock, the same as the common surplus redemption.  Current-year flows are not touched.
                        for name in ("debt_close","net_debt"):
                            step[name]-=f_repay
                        step["net_redemption"]+=f_repay
                    if red_quote is not None and s in ("CENTRAL","LOCAL"):   # M24ag: stock redemption, not a current-year flow
                        part=red_quote["redemption_central" if s=="CENTRAL" else "redemption_local"]
                        for name in ("debt_close","net_debt"):
                            step[name]-=part
                        step["net_redemption"]+=part
                    fiscal[s]=dict(step,primary_revenue=rec,primary_expenditure=exp,pb=rec-exp,
                                   tax=tax,interest_paid=ip,interest_received=ir,
                                   uncovered_need=max(0.,-step["unallocated_cash"]))
                gg={key:sum(fiscal[s][key] for s in SCOPES) for key in
                    ("primary_revenue","primary_expenditure","pb","tax","interest_paid","interest_received","debt_close","uncovered_need")}
                internal=sum(v["transfer_out"] for v in rules.values())
                gg["primary_revenue"]-=internal; gg["primary_expenditure"]-=internal
                fiscal["GENERAL_GOVERNMENT"]=gg
                contribution=sum(v["social_contributions"] for v in rules.values())
                n=dict(nominal_gdp_trn=real*d,real_gdp_trn=real,implicit_gdp_deflator=d,
                       b5_wage_bill=comp*p["HH_prim_net"]/p["HH_comp"],b5_employer_contribution=contribution*emp_ratio,
                       b5_household_contribution=contribution*hh_ratio,social_contributions=contribution,
                       consumption_real_trn=0.)
                if ss_policy_row and ss_policy_row["relief"]:   # M24t: the relief lowers the household's own share only
                    before_relief=contribution+ss_policy_row["relief"]
                    n["b5_employer_contribution"]=before_relief*emp_ratio
                    n["b5_household_contribution"]=before_relief*hh_ratio-ss_policy_row["relief"]
                if ss_burden_row is not None:   # M24u: named household / employer changes on top of the fixed ratios
                    hh_change = {k:ss_burden_row["household_change_"+k] for k in NativeSSBurden.SCHEMES}
                    emp_change = {k:ss_burden_row["employer_change_"+k] for k in NativeSSBurden.SCHEMES}
                    unchanged = contribution-math.fsum(hh_change.values())-math.fsum(emp_change.values())
                    n["b5_employer_contribution"]=unchanged*emp_ratio+math.fsum(emp_change.values())
                    n["b5_household_contribution"]=unchanged*hh_ratio+math.fsum(hh_change.values())
                n.update({key:sum(v[key] for v in rules.values()) for key in taxes})
                iv=dict(capacity=cap,depreciation=dep,capital_open=opening.capital,
                        capital_close=opening.capital,delivery_ratio=1.,native_authorized=caprow["ordinary_authorized"],nominal_realized_formation_at_output_price=0.)
                if os.getenv("SPE_STRUCT_ALLOC"):
                    iv["struct_cut"],iv["struct_fill"]=struct_box
                if os.getenv("SPE_TARGET_CAPACITY"):   # default OFF
                    if os.getenv("SPE_TARGET_CAPACITY") != "EX_DISRUPTION" or os.getenv("SPE_STRUCT_CAPITAL") != "USER_COST":
                        raise ValueError("SPE_TARGET_CAPACITY=EX_DISRUPTION requires SPE_STRUCT_CAPITAL=USER_COST")
                    iv["research_capacity_disruption"]=float(caprow["disruption"])
                if recon_private:   # M24aj (default OFF)
                    iv["native_private_recon"]=recon_private
                if pen_quote is not None:
                    iv["pension_quote"]=pen_quote
                if cmp_quote is not None and NativeSSCompare.settings()["fund"]:
                    iv["ss_fund_quote"]=dict(draw=cmp_quote["fund_draw"],forgone=cmp_quote["fund_forgone"])
                if f_repay:
                    iv["f_repay"]=f_repay
                    if os.getenv("SPE_F_REPAY_FUNDABLE"):
                        iv["f_repay_cash"]=f_repay_cash
                if red_quote is not None and red_quote["redemption"]>0.:
                    iv["surplus_redeem"]=red_quote["redemption"]
                if ss_quote is not None:
                    iv["ss_link_row"]=ss_link_row
                    iv["ss_finance"]=dict(ss_quote,items=ss_split[2]) if ss_split else ss_quote
                    if ss_split:
                        iv["ss_benefit_link"]=ss_split[:2]
                if ss_comp is not None:
                    iv["ss_ledger"]=(ss_comp["cash_share"],ss_comp["mk_share"],ss_comp["transfer_out"])
                    iv["ss_finance"]=dict(iv.get("ss_finance") or {},items=ss_comp["items"])
                    if ss_policy_row is not None:
                        targeted={k:ss_policy_row["targeted_"+k] for k in ("PEN","MED","LTC","OTH") if ss_policy_row["targeted_"+k]}
                        if targeted:
                            iv["ss_finance"]["state_addon"]=targeted
                if ss_burden_row is not None:
                    if ss_comp is None:
                        raise ValueError("M24u needs the M24s ledger composition")
                    iv["ss_finance"]["cash_addon"]={"household_contribution":hh_change,"employer_contribution":emp_change}
                    state_addon = dict(iv["ss_finance"].get("state_addon") or {})
                    for k in NativeSSBurden.SCHEMES:
                        v = ss_burden_row["treasury_change_"+k]
                        if v:
                            state_addon[k] = state_addon.get(k,0.) + v
                    if state_addon:
                        iv["ss_finance"]["state_addon"]=state_addon
                    iv["ss_burden_obs"]=ss_burden_row
                if NativeSSBasis.transfer_on():   # contributions of other scopes are not paid to the funds
                    iv["ss_own_revenue"]=contribution-n["b5_employer_contribution"]-n["b5_household_contribution"]
                if ss_policy_row is not None:
                    iv["ss_policy_obs"]=((idx["prices"],idx["wage"]),ss_policy_row)
                if os.getenv("SPE_CORPORATE_FUNDING_PLAN") == "ON":
                    prior = state.rows[-1]
                    iv["funding_prior_nominal"] = prior["gdp_nominal"]
                    iv["workingcap_opening"] = workingcap_opening
                    iv["funding_prior_cash"] = prior.get("D_nfc_operating_cash_raw", float("nan"))
                if CORP_MODE:
                    iv["native_nfc_corporate_tax"] = nfc_central + nfc_local
                if INVEST_MODE:
                    iv["native_investment_quote"] = investment_quote
                if investment_signal is not None:
                    iv["research_investment_signal"] = investment_signal
                iv["policy_merchant_price_factor"]=HouseholdPrice.budget_factor(price_factor)
                if pw:
                    for key_ in ("PW_c_factor","PW_inv_factor","PW_wealth_add_nominal","PW_dep_add","PW_loan_add"):
                        iv[key_.lower()] = pw[key_]
                import RowSettlement
                if RowSettlement.credit_years() is not None:   # M24l: opening information only
                    iv["export_exposure_open"] = RowSettlement.exposure(state.cash_state)
                if IMPORT:
                    iv["import_tax_factor"]=price_factor; iv["import_tax_food_share"]=food_share; iv["import_tax_standard_rate"]=rates[0]
                if cash_delivery:
                    iv["cash_delivery_wedge"] = max(0.,delivery_wedge)
                if trade_enabled:
                    iv["native_supply"] = cap * d
                if cash_enabled:
                    iv.update(household_cash_gap=guess[3], firm_cash_gap=guess[4])
                if closure:
                    iv.update(patient_claim=med["baseline_patient_model_trn"],
                              cash_hold_hh=shock_hold if shock == "HH" and year == 2027 else 0.,
                              cash_hold_nfc=shock_hold if shock == "NFC" and year == 2027 else 0.)
                if upstream:
                    from Government import inputs
                    gov = inputs(rules, fiscal)
                    iv.update({f"fiscal_{key}": value for key,value in gov.items()})
                    if income_mode == "FULL":
                        iv["fiscal_other_revenue"] = sum(v["other_revenue"] for v in rules.values())
                if ss_burden_row is not None:
                    if ss_burden_row["patient_extra"]:   # paid inside household consumption, as the existing patient charge
                        iv["patient_claim"] = med["baseline_patient_model_trn"] + ss_burden_row["patient_extra"]
                    if NativeSSBurden.settings()["firm"]:   # private employers only; government staff keep the pass-through
                        iv["ss_firm_emp"] = math.fsum(emp_change.values())*(1.-iv.get("fiscal_payroll",0.)/comp)
                if finance_mode:
                    iv["hh_old_cash"] = guess[5]
                if native_credit:
                    credit_guess = (core_guess[:-4] if native_liq else core_guess[:-3]) if ext_native else core_guess
                    iv.update(NativeCredit.values(credit_guess[-NativeCredit.CONTROL_COUNT:]))
                if ext_native:
                    g = core_guess[:-1] if native_liq else core_guess
                    iv.update(external_hh_spend=g[-3],external_nfc_cash=g[-2],external_bank_room=max(0.,g[-1]))
                    if native_liq:
                        iv["asset_sale_room"]=max(0.,core_guess[-1])
                if market_mode:
                    iv["gov_plan"]=placement
                    iv["gov_primary_hh"]=placement["hh_actual"]
                    iv["gov_primary_nfc"]=placement["nfc_actual"]
                    if cb_mode:
                        iv["cb_receipt"]=cb_receipt
                if hh_asset_mode:
                    iv["hh_asset_scheduled_principal"] = hh_scheduled_principal
                trial=isolated(state,year,n,iv,fiscal)
                assert (len(state.rows),len(state.led.flows),state.Kc)==opening_receipt
                row=trial.rows[-1]
                latent=row["gdp_expenditure_side"]+(1-trial.m_ratio)*sum(row[k] for k in
                       ("RAT_unrealised_C_hh","RAT_unrealised_I_hh","RAT_unrealised_I_firm"))
                if IMPORT:
                    latent+=trial.m_ratio*row["RAT_unrealised_C_hh"]*(1.-1./price_factor)
                if "RAT_unrealised_X" in row:   # M24k shared export supply: unfilled export orders are part of latent demand
                    latent+=(1-trial.m_ratio)*row["RAT_unrealised_X"]
                expenditure = row["gdp_expenditure_side"]
                if cash_delivery:
                    if trade_enabled:
                        trade_trial=trial.native_trade_trial
                        losses=trade_trial[2]
                    else:
                        losses = delivery_losses(trial.cash_result["ledger"])
                    expenditure -= losses["domestic_orders"]
                    latent -= losses["domestic_orders"]
                consumption_target = row["HH_consumption"]
                if cash_delivery:
                    consumption_target -= losses["household_orders"]
                wedge_trial=0.0
                if wedge_share:   # M24ae: the ceiling binds quantities, so the price wedge sits on top of capacity
                    wedge_trial=wedge_share*(row["HH_market_consumption"]-(losses["household_orders"] if cash_delivery else 0.0))
                target=[min(cap+wedge_trial/d,latent/d),consumption_target,row["HH_disposable"]]
                if cash_enabled:
                    import InvestFunds   # M24m: default OFF
                    nfc_gap = InvestFunds.funds_gap(trial.cash_gap["NFC"], trial.cash_result, row) if InvestFunds.active() else trial.cash_gap["NFC"]
                    target.extend([getattr(trial,"hh_cash_target",trial.cash_gap["HH"]), nfc_gap])
                    if finance_mode:
                        target.append(trial.hh_old_cash)
                if CORP_MODE:
                    profit_column = ENTERPRISE_SCHEMA.split().index("entrepreneurial_profit")
                    profits = {entry[1]: entry[profit_column] for entry in trial.cash_result["enterprise_profit"]}
                    trial.corporate_profile = corp_profile(
                        year, profits, trade_trial[3], getattr(state,"corporate_profile",{}), central_share)
                    target.extend(corp_controls(trial.corporate_profile))
                elif trade_enabled:
                    profit = sum(entry[8] for entry in trial.cash_result["enterprise_profit"])
                    target.append(max(0.,profit) * tax_anchor / profit_anchor)
                elif diagnosis:
                    target.append(trial.cash_result["enterprise_tax_target"])
                if native_credit:
                    credit_result, controls = NativeCredit.evaluate(credit_session,trial,year)
                    target.extend(controls)
                if ext_native:
                    ext = trial.cash_result["external_positions"]
                    shared_bank_limit = (trial.cash_result["credit_choice"]["bank"] if choice_mode else
                                         bank_quote(ext_native, row["gdp_nominal"], credit_result,credit_session.p,ext))
                    sold=trial.cash_result["bond_sale"]["sold"] if native_liq else 0.
                    target.extend([ext["investor_acquired"]+sold+(placement["hh_actual"] if market_mode else 0.),ext["investor_acquired"]+ext["bank_acquired"],shared_bank_limit])
                    if native_liq:
                        sale_control=(trial.cash_result["credit_choice"]["meta"]["sale_target"]
                                      if choice_mode and choice_mode != "C1" else
                                      sale_need(row["gdp_nominal"],credit_result,credit_session.p,ext,trial.cash_result["bond_sale"]))
                        if os.getenv("SPE_HOUSEHOLD") in ("H2","H3"):
                            sale_control = 0.
                        target.append(sale_control)
                if market_mode:
                    choice = trial.cash_result["credit_choice"]
                    market = trial.cash_result["government_market"]
                    fin_target,hh_target,nfc_target,trace,entries=clear(
                        placement,choice["gov"],market["hh_wish"],market["hh_cash"],market["nfc_wish"],market["nfc_cash"])
                    target.extend([fin_target,hh_target])
                    if buyers:
                        target.append(nfc_target)
                    if pension_mode:
                        target.append(Pension.quote(placement,(fin_target,hh_target,nfc_target),budget))
                if cb_mode:
                    cb_next, cb_trace, cb_journal=trial.cash_result["cb_plan"]
                    target.append(cb_trace["treasury_receipt"])
                medical_gross, medical_vat = medical_tax(year,trial.cash_result["ledger"]) if med_overlay else (0.,0.)
                medical_detail = medical_year(medical_gross,.05,tp.broaden_share_f(year,tp.MED),
                    theta,0.,0.,0.,"KEEP",on=med_overlay)
                if theta:
                    medical_vat = medical_detail["payable"]
                care_gross,care_output,care_credit=care_tax(year,trial.cash_result["ledger"],care_theta) if care_overlay else (0.,0.,0.)
                medical_vat += care_output-care_credit   # carried in the same VAT leg; reported separately
                if med_overlay:
                    guess=[*guess,medical_vat_guess]
                    target.append(medical_vat)
                if personal_mode:
                    items = income_sources(trial.cash_result, row)
                    personal = profile(year, items, effective, personal_mode, addback=diagnostic.addback,
                        extra=PersonalTax.extra_income(trial.cash_result, row, n3_lines, n3_share) if n3_lines else None)
                    target.append(personal["target"])
                    guess = [*guess, personal_guess]
                errors=[v-u for u,v in zip(guess,target,strict=True)]
                finance = [r[key] for r in fiscal.values()
                           for key in ("pb","tax","debt_close","primary_expenditure")]
                finance += [row["DEP_"+k] for k in trial.led.A]
                finance += [row["AP_"+k] for k in trial.led.A]
                finance += [row["F_room"],row["HH_room"],row["LOAN_L_NFC"],row["LOAN_L_HH"]]
                if cash_enabled:
                    cash = trial.cash_result["annual"]
                    if closure:
                        finance += [trial.rows[-1]["AR_"+k] for k in trial.led.A]
                        finance += [trial.cash_state["dep"].get(k, 0.) for k in
                                    ("SS_PEN","SS_MED","SS_LTC","SS_OTH")]
                    finance += [cash[k] for k in ("new_unpaid","repaid","payables_close",
                                                 "bop_ca_financed","ext_claims_close","memo_closure_residual")]
                return dict(locals(), d=d, capacity=cap)
            bracket = cash_delivery and os.getenv("SPE_TRADE_SOLVE") == "BRACKET"
            scheduled = str(year) in os.getenv("SPE_TRADE_SOLVE_YEARS","2049").split(",")
            if trade_enabled or bracket:
                from WedgeSolve import solve
                def record(candidate, wedge, phase):
                    errors = candidate["errors"]
                    history.append(dict(year=year, iteration=len(history)+1, phase=phase,
                        branch="CAPACITY" if candidate["latent"]/d >= cap else "DEMAND",
                        wedge=wedge, gdp_residual=errors[0], consumption_residual=errors[1],
                        income_residual=errors[2], household_cash_residual=errors[3],
                        firm_cash_residual=errors[4], expenditure_residual=candidate["expenditure"]-candidate["real"]*d,
                        wedge_residual=candidate["losses"]["domestic_orders"]-wedge,
                        residual_vector=repr([float(x) for x in errors])))
            if bracket and scheduled and not trade_enabled:
                solved, wedge = solve(evaluate, guess[:-1], float(os.environ["SPE_TRADE_UPPER"]), TOL, record)
                guess = [*solved,wedge]
            if sensitivity == "LOW_SEED" and year == 2041:
                guess[0] *= 0.8
            inspect_year = eq_active and year == 2041
            if inspect_year:
                from credit_engine import cohort_step, cohort_new
                from fin_credit import P0
                credit_parameters={**P0,**credit_session.p}
                import NativeClosure   # M24y: the debt due after refinancing (default OFF: state unchanged)
                refi_opening = deepcopy(credit_session.s)
                if NativeClosure.on("SPE_BANK_REFI"):
                    NativeClosure.refinance(refi_opening, credit_parameters["lev_nfc"], credit_parameters["maturity"], year)
                due, _ = cohort_step(refi_opening.get("cohorts_nfc",cohort_new()),year,0.,0.,
                    int(credit_parameters["maturity"]),credit_parameters["loss_given_arrears"])
                nfc_due = due["due_total"]
                principal_index=credit_offset+3
                guess[0] *= eq_seed
                last_update = "SEED"
            initial_guess = guess[:]
            audit_open_credit = deepcopy(credit_session.s) if native_credit and year == 2041 else None
            solver_guard = os.getenv("SPE_SOLVER_GUARD","")   # M24ab (default OFF): see below
            if solver_guard not in ("","FEASIBLE"):
                raise ValueError("SPE_SOLVER_GUARD must be FEASIBLE or unset")
            good_guess = None
            for i in range(1,1801 if hh_trial_restart else 401):
                if trade_enabled and i == 401:
                    current_orders = math.fsum(entry["order"] for entry in trial_values["trade_trial"][3]
                                               if entry["payee"] == "NFC")
                    if current_orders > 0.:
                        solved, wedge = solve(evaluate, guess[:-1], current_orders, TOL, record,
                                              trial_seed=initial_guess[:-1],
                                              initial_wedge=max(0., guess[-1]))
                        guess = [*solved,wedge]
                        previous = None
                        stepper = FixedPointStep()
                elif hh_trial_restart and i in (401,751,1101,1451):
                    seed = (i-401)//350
                    guess = initial_guess[:]
                    hh_shift, firm_shift = ((5.,-5.),(-5.,5.),(20.,-20.),(-20.,20.))[seed]
                    guess[3] += hh_shift
                    guess[4] += firm_shift
                    previous = None
                    stepper = FixedPointStep()
                if inspect_year:
                    raw_principal=guess[principal_index]
                    if eq_project:
                        guess[principal_index]=project(raw_principal,nfc_due)
                if cash_delivery:
                    guess, delivery_wedge = guess[:-1], guess[-1]
                # M24ab: a trial that breaks the corporate cash constraint (negative deposit) is not a candidate solution.
                # With the guard on, the step from the last feasible trial is halved; tolerances and the ceiling are unchanged.
                full_guess = [*guess,delivery_wedge] if cash_delivery else list(guess)
                def step_back(reason):
                    print(f"SOLVER_GUARD year {year} iteration {i}: {reason}; step halved",flush=True)
                    return [g+.5*(u-g) for g,u in zip(good_guess,full_guess)]
                try:
                    trial_values = evaluate(guess, delivery_wedge if cash_delivery else 0.)
                except ValueError as error:
                    if not (solver_guard and good_guess and ("corporate funding input" in str(error) or "negative import tax" in str(error))):
                        raise
                    guess = step_back(str(error)[:60]); stepper = FixedPointStep(); previous = None
                    continue
                except KeyError as error:
                    if (os.getenv("SPE_ROW_CAPACITY") != "ON"
                            or not str(error.args[0]).startswith("SS item without scheme rule:")):
                        raise
                    print(f"STOP unidentified SS scheme at {year} iteration {i}: {error}",flush=True)
                    break
                (trial,row,real,n,iv,expenditure,latent,errors,target,finance,fiscal,gg,
                 contribution,comp,gov,rules,ratio) = (trial_values.get(k) for k in
                 ("trial","row","real","n","iv","expenditure","latent","errors","target","finance",
                  "fiscal","gg","contribution","comp","gov","rules","ratio"))
                if solver_guard:
                    nfc_cash = trial.cash_state["dep"]["NFC"]
                    # only a gross overdraft (more than 1 trillion) is stepped back from; iterates near zero are left to converge
                    if not (nfc_cash >= -1.0 and all(math.isfinite(v) for v in target)):
                        if good_guess:
                            guess = step_back(f"NFC deposit {nfc_cash:.3f}"); stepper = FixedPointStep(); previous = None
                            continue
                    else:
                        good_guess = full_guess
                if ss_memo_ledger is not None and (year == 2040 or year == 2054):
                    memo = trial.cash_result["ss_unallocated"]
                    ss_probes.append(dict(**memo, iteration=i,
                        real_gdp=real, gdp_nominal=n, gdp_demand=expenditure,
                        nominal_tax=gg["tax"], primary_balance=gg["pb"],
                        max_residual=max(map(abs,errors))))
                credit_result,placement,budget,cb_next,cb_trace,cb_journal,trace,entries,sold,ext,shared_bank_limit,sale_control,losses,cb_receipt,market = (
                    trial_values.get(k) for k in (
                    "credit_result","placement","budget","cb_next","cb_trace","cb_journal","trace","entries",
                    "sold","ext","shared_bank_limit","sale_control","losses","cb_receipt","market"))
                cash_change = math.inf if previous is None else max(abs(u-v) for u,v in zip(previous,finance))
                previous=finance
                price_error=abs(d-deepcopy(price).begin(year,ANCHOR)["adjusted_deflator"])
                history.append(dict(year=year,iteration=i,branch="CAPACITY" if latent/d>=cap else "DEMAND",cash_fiscal_delta=cash_change,price_identity_residual=price_error,gdp_residual=errors[0],consumption_residual=errors[1],
                     income_residual=errors[2],expenditure_residual=expenditure-real*d,
                     price_index=d,nominal_tax=gg["tax"],public_balance=gg["pb"],nfc_room=row["F_room"]))
                if cash_enabled:
                    history[-1].update(household_cash_residual=errors[3], firm_cash_residual=errors[4])
                    if finance_mode:
                        history[-1]["hh_old_cash_residual"] = errors[5]
                if diagnosis or trade_enabled:
                    history[-1]["enterprise_tax_residual"] = max(map(abs,errors[6:10])) if CORP_MODE else errors[6]
                if native_credit:
                    history[-1]["credit_controls_residual"] = max(map(abs,errors[-NativeCredit.CONTROL_COUNT:]))
                if ext_native:
                    history[-1]["external_controls_residual"] = max(map(abs,errors[-3:]))
                if market_mode:
                    history[-1]["government_market_residual"]=max(map(abs,errors[-(3 if buyers else 2):]))
                if pension_mode:
                    history[-1]["insurance_market_residual"]=abs(errors[-2 if cb_mode else -1])
                if cb_mode:
                    history[-1]["boj_receipt_residual"]=abs(errors[-1])
                if loss_mode and os.getenv("SPE_LOSS_START") and year == int(os.getenv("SPE_LOSS_START_YEAR","0")):
                    history[-1].update(loss_trial_guess=repr([float(v) for v in guess]),
                                       loss_residual_vector=repr([float(v) for v in errors]))
                if cash_delivery:
                    guess.append(delivery_wedge)
                    target.append(losses["domestic_orders"])
                    errors.append(target[-1]-guess[-1])
                    history[-1]["cash_delivery_wedge_residual"] = errors[-1]
                history[-1]["residual_vector"] = repr([float(v) for v in errors])
                if audit_open_credit is not None:
                    assert credit_session.s == audit_open_credit
                    debt_trace.append(dict(year=year, iteration=i, solver=sensitivity or "EXISTING",
                        guess=repr([float(v) for v in guess]), target=repr([float(v) for v in target]),
                        principal_request=credit_result["scheduled_nfc"]+credit_result["opening_due_nfc"],
                        principal_payment_candidate=credit_result["principal_nfc"],
                        principal_guess=iv["credit_repay_nfc"], credit_demand=credit_result["demand_nfc"],
                        credit_approval=credit_result["approved_nfc"], cap_liquidity=credit_result["cap_liquidity"],
                        firm_investment=row["I_firm"], real_gdp=real, desired_real=latent/d,
                        residual=max(map(abs,errors)), cash_residual=cash_change, committed=False))
                    if inspect_year:
                        assert abs(nfc_due-debt_trace[-1]["principal_request"])<=TOL
                        debt_trace[-1].update(raw_principal=raw_principal,step_used=last_update,
                            principal_index=principal_index,projection=eq_project,
                            repayment_funds=credit_result["repayment_funds_nfc"],
                            operating_cash=row["D_nfc_operating_cash_raw"],
                            reserves_screen=credit_result["proxy_at_screen"],
                            deposits_screen=credit_result["deposits_at_screen"],
                            signed_liquidity=credit_result["signed_liquidity_at_screen"],
                            capacity=cap, expenditure_residual=history[-1]["expenditure_residual"],
                            price_residual=price_error,
                            active=regime(nfc_due,credit_result["principal_nfc"],credit_result["repayment_funds_nfc"],
                                credit_result["demand_nfc"],credit_result["approved_nfc"],
                                credit_result["cap_liquidity"],row["I_firm"],real,cap))
                if max(map(abs,errors))<=TOL and abs(history[-1]["expenditure_residual"])<=TOL and cash_change<=CASH_TOL and price_error<=PRICE_TOL:
                    if audit_open_credit is not None:
                        debt_trace[-1]["committed"]=True
                    if inspect_year:
                        # Local probes use the same opening state and never commit.
                        accepted_trial=credit_session._t
                        for component in (0,credit_offset+1,principal_index):
                            for shift in (-.01,.01):
                                point=guess[:]
                                point[component]+=shift
                                try:
                                    trial_probe=evaluate(point[:-1],point[-1])
                                    mapped=[*trial_probe["target"],trial_probe["losses"]["domestic_orders"]]
                                    delta=[float(x-y) for x,y in zip(mapped,target)]
                                    cp=trial_probe["credit_result"]
                                    eq_probe.append(dict(component=component,shift=shift,
                                        residual=max(abs(x-y) for x,y in zip(mapped,point)),
                                        directional_gap=max(abs(v-(shift if j==component else 0.)) for j,v in enumerate(delta)),
                                        map_delta=repr(delta),output=float(mapped[0]),principal=cp["principal_nfc"],
                                        funds=cp["repayment_funds_nfc"],liquidity=cp["cap_liquidity"],error=""))
                                except (ValueError,AssertionError) as error:
                                    eq_probe.append(dict(component=component,shift=shift,error=repr(error)))
                                finally:
                                    credit_session._t=accepted_trial
                                    assert credit_session.s == audit_open_credit
                    converged=True
                    break
                if not all(math.isfinite(v) for v in target) or target[0]<=0.:
                    break
                if cash_delivery and year == 2049 and os.getenv("SPE_S1_DELIVERY_RETRY") == "DAMPED":
                    damping = (.08,.04,.16,.025,.12)[sum(i>=j for j in (401,751,1101,1451))]
                    guess = [value + damping * error for value,error in zip(guess,errors)]
                    guess[0] = min(cap,guess[0])
                elif hh_trial_restart and i > 400:
                    local_iteration = (i-401) % 350
                    if local_iteration >= 100 and i >= 751:
                        guess=stepper.update(guess,errors)
                    else:
                        damping = .12 if i < 751 else .22
                        guess=[u+damping*e for u,e in zip(guess,errors)]
                elif finance_mode == "FULL" and i>=65 and not (inspect_year and eq_disable):
                    guess=stepper.update(guess,errors)
                    if inspect_year:
                        last_update="STEPPER"
                else:
                    damping = eq_damping if inspect_year else (.22 if sensitivity == "LOW_DAMPING" and year == 2041 else .35)
                    guess=[u+damping*e for u,e in zip(guess,errors)]
                    if inspect_year:
                        last_update=f"PICARD_{damping:g}"
            if not converged:
                pd.DataFrame(history).to_csv(eq/"Iterations.csv",index=False)
                if debt_trace:
                    pd.DataFrame(debt_trace).to_csv(eq/"Debt_Solver_2041.csv",index=False)
                if native_credit:
                    credit_session.discard()
                if i and history and history[-1]["year"] == year:
                    print(f"STOP unaccepted year {year}: {history[-1]}",flush=True)
                else:
                    print(f"STOP unaccepted year {year}",flush=True)
                break
            if os.getenv("SPE_ROW_PROGRESS") == "1":
                print(f"ROW converged on trial {year} iteration {i}",flush=True)
            if trade_enabled:
                trade_credit, previous_orders, _, invoices, roll = trial_values["trade_trial"]
                trial.native_trade_credit = trade_credit
                trial.native_trade_orders = previous_orders
                if losses["domestic_cash_over_capacity"] > TOL:
                    raise ValueError("cash execution above domestic supply envelope")
                tax_base_rows.extend(tax_sources(year, trial.cash_result))
                trade_rows.extend(invoices)
                del trial.native_trade_trial
                trade_roll.extend(dict(entry,year=year) for entry in roll)
            if delivery is not None:
                delivery_rows.append(dict(delivery, **trial_values["delivery_cut"]))
            if dividend_trace is not None:
                if NativePayPolicy.dividend_rule() == "LINTNER":
                    dividend_trace = dict(dividend_trace, div_excess_passed=trial.cash_result["dividend_excess_passed"])
                dividend_rows.append(dividend_trace)
            if personal_mode:
                personal = trial_values["personal"]
                settled = settlement(trial.cash_result)
                assert abs(settled["accrued"]-personal["target"]) <= TOL
                personal_rows.append(dict(year=year, **personal, **settled))
                personal_sources.append(dict(year=year, **trial_values["items"]))
                personal_seed = personal["target"]
            if CORP_MODE:
                for sector, corporate_details in trial.corporate_profile.items():
                    corp_rows.append(dict(year=year,sector=sector,**{key: value for key,value in corporate_details.items()
                                          if key != "cohorts"}))
            if native_credit:
                if loss_mode:
                    previous_credit = credit_session.s
                approved = credit_session.commit()
                if os.getenv("SPE_CR_RISK") == "ON":
                    import expbank
                    expbank.record_accepted(year, credit_session.s["arrears_nfc"], credit_session.s["inc_nfc"],
                                            credit_session.s.get("cohorts_nfc", {}).get("cohorts", []))
                    expbank.record_quote(year, expbank.NOW, approved["approved_nfc"])
                for sector in ("hh","nfc"):
                    assert abs(approved["approved_"+sector] - row["credit_draw_"+sector]) <= TOL
                    assert abs(approved["principal_"+sector] - row["credit_paid_"+sector]) <= TOL
                    assert abs(approved["loans_"+sector+"_close"] - trial.led.L[sector.upper()]["LOAN"]) <= TOL
                assert approved["dividends_paid"] <= approved["dividend_limit"] + TOL
                assert abs(approved["deposits_close"] - trial.led.L["FIN"]["DEP"]) <= TOL
                credit_rows.append(dict(credit_result,status="COMMITTED"))
                if timing_audit and year in TIMING_WINDOW:
                    r2_bridge = (trial.led.A["NFC"]["DEP"], row["credit_paid_nfc"],
                                 trial.led.sector_acct[(year,"NFC")].get("fin:loan_draw",0.))
                    if "row_funding" in trial.cash_result:
                        r2_bridge += (trial.cash_result["row_funding"]["nfc_cash_credit"],)
                    if "A_paid_nfc_capital_cash" in row:
                        if len(r2_bridge) == 3:
                            r2_bridge += (0.,)
                        r2_bridge += (row["A_paid_nfc_capital_cash"],)
                    timing_audit.accept(year,credit_result,row,trial.cash_result,state.cash_state,trial.cash_state,r2_bridge)
                if external_finance_observe:
                    ext_year, ext_lines = capture_external_finance(
                        year, credit_result, row, trial.cash_result, state.cash_state, trial.cash_state)
                    external_finance_annual.append(dict(year=year, **ext_year))
                    external_finance_journal.extend(ext_lines)
                if bank_income_audit:
                    bank_income_audit.accept(year,trial,credit_result,credit_session.p)
                for sector in ("hh","nfc"):
                    for cohort in credit_session.s.get("cohorts_"+sector,{}).get("cohorts",[]):
                        cohort_rows.append(dict(year=year, borrower=sector.upper(),
                            origin=cohort["year"], maturity_year=cohort["year"]+5,
                            original=cohort["principal"], paid_to_date=cohort["paid"],
                            scheduled_to_date=cohort["due_cum"],
                            normal=cohort["principal"]-cohort["due_cum"],
                            overdue=max(0.,cohort["due_cum"]-cohort["paid"])))
            if corporate_funding_active:
                inputs = {key.removeprefix("CFP_"): value for key,value in row.items() if key.startswith("CFP_")}
                external = trial.cash_result.get("row_funding", {})
                corporate_funding_rows.append(dict(year=year, **inputs,
                    credit_executed=credit_result["executed_nfc"],
                    credit_binding=credit_result["binding"],
                    borrower_base=credit_result["screening_base_nfc"],
                    bank_liquidity_capacity=credit_result["cap_liquidity"],
                    bank_borrower_capacity=credit_result["cap_borrower_nfc"],
                    old_export_cash=sum(line[-1] for line in trial.cash_result["row_recovery_cash"]
                                        if line[2:4] == ("NFC","exports")),
                    row_coupon=external.get("coupon_paid",0.),
                    row_redemption=external.get("principal_paid",0.),
                    row_receipt_end=external.get("nfc_cash_credit",0.),
                    deposit_close=trial.cash_state["dep"]["NFC"],
                    investment=row["I_firm"], expected_real_gdp=row.get("F_Yexp_real")))
            if wc_bridge:
                from StagedNFC import bridge
                basis = row.get("F_IF")
                target = trial.cash_gap["NFC"]
                gap, lines = bridge(trial.cash_result["wc_original_claims"], trial.cash_result, target)
                workingcap_gaps.append(dict(year=year, internal_funds=basis, accepted_cash_gap=target,
                    solver_cash_gap=row.get("D_nfc_cash_gap"), realised_operating_cash=basis+target,
                    expected_operating_cash=state.rows[-1].get("D_nfc_operating_cash_raw",float("nan")),
                    **gap))
                workingcap_transactions.extend(dict(year=year, **entry) for entry in lines)
            if ss_memo_ledger is not None:
                accept_ss(ss_memo_ledger,year,trial.cash_result["ss_unallocated"])
            if "rowcap_clearing" in trial.cash_result:
                from NativeROWCapacity import accepted as capture_row_capacity
                cap_row, cap_lines = capture_row_capacity(year,trial)
                row_capacity_rows.append(cap_row)
                row_capacity_lines.extend(cap_lines)
            if row_funding_active and "row_funding" in trial.cash_result:
                funding_rows.append(trial.cash_result["row_funding"])
                funding_cohorts.extend(trial.cash_result["row_funding_cohorts"])
                for vintage, amount in trial.cash_result["row_funding_extinguished"]:
                    funding_claims.append(dict(year=year,vintage=vintage,debtor="ROW",seller="NFC",
                                               amount=amount,mode=trial.cash_result["row_funding"]["mode"]))
            if separated:
                allocation = trial.cash_result["sector_coupon"]
                closed_book=close_book(trial.fin_sector_book,trial.led,allocation)
                if pension_mode:
                    # Remove the prior purchase from the internal custody exactly once; it
                    # is already inside the government's recognized issue in the native ledger.
                    closed_book,policy_trace,policy_entries=Pension.finalize(closed_book,placement,budget,allocation,year)
                    pension_rows.append(policy_trace)
                    if reproduction_audit:
                        reproduction_audit.accept(year,credit_result,policy_trace,trial.cash_result,credit_session.p)
                    pension_entries.extend((year,*entry) for entry in policy_entries)
                if cb_mode:
                    trial.cb_state=cb_next
                    closed_book=CB.close(closed_book,cb_trace,cb_next)
                    cb_rows.append(dict(cb_trace,year=year,treasury_posted=cb_receipt))
                    cb_entries.extend((year,*line) for line in cb_journal)
                if os.getenv("SPE_CB_FACILITY") or os.getenv("SPE_CB_PURCHASE"):
                    import NativeCBOps
                    closed_book = NativeCBOps.close(closed_book, credit_result)
                sector_session.trial(year,closed_book)
                sector_session.commit()
                trial.fin_sector_book=sector_session.committed[year]
                capture_book(year,trial.fin_sector_book)
                coupon_rows.extend((year,sector,accrued,paid) for sector,(accrued,paid) in allocation.items())
            if hh_asset_mode:
                hh_asset_rows.append(accept_household_asset(trial.cash_result["hh_asset"],
                    trace if market_mode else None, hh_asset_rows[-1], trial, year))
            if market_mode:
                if underwriting_audit:
                    underwriting_audit.accept(year,trial.cash_result["credit_choice"],trace,entries)
                market_rows.append(dict(trace,year=year,hh_secondary=sold,hh_combined_wish=market["combined_wish"],
                                        government_cash_open=state.cash_state["dep"]["GOV"],
                                        government_cash_close=trial.cash_state["dep"]["GOV"],
                                        status="COMMITTED"))
                market_entries.extend((year,*entry) for entry in entries)
                market_payments.extend((year,*line) for line in market["cash_comparison"])
            if f_repay:
                paid_extra = getattr(trial,"f_repay_paid",{})
                assert abs(math.fsum(paid_extra.values())-f_repay) <= TOL, ("F_REPAY", year, f_repay, dict(paid_extra), REB.rows[-1].get("repayment_cash_limit"), trial.cash_state["dep"].get("GOV"), float(trial.led.A["GOV"]["DEP"]))
                REB.rows[-1]["repayment_paid"] = math.fsum(paid_extra.values())
                if os.getenv("SPE_F_REPAY_FUNDABLE"):
                    year_end_cash = float(trial.led.A["GOV"]["DEP"])
                    REB.rows[-1].update(repayment_opening_cash=f_repay_cash, repayment_year_end_cash=year_end_cash)
                    assert year_end_cash >= -TOL, ("F_REPAY_YEAR_END_CASH", year, year_end_cash)
            if NativeSSBasis.ledger_on() or NativeSSBasis.transfer_on() or NativeSSBasis.coverage_on() or NativeSSBasis.bridge_on():
                ss_basis_rows.append(dict(year=year,ledger_cash_share=trial.cash_share,ledger_market_share=trial.mk_share))
            if NativeSSPolicy.enabled():
                policy_obs,policy_record = trial.ss_policy_obs
                assert policy_record["year"] == year
                ss_history[year] = policy_obs
                ss_policy_rows.append(dict(policy_record,prices=policy_obs[0],wage=policy_obs[1]))
            if cmp_quote is not None:
                ss_cmp_state = cmp_quote["next_state"]
                ss_cmp_rows.append(cmp_quote["row"])
            if NativeSSBurden.enabled() or NativeSSCompare.bond_on():
                burden = trial.ss_burden_obs
                assert burden["year"] == year
                ss_revision_total = {k:burden["revision_total_"+k] for k in NativeSSBurden.SCHEMES if "revision_total_"+k in burden}
                ss_burden_rows.append(dict(burden, employer_firm_borne=float(trial.I.loc[year,"ss_firm_emp"]) if "ss_firm_emp" in trial.I.columns else 0.0,
                                           patient_charge_total=trial.patient_claim))
            if ss_quote is not None:
                ss_addon = dict(ss_quote["addon"])
                ss_finance_rows.append(dict(year=year,premium_addon_MED=ss_addon.get("MED",0.),premium_addon_LTC=ss_addon.get("LTC",0.),
                    ledger_cash_share=trial.cash_share,ledger_market_share=trial.mk_share,**trial.ss_link_row))
            if red_quote is not None:
                paid_red = math.fsum(getattr(trial,"surplus_paid",{}).values())
                assert abs(paid_red-red_quote["redemption"]) <= TOL
                surplus_rows.append(dict(red_quote,paid=paid_red,policy=policy,
                    debt_close_general=fiscal["CENTRAL"]["debt_close"]+fiscal["LOCAL"]["debt_close"],
                    ledger_bond_liability=trial.led.L["GOV"]["BOND"],deposit_close=trial.cash_state["dep"]["GOV"],
                    interest_paid=fiscal["CENTRAL"]["interest_paid"]+fiscal["LOCAL"]["interest_paid"]))
            if pen_quote is not None:
                pension_drawn_total = pen_quote["drawn_cumulative"]
                pension_draw_rows.append(pen_quote)
            if NativeDebtRoll.enabled():
                if not market_mode:
                    raise ValueError("debt roll needs the government market route")
                new_issue = {"FIN":trace["fin_actual"]+trace.get("ins_actual",0.),"HH":trace["hh_actual"],"NFC":trace["nfc_actual"]}
                r_rows, r_entries = NativeDebtRoll.year_rows(year, trial.led, new_issue, sold,
                    {k: getattr(trial,"f_repay_paid",{}).get(k,0.)+getattr(trial,"surplus_paid",{}).get(k,0.) for k in ("FIN","HH","NFC")},
                    fiscal["CENTRAL"]["interest_paid"]+fiscal["LOCAL"]["interest_paid"],
                    fiscal["CENTRAL"]["debt_close"]+fiscal["LOCAL"]["debt_close"])
                debt_roll_rows.extend(r_rows); debt_roll_entries.extend(r_entries)
            if choice_mode:
                chosen = trial.cash_result["credit_choice"]
                choice_rows.extend(dict(r,year=year) for r in chosen["trace"])
                capacity_rows.append(dict(chosen["meta"],year=year))
            if ext_native:
                assert ext["bank_acquired"] <= shared_bank_limit + TOL
                assert ext["bank_acquired"]+ext["investor_acquired"]<=ext["common_cap"]+TOL
                external_rows.append(dict(ext, bank_shared_quote=shared_bank_limit,
                    domestic_executed=credit_result["executed_total"],
                    domestic_approved=credit_result["approved_total"],
                    fin_domestic_capital=credit_result["cap_capital"],fin_domestic_liquidity=credit_result["cap_liquidity"],
                    bank_leak_encumbrance=credit_session.p["leak"]*ext["bank_close"]))
                if native_liq:
                    asset_rows.append(dict(trial.cash_result["bond_sale"],sale_request=sale_control))
                external_entries.extend(trial.cash_result["external_entries"])
                external_acquisitions.extend(trial.cash_result["external_acquisitions"])
                external_books.extend(dict(item,year=year) for item in trial.cash_state["external_assignments"])
            from spe_agents.ledger import SECTORS
            if cash_enabled and trial.cash_result.get("row_negative_holder"):   # M24aj: judged on the accepted solution only
                raise ValueError(("Limited STOP (accepted value): ROW acquisition made a holder deposit negative",
                                  year, trial.cash_result["row_negative_holder"]))
            assert all(ok for _,ok,_ in trial.led.check())
            assert max(abs(row["NL_"+s]-row["dNW_"+s]) for s in SECTORS)<=TOL
            assert abs(sum(row["NL_"+s] for s in SECTORS))<=TOL
            invest=sum(row[k] for k in ("HH_housing_inv","I_firm","I_gg","I_npish"))/d
            assert abs(trial.Kc-(opening.capital-dep+invest))<=TOL
            if cash_delivery:
                # Recognize the cash-delivery lower bound for current formation.
                # Invoice obligations and all cash/credit postings stay in the FCE.
                invest -= losses["capital_orders"] / d
                trial.Kc -= losses["capital_orders"] / d
                trial.st["C"] -= losses["household_orders"]
                trial.st["gap"] = real*d - expenditure
                trial.st["Yr"] = real
                trial.st["g"] = real / annual[-1]["real_gdp"] - 1.
                if "FIRM_DEMAND" in FEEDBACK:
                    volume_=VolumeMeasure.measure(expenditure,row["HH_market_consumption"],row["import_leak_share"],price_factor,d,bool(IMPORT))[1]
                    trial.st["Yr"] = volume_
                    trial.st["g"] = volume_ / prev_volume - 1.
                    prev_volume = volume_
                row.update(cash_delivery_gdp_expenditure=expenditure,
                           cash_delivery_household_consumption=row["HH_consumption"]-losses["household_orders"],
                           cash_delivery_formation_real=invest,
                           **{"cash_delivery_unpaid_"+key:value for key,value in losses.items()})
            if INVEST_MODE:
                # Invoice amounts are nominal. The existing output-price ledger
                # remains the nominal reference; price conversion closes physical capital.
                nominal_formation = sum(row[k] for k in ("HH_housing_inv","I_firm","I_gg","I_npish")) - losses["capital_orders"]
                invest, trial.Kc, split = realised(nominal_formation, opening.capital, dep, investment_quote)
                row["cash_delivery_formation_real"] = invest
                firm_capex = [v for v in invoices if v["payer"] in ("NFC","FIN") and v["item"].startswith("capex_purchase")]
                firm_cash = math.fsum(v["cash"] for v in firm_capex)
                firm_credit = math.fsum(v["credit"] for v in firm_capex)
                firm_cut = math.fsum(v["identified_unfulfilled"]+v["supply_short"] for v in firm_capex)
                firm_order = row["F_fin_repl"]+row["F_fin_exp"]
                firm_delivery = row["I_firm"] - firm_cut
                firm_real = firm_delivery/investment_quote
                if firm_real > firm_order/investment_quote+TOL:
                    raise ValueError(("firm delivery exceeds cash-constrained order", year, firm_real, firm_order/investment_quote))
                investment_rows.append(dict(year=year, investment_price=investment_quote,
                    price_status="SNA_GFCF_TREND_PROXY", gdp_deflator=d, price_trend=investment_prices.growth,
                    nominal_formation=nominal_formation, realised_formation=invest,
                    gdp_price_conversion=nominal_formation/d, capital_open=opening.capital,
                    capital_close=trial.Kc, depreciation=dep,
                    b12_real_authorized=caprow["ordinary_authorized"],
                    firm_real_wanted_replacement=row["F_repl_wanted"]/investment_quote,
                    firm_real_wanted_expansion=row["F_exp_wanted"]/investment_quote,
                    firm_expected_output=row["F_Yexp_real"], firm_funds_nfc=row["F_fund"],
                    firm_nfc_share=row["D_business_share"], firm_nominal_replacement_order=row["F_fin_repl"],
                    firm_nominal_expansion_order=row["F_fin_exp"], firm_real_financed=firm_order/investment_quote,
                    firm_nominal_after_supply=row["I_firm"], firm_nominal_recognised=firm_delivery,
                    firm_invoices_cash=firm_cash, firm_invoices_credit=firm_credit,
                    firm_nominal_identified_undelivered=firm_cut, firm_real_formation=firm_real,
                    **split))
            if diagnostic.mode:
                nominal_formation = invest * d
                formed, capital_price = diagnostic.formation(year,nominal_formation,d)
                if diagnostic.investment_prices:
                    # Settlement and expenditure GDP retain the native nominal invoice and price.
                    # Only the physical capital obtained per nominal unit is overridden.
                    invest = formed
                    trial.Kc = opening.capital-dep+invest
                    row["cash_delivery_formation_real"] = invest
                diagnostic_rows.append(dict(year=year,mode=diagnostic.mode,
                    investment_nominal=nominal_formation, investment_price=capital_price,
                    native_price=d, investment_real=invest,
                    capital_valuation_difference=invest-nominal_formation/d,
                    local_review_growth=local_review_growth,local_review_reason=local_review_reason,
                    addback=diagnostic.addback))
            if CAPITAL_SCOPE:
                if not INVEST_MODE or diagnostic.mode:
                    raise ValueError("Capital scope requires the native investment-price route")
                invest, scope_row = capital_account(row, invoices, investment_quote,
                    losses["capital_orders"], dep, invest)
                if recon_order and row["I_gg"] > 0:   # the rebuilt stock is added by the schedule's repair, not twice
                    gov_cut = math.fsum(v["identified_unfulfilled"]+v["supply_short"] for v in invoices
                                        if v["payer"]=="GOV" and v["item"].startswith("capex_purchase"))
                    recon_nominal = min(recon_order*(investment_quote if rplan else d)*(delivery["gov_delivery_ratio"] if delivery is not None else 1.), row["I_gg"])*max(0., row["I_gg"]-gov_cut)/row["I_gg"]
                    recon_delivered = min(recon_nominal/investment_quote, invest)
                    invest -= recon_delivered
                recon_extra = None
                if rplan:   # M24aj: private half = its pro-rata share of financed replacement, then of what was actually delivered
                    order_p = row.get("RISK_private_recon_order_nominal", 0.) or 0.
                    financed_p = row["F_fin_repl"] * order_p / row["F_repl_wanted"] if order_p else 0.
                    ordered = row["F_fin_repl"] + row["F_fin_exp"]
                    ratio_p = max(0., firm_delivery) / ordered if ordered > 0 else 0.
                    delivered_p = min(financed_p * ratio_p / investment_quote, invest)
                    invest -= delivered_p
                    planned = recon_order + recon_private
                    fraction = (recon_delivered + delivered_p) / planned if planned > 0 else 1.
                    if fraction > 1. + 1e-6:
                        raise ValueError(("reconstruction delivery exceeds plan", year, fraction))
                    fraction = min(1., fraction) if fraction < 1. - 1e-9 else 1.
                    caprow["repair"] = recovery.settle(rplan, fraction)
                    recon_extra = dict(recon_mode="FUNDED", recovery_backlog_open=rplan["backlog_open"],
                        recovery_planned_repair=rplan["planned_repair"], recovery_actual_repair=caprow["repair"],
                        recovery_unexecuted_repair=rplan["planned_repair"]-caprow["repair"],
                        recovery_backlog_close=recovery.backlog(), funded_fraction=fraction,
                        public_recon_funded_plan_real=recon_order, private_recon_funded_plan_real=recon_private,
                        private_recon_order_nominal=order_p, private_recon_financed_nominal=financed_p,
                        private_recon_delivered_real=delivered_p, capital_price=investment_quote)
                trial.Kc = opening.capital - dep + invest - caprow["damage"] + caprow["repair"]
                row.update(scope_row, capital_scope_opening_reference=Growth.INITIAL_CAPITAL,
                    capital_scope_depreciation_rate=Growth.DEPRECIATION, capital_price=investment_quote,
                    capital_import_share=trial.m_ratio,
                    capital_unrealised_hh_consumption=row["RAT_unrealised_C_hh"],
                    capital_unrealised_hh_investment=row["RAT_unrealised_I_hh"],
                    capital_unrealised_firm_investment=row["RAT_unrealised_I_firm"])
            # Allocation is already completed. Close native stock once at the realized order amount.
            caprow["agent_realized"]=invest
            native_trace=dict(native_core_deflator=d,wage_bill=comp,
                              employer_contribution=n["b5_employer_contribution"])
            wedge_done=wedge_share*(row["HH_market_consumption"]-(losses["household_orders"] if cash_delivery else 0.0)) if wedge_share else 0.0
            real_volume=real-wedge_done/d
            desired_volume=latent/d-(wedge_done+wedge_share*row["RAT_unrealised_C_hh"])/d if wedge_share else latent/d
            if os.getenv("SPE_STRUCT_ALLOC"):
                struct_done=float(trial.I.loc[year,"struct_cut"])
                desired_volume+=(1.0-trial.m_ratio)*struct_done/d
                row.update(STRUCT_gov_fill=float(trial.I.loc[year,"struct_fill"]), STRUCT_gov_unexecuted=struct_done)
            if investment_signal is not None:
                row.update(research_realized_volume=real_volume, research_desired_volume=desired_volume)
            if pw:
                pw_row = dict(pw)
                pw_row["PW_prod"] = real_volume/580./(caprow["labor"]/labor0)
                row.update(pw_row)
            if grow_sigma:
                row.update(GROW_relative_price=grow_rel, GROW_import_share=trial.m_ratio)
            if os.getenv("SPE_XD_WORLD") or os.getenv("SPE_FX_PPP") or os.getenv("SPE_FX_BOP") or os.getenv("SPE_PUBCAP"):
                import ExternalGov as EG
                row.update(EG.row(year))
            row.update(ws_trace); row.update(pc_trace or {}); row.update(cap_trace); row.update(align_apc_trace); row.update(align_import_trace)
            opening.close(caprow,(),max(real_volume,desired_volume),real_volume,native_trace)
            row.update(native_trace)
            if NativeRisk.settings()["case"]:
                risk_rows.append(NativeRisk.ledger_row(opts,year,caprow,recon_order,recon_delivered,(investment_quote if rplan else d),
                    trial.cash_state["dep"].get("FIN") if cash_enabled else None,
                    trial.cash_result.get("row_fin_withheld") if cash_enabled else None, recon_extra if rplan else None))
            assert abs(opening.capital-trial.Kc)<=TOL, (year,opening.capital,trial.Kc,caprow)
            firm_emp = float(trial.I.loc[year,"ss_firm_emp"]) if "ss_firm_emp" in trial.I.columns else 0.0   # M24u labour cost
            pp.close(ps,real_volume,desired_volume,cap,real_volume,dict(wage_bill=comp+firm_emp-n["b5_employer_contribution"],
                     employer_contribution=n["b5_employer_contribution"],wage_bill_before_gap=comp+firm_emp,effective_labor=labor))
            if os.getenv("SPE_CR_RISK") == "ON":
                import expbank
                expbank.record_return(year, row.get("os_nfc"), opening.capital)
            annual.append(dict(**row,real_gdp=real,capital_open=prod.capital,capital_close=opening.capital,
                               capacity=cap,formation_real=invest,depreciation_real=dep,labor=labor,
                               capacity_effective_labor=caprow["labor"],
                               capacity_labor_index=caprow["labor_index"],
                               capacity_technology=caprow["technology"],
                               capacity_disruption=caprow["disruption"],
                               desired_real=latent/d,nominal_tax=gg["tax"],contributions=contribution,
                               gg_pb=gg["pb"],gg_debt=gg["debt_close"],ss_uncovered=fiscal["SOCIAL_SECURITY"]["uncovered_need"],
                               interpretation="M21_NATIVE_STAGE_AGENT_ON",
                               **(dict(supply_wedge=wedge_done,real_volume=real_volume,desired_volume=desired_volume) if supply_basis() else {}),
                               **(dict(labor_sens_extra=labor_extra) if os.getenv("SPE_LABOR_SENS","") else {})))
            fiscal_out.extend(dict(r,year=year,scope=s) for s,r in fiscal.items())
            if finance_mode:
                interest_rows.extend((year,*r) for r in trial.interest_claims)
            if upstream:
                from Government import PRIMARY
                source_rows.extend(dict(year=year,scope=scope,**{k:values[k] for k in PRIMARY},
                                        transfer_in_balanced=values["transfer_in"]*ratio)
                                   for scope,values in rules.items())
                bridge_rows.append(dict(year=year, **gov, accrual_outlays=gov["external_budget"],
                                        subsidies=p["gdp_subs"]/state.gdpO*real*d,
                                        unknown=gov["external_budget"]-gov["gross_capital"]
                                        -gov["producer_operations"]-p["gdp_subs"]/state.gdpO*real*d,
                                        unknown_revenue=gg["primary_revenue"]-gg["tax"]-contribution))
            if cash_enabled:
                assert cash_rows[-1]["year"] + 1 == year
                cash_rows.append(trial.cash_result["annual"])
                if SETTLE is not None:
                    SETTLE.accept(year,trial.cash_result,trial.cash_state["arrears"])
                if loss_mode:
                    from NativeLoss import claims_roll
                    trial.cash_result["Claim_Roll"] = claims_roll(year,state.cash_state,trial.cash_state,trial.cash_result,loss_mode)
                    if native_credit:
                        from NativeLoss import loan_roll
                        trial.cash_result["Claim_Roll"] += loan_roll(year,trial.led,previous_credit,credit_session.s,approved,loss_mode)
                public_ss_annual.extend(trial.cash_result.get("public_ss_annual",[]))
                public_ss_bilateral.extend(trial.cash_result.get("public_ss_bilateral",[]))
                for key in cash_tables:
                    cash_tables[key].extend(trial.cash_result[key])
            if government_funds:
                government_funds.accept(year,state.cash_state,trial,fiscal,rules,ratio)
            if opening_audit:
                opening_audit.accept(year,trial.led,trial.cash_result)
            capture_financial_movements(trial.led)
            if policy!="OFF":
                n3_state=next_n3
                income_history[year]=row["HH_cash_resource"]/(d*price_factor if "N3_INCOME" in FEEDBACK else d)
                vat=trial_values["vat"]
                fbt_row=trial_values["cbt"] or trial_values["fbt"]
                if copay_exempt:
                    copay_share_prev=next(r["base"] for r in fbt_row["rows"] if r["cls"]=="MEDCOPAY")/trial_values["gross"]
                cash_tax=[r for r in tax_sources(year,trial.cash_result) if r["source"] in ("consumption_tax","import_consumption_tax")]
                policy_rows.append(dict(year=year,policy=policy,rate_standard=rates[0],rate_food=rates[1],
                    n3_planned=tp.rate_n3_planned(year) if policy=="N3" else None,
                    n3_reason=reason,n3_prior_growth=growth,n3_queue=repr(n3_state["queue"]),
                    price_factor=price_factor,identified_vat=vat["total"] if fbt_row is None else vat["total"]-fbt_row["removed"]+fbt_row["new_net"],remainder_held=float(held.loc[year]),
                    medical_domestic_cash_base=trial_values["medical_gross"],
                    medical_output_vat=trial_values["medical_detail"]["sales_tax"],
                    medical_input_credit=trial_values["medical_detail"]["credit"],
                    medical_credit_net_payable=trial_values["medical_vat"]-(trial_values["care_output"]-trial_values["care_credit"]),
                    care_inkind_base=trial_values["care_gross"],care_output_vat=trial_values["care_output"],care_input_credit=trial_values["care_credit"],
                    medical_embedded_tax=trial_values["medical_detail"]["embedded"],
                    medical_nondeductible=trial_values["medical_detail"]["nondeductible"],
                    medical_elimination=trial_values["medical_detail"]["elimination"],
                    medical_refund_liability_diagnostic=trial_values["medical_detail"]["refund_liability"],
                    medical_compensation_adjustment=0.,medical_pass_through=0.,
                    cash=sum(r["cash"] for r in cash_tax),unpaid=sum(r["unpaid"] for r in cash_tax),
                    old_cash=sum(r["old_cash"] for r in cash_tax)))
                if FBI is not None:
                    for _r in fbt_row["rows"]:
                        _v=FBI.t[_r["cls"]]
                        fbi_rows.append(dict(year=year,policy=policy,category=_r["cls"],status=_v["status"],share=_v["share"],
                            period=_v["period"],numerator_source=_v["num_source"],denominator_source=_v["den_source"],
                            carved_base=_r["base"],output_tax_before_input_credit=_r["output_tax"],
                            sq_tax_moved_to_held=fbt_row["moved"],scope=_v["scope"],gross=trial_values["gross"],
                            uncarved_tax=vat["total"],removed_tax=fbt_row["removed"],static_adjust=fbt_row["adjust"]))
                if IMPORT_AUDIT:
                    r_,l_=ImportTax.records(year,policy,price_factor,food_share,row["HH_market_consumption"],row["import_leak_share"],trial.cash_result["ledger"])
                    import_rows.append(r_); import_lines.extend(l_)
                if VOLUME:
                    volume_rows.append(VolumeMeasure.row(year,policy,HouseholdPrice.rule() or "REAL_QUANTITY",price_factor,d,row))
                if PRICE:
                    price_rows.append(HouseholdPrice.row(year,policy,price_factor,trial_values["gross"],d,row))
                if AUDIT:
                    audit_rows.append(TaxAudit.row(year,policy,rates,price_factor,float(held.loc[year]),trial_values,cash_tax,CBI,FBI))
                if CBI is not None:
                    _acc=math.fsum(r["accrued"] for r in cash_tax); _csh=policy_rows[-1]["cash"]
                    for _r in fbt_row["rows"]:
                        cbi_rows.append(dict(year=year,policy=policy,mode=CBI.mode,cls=_r["cls"],status=CBI.t[_r["cls"]]["status"] if _r["cls"] in CBI.t else "MODEL_FLOW",
                            share=CBI.t[_r["cls"]]["share"] if _r["cls"] in CBI.t else _r["base"]/trial_values["gross"],gross=trial_values["gross"],base=_r["base"],removed_tax=_r["removed"],
                            moved_to_remainder=_r["moved"],output_tax=_r["output_tax"],input_credit=_r["input_credit"],net_payable=_r["net"],
                            uncarved_tax=vat["total"],remainder_held=float(held.loc[year]),adjust_total=fbt_row["adjust"],
                            medical_net=trial_values["medical_vat"],consumption_tax_accrued=_acc,consumption_tax_cash=_csh,price_factor=price_factor))
                if REB is not None and REB.active:
                    f_cash=policy_rows[-1]["cash"]
                    if REB.basis=="SQ_CONS":
                        f_acc=vat["total"]+float(held.loc[year])+trial_values["base_adjust"]+max(0.,trial_values["medical_vat"])
                        sq_acc=tp.vat_year("SQ",year,bases(trial_values["gross"]))["total"]+float(held.loc[year])
                        if CBI is not None and CBI.mode=="TRUE":
                            sq_acc-=math.fsum(tp.vat_in_gross(r["base"],tp.rate_sq(year,tp.STD)) for r in fbt_row["rows"])
                        ratio_cash=f_cash/f_acc if f_acc>0 else 0.
                        REB.record(year,f_cash,sq_acc*ratio_cash)
                    elif REB.basis=="TAX4_REF":
                        t4=sum(r["cash"] for r in tax_sources(year,trial.cash_result) if r["source"] in NativeRebate.TAX4)
                        REB.record(year,t4,REB.ref[year])
                    elif REB.basis=="BROAD_DIRECT":
                        # M24e: separated classes that F broadens join the direct pool net of credit, cash-collected share only
                        _new=0.
                        if CBI is not None and CBI.broaden:
                            _acc=math.fsum(r["accrued"] for r in cash_tax)
                            _new=max(0.,fbt_row["new_net"])*(min(1.,f_cash/_acc) if _acc>0 else 0.)
                        REB.record(year,max(0.,trial_values["medical_vat"])+_new,0.)
                    else:
                        REB.record(year,0.,0.)
                    if REB.alloc and REB.rows and REB.rows[-1]["year"]==year:   # M24ak: actual cash on the accepted solution
                        KEY_R = "ART:f_rebate_cash_benefit"   # name of the adapter transaction in the ledger
                        REB.rows[-1].update(
                            rebate_cash_paid=math.fsum(x[5] for x in trial.cash_result["ledger"] if x[0]==year and x[3]==KEY_R),
                            rebate_old_arrears_paid=math.fsum(x[5] for x in trial.cash_result.get("repayments",()) if x[0]==year and x[3]==KEY_R),
                            rebate_arrears_close=math.fsum(x["out"] for x in trial.cash_state["arrears"] if x["item"]==KEY_R))
            if native_credit and bank_income_audit:
                import Research_Recovery as RR
                written = RR.year_end(year, trial, credit_session, bank_income_audit, research_equity_demand=(hh_asset_rows[-1].get("equity_demand", 0.) if hh_asset_rows and hh_asset_rows[-1].get("year") == year else 0.), others=
                                      (reproduction_audit, underwriting_audit if underwriting_audit and hasattr(underwriting_audit, "book") else None))
                credit_rows[-1]["research_writeoff_nfc"] = written
                credit_rows[-1]["research_bank_issue"] = getattr(credit_session, "research_bank_issue", 0.)
                if credit_rows[-1]["research_bank_issue"] and hh_asset_rows:   # the household deposit book carries the subscription
                    hh_asset_rows[-1]["research_bank_share_purchase"] = credit_rows[-1]["research_bank_issue"]
                    hh_asset_rows[-1]["deposit_close"] -= credit_rows[-1]["research_bank_issue"]
                credit_rows[-1]["research_hh_bank_shares"] = trial.cash_state.get("research_hh_bank_shares", 0.)
            state,prod,price,fin,medical=trial,opening,pp,fiscal,next_medical
        if diagnostic.mode:
            pd.DataFrame(diagnostic_rows).to_csv(eq/"Transmission_Diagnostic.csv",index=False)
        if policy!="OFF":
            pd.DataFrame(policy_rows).to_csv(eq/"Policy_Tax.csv",index=False)
            if risk_rows:
                pd.DataFrame(risk_rows).to_csv(eq/"Risk_Events.csv",index=False)
        if CBI is not None:
            pd.DataFrame(cbi_rows).to_csv(eq/"Common_Base_Annual.csv",index=False)
        if FBI is not None:
            pd.DataFrame(fbi_rows).to_csv(eq/"F_Base_Annual.csv",index=False)
        if SETTLE is not None:
            pd.DataFrame(SETTLE.rows,columns=list(TaxSettlement.COLUMNS)).to_csv(eq/"Tax_Settlement_Annual.csv",index=False)
        if IMPORT_AUDIT:
            pd.DataFrame(import_rows,columns=list(ImportTax.COLUMNS)).to_csv(eq/"Import_Tax_Annual.csv",index=False)
            pd.DataFrame(import_lines).to_csv(eq/"Import_Transactions_Annual.csv",index=False)
        if VOLUME:
            pd.DataFrame(volume_rows,columns=list(VolumeMeasure.COLUMNS)).to_csv(eq/"Volume_Measure_Annual.csv",index=False)
        if PRICE:
            pd.DataFrame(price_rows,columns=list(HouseholdPrice.COLUMNS)).to_csv(eq/"Price_Volume_Annual.csv",index=False)
        if AUDIT:
            pd.DataFrame(audit_rows,columns=list(TaxAudit.COLUMNS)).to_csv(eq/"Tax_Audit_Annual.csv",index=False)
        if REB is not None:
            pd.DataFrame(REB.rows if REB.active else [dict(year=0,basis=REB.basis,status="INERT_NOT_F")]).to_csv(eq/"F_Rebate_Annual.csv",index=False)
            if REB.active and REB.alloc == "DEFER":
                pd.DataFrame(REB.defer_rows).to_csv(eq/"F_Defer_Ledger.csv",index=False)
        if trade_enabled:
            pd.DataFrame(trade_rows).to_csv(eq/"Trade_Invoices.csv",index=False)
            pd.DataFrame(trade_roll).to_csv(eq/"Trade_Credit_Roll.csv",index=False)
            pd.DataFrame(tax_base_rows).to_csv(eq/"Tax_Sources.csv",index=False)
        if os.getenv("SPE_PUBLIC_SS",""):
            pd.DataFrame(public_ss_annual).to_csv(eq/"Public_SS_Annual.csv",index=False)
            pd.DataFrame(public_ss_bilateral).to_csv(eq/"Public_SS_Bilateral.csv",index=False)
        if cash_enabled:
            pd.DataFrame(cash_rows).to_csv(eq/"Cash_Annual.csv",index=False)
            schemas = {
                "ledger": "year payer payee item accrued paid",
                "repayments": "year payer payee item origin_year paid",
                "unpaid_lines": "year payer payee item accrued unpaid",
                "memo_closure_residual": "year account payer payee item amount kind",
                "noncash": "year payer payee item amount",
                "clearing_basis": "year part payer payee item amount",
                "negative_funding": "year sector funding",
                "reserve_drawn": "year scheme amount",
                "principal_sequence": "year opening_deposit other_financing deposit_after_settlement principal_paid closing_deposit",
                "domestic_coupon_basis": "year holder bond_open modeled_debt target matched",
                "external_asset_income_basis": "year payer payee item instrument principal_open diagnostic_yield accrual",
                "holder_equity": "year holder issuer opening addition closing",
                "Bank_Reserve_Entries": "year phase counterparty item signed_proxy_flow evidence",
                "reinvest_equity": "year assets_open liabilities_open asset_addition liability_addition assets_close liabilities_close",
                "trade_offset": "year exporter importer export_invoice import_invoice symmetric_setoff",
                "accounting_journal": "year sector accrual_net transformed_net cash_net repayment_net financing_net noncash_removed closure_memo_net",
            }
            if loss_mode:
                schemas["Claim_Roll"] = ("year debtor holder item origin maturity type category open accrued acquired "
                    "transferred repaid extinguished close overdue valuation_status recoverable provision book_net realised_loss residual")
            if os.getenv("SPE_NATIVE_ROW",""):
                schemas["row_servicing"]="year debtor creditor item origin unpaid_open new_unpaid old_repaid unpaid_close residual"
            if enterprise_mode:
                schemas["enterprise_profit"] = ENTERPRISE_SCHEMA
            for key, values in cash_tables.items():
                pd.DataFrame(values,columns=schemas[key].split()).to_csv(eq/(key+".csv"),index=False)
        if finance_mode:
            pd.DataFrame(interest_rows,columns="year payer payee instrument opening rate modeled matched".split()).to_csv(eq/"Direct_Interest_Basis.csv",index=False)
        if upstream:
            pd.DataFrame(source_rows).to_csv(eq/"Fiscal_Source_Components.csv",index=False)
            pd.DataFrame(bridge_rows).to_csv(eq/"Government_Upstream.csv",index=False)
        pd.DataFrame(medical.rows).to_csv(eq/"Medical_Claims.csv",index=False)
        pd.DataFrame(annual).to_csv(eq/"Kernel_ON_Annual.csv",index=False)
        pd.DataFrame(fiscal_out).to_csv(eq/"Kernel_ON_Fiscal.csv",index=False)
        pd.DataFrame(history).to_csv(eq/"Iterations.csv",index=False)
        pd.DataFrame(state.led.flows,columns=["year","payer","payee","item","amount_nominal_trn"]).to_csv(eq/"Transactions.csv",index=False)
        if cb_mode:
            pd.DataFrame(cb_rows).to_csv(eq/"BOJ_Annual.csv",index=False)
            pd.DataFrame(cb_entries,columns="year channel sector instrument side delta".split()).to_csv(eq/"BOJ_Entries.csv",index=False)
        if pension_mode:
            pd.DataFrame(pension_rows).to_csv(eq/"Insurance_Annual.csv",index=False)
            pd.DataFrame(pension_entries,columns="year sector instrument side delta".split()).to_csv(eq/"Insurance_Entries.csv",index=False)
        if separated:
            pd.DataFrame(sector_rows,columns="year sector instrument asset liability".split()).to_csv(eq/"Sector_Book.csv",index=False)
            pd.DataFrame(coupon_rows,columns="year sector accrued paid".split()).to_csv(eq/"Sector_Coupon.csv",index=False)
        if hh_asset_mode:
            pd.DataFrame(hh_asset_rows).to_csv(eq/"HH_Asset_Annual.csv", index=False)
        if market_mode:
            pd.DataFrame(market_rows).to_csv(eq/"Government_Market.csv",index=False)
            pd.DataFrame(market_entries, columns="year sector instrument side delta".split()).to_csv(eq/"Government_Bond_Entries.csv",index=False)
            pd.DataFrame(market_payments, columns="year payee item actual_paid full_offer_paid direct_paid_difference".split()).to_csv(eq/"Government_Cash_Attribution.csv",index=False)
        if debt_trace:
            pd.DataFrame(debt_trace).to_csv(eq/"Debt_Solver_2041.csv",index=False)
        if corporate_funding_active:
            pd.DataFrame(corporate_funding_rows).to_csv(eq/"Corporate_Funding_Plan.csv", index=False)
        if wc_bridge:
            pd.DataFrame(workingcap_gaps).to_csv(eq/"WorkingCap_Bridge.csv", index=False)
            pd.DataFrame(workingcap_transactions).to_csv(eq/"WorkingCap_Transactions.csv", index=False)
        if ss_memo_ledger is not None:
            pd.DataFrame(ss_memo_ledger.committed()).to_csv(eq/"SS_Unallocated.csv",index=False)
            pd.DataFrame(ss_probes).to_csv(eq/"SS_Trial_2040_2054.csv",index=False)
        if row_capacity_rows:
            pd.DataFrame(row_capacity_rows).to_csv(eq/"ROW_Capacity.csv", index=False)
            pd.DataFrame(row_capacity_lines).to_csv(eq/"ROW_Capacity_Transactions.csv", index=False)
        if row_funding_active:
            pd.DataFrame(funding_rows).to_csv(eq/"ROW_Funding.csv",index=False)
            pd.DataFrame(funding_cohorts,columns=("year","origin","holder","currency","maturity",
                "opening","issue","coupon_accrued","coupon_arrears_open","coupon_paid","coupon_arrears_close",
                "principal_due","principal_paid","principal_overdue","closing","valuation")).to_csv(eq/"ROW_Bonds.csv",index=False)
            pd.DataFrame(funding_claims,columns=("year","vintage","debtor","seller","amount","mode")).to_csv(
                eq/"ROW_Export_Conversions.csv",index=False)
        if external_finance_observe:
            pd.DataFrame(external_finance_annual).to_csv(eq/"External_Finance_Annual.csv", index=False)
            pd.DataFrame(external_finance_journal).to_csv(eq/"External_Finance_Journal.csv", index=False)
        if timing_audit:
            pd.DataFrame(timing_audit.rows).to_csv(eq/"Intraperiod_Accepted.csv",index=False)
            pd.DataFrame(timing_audit.sources).to_csv(eq/"Intraperiod_NFC_Cash.csv",index=False)
        if eq_probe:
            pd.DataFrame(eq_probe).to_csv(eq/"Equilibrium_Probe_2041.csv",index=False)
        if reproduction_audit:
            if bank_income_audit:
                pd.DataFrame(bank_income_audit.claims).to_csv(eq/"Bank_Interest_Invoices.csv",index=False)
                pd.DataFrame(bank_income_audit.years).to_csv(eq/"Bank_Income_Annual.csv",index=False)
                if os.getenv("SPE_RESEARCH_DIV_RULE"):
                    import Enterprise
                    pd.DataFrame(list(Enterprise.RULE_LOG.values())).to_csv(eq/"Research_Div_Rule.csv",index=False)
            pd.DataFrame(reproduction_audit.rows).to_csv(eq/"Financial_Reproduction.csv",index=False)
        if underwriting_audit:
            pd.DataFrame(underwriting_audit.candidate_rows).to_csv(eq/"Underwriting_Candidates.csv",index=False)
            pd.DataFrame(underwriting_audit.market_rows).to_csv(eq/"Underwriting_Accepted.csv",index=False)
        if choice_mode:
            pd.DataFrame(choice_rows).to_csv(eq/"Credit_Choice.csv",index=False)
            pd.DataFrame(capacity_rows).to_csv(eq/"Capacity_Choice.csv",index=False)
        if debt_roll_rows:
            pd.DataFrame(debt_roll_rows).to_csv(eq/"Debt_Roll_Annual.csv",index=False)
            pd.DataFrame(debt_roll_entries,columns="year kind holder sector instrument side delta".split()).to_csv(eq/"Debt_Roll_Entries.csv",index=False)
        if ss_cmp_rows:
            pd.DataFrame(ss_cmp_rows).to_csv(eq/"SS_Compare_Annual.csv",index=False)
        if ss_burden_rows:
            pd.DataFrame(ss_burden_rows).to_csv(eq/"SS_Burden_Annual.csv",index=False)
        if delivery_rows:
            pd.DataFrame(delivery_rows).to_csv(eq/"Gov_Delivery_Annual.csv",index=False)
        if dividend_rows:
            pd.DataFrame(dividend_rows).to_csv(
                eq/("Dividend_Rule_Annual.csv" if "div_declared" in dividend_rows[0] else "Dividend_Cap_Annual.csv"),index=False)
        if ss_policy_rows:
            pd.DataFrame(ss_policy_rows).to_csv(eq/"SS_Policy_Annual.csv",index=False)
        if ss_basis_rows:
            pd.DataFrame(ss_basis_rows).to_csv(eq/"SS_Basis_Annual.csv",index=False)
        if ss_finance_rows:
            pd.DataFrame(ss_finance_rows).to_csv(eq/"SS_Finance_Annual.csv",index=False)
        if pension_draw_rows:
            pd.DataFrame(pension_draw_rows).to_csv(eq/"Pension_Draw_Annual.csv",index=False)
        if surplus_rows:
            pd.DataFrame(surplus_rows).to_csv(eq/"Surplus_Redemption_Annual.csv",index=False)
        if native_liq:
            pd.DataFrame(asset_rows).to_csv(eq/"Bond_Sales.csv",index=False)
        if ext_native:
            for name, table in (("External_Annual",external_rows),("External_Entries",external_entries),
                                ("External_Acquisitions",external_acquisitions),("External_Books",external_books)):
                pd.DataFrame(table).to_csv(eq/(name+".csv"),index=False)
        if native_credit:
            pd.DataFrame(credit_rows).to_csv(eq/"Credit_Annual.csv",index=False)
            if cohort_rows:
                pd.DataFrame(cohort_rows).to_csv(eq/"Credit_Cohorts.csv",index=False)
        pd.DataFrame(financial_movements, columns="year sector loan_draw loan_repay bond_issue nonfin_bond_purchase".split()).to_csv(
            eq/"Financial_Movements.csv", index=False)
        pd.DataFrame(state.led.snapshots,columns=["year","sector","instrument","open_asset","open_liability",
                     "close_asset","close_liability","flow","revaluation"]).to_csv(eq/"Balance_Sheets.csv",index=False)
        if personal_mode:
            pd.DataFrame(personal_rows).to_csv(eq/"Personal_Tax.csv",index=False)
            pd.DataFrame(personal_sources).to_csv(eq/"Personal_Income.csv",index=False)
        if anchor_formation:
            pd.DataFrame(anchor_formation.rows).to_csv(eq/"Anchor_Formation.csv",index=False)
        if opening_audit:
            for name, records in (("Opening_BS_Native",opening_audit.snapshots),
                                  ("Opening_Counterpart_Checks",opening_audit.checks),
                                  ("UNID_Native_Annual",opening_audit.unid),
                                  ("UNID_Native_2026_Events",opening_audit.events)):
                pd.DataFrame(records).to_csv(eq/(name+".csv"),index=False)
        if government_funds:
            pd.DataFrame(government_funds.scope_rows).to_csv(eq/"Native_Government_Scopes.csv",index=False)
            pd.DataFrame(government_funds.cash_rows).to_csv(eq/"Native_Government_Cash.csv",index=False)
        if INVEST_MODE:
            pd.DataFrame(investment_rows).to_csv(eq/"Investment_Price_Annual.csv",index=False)
        if CORP_MODE:
            pd.DataFrame(corp_rows).to_csv(eq/"Corporate_Tax_Diagnostic.csv",index=False)
        pd.DataFrame(state.unpaid,columns=["year","debtor","creditor","item","accrued","unpaid"]).to_csv(eq/"Bilateral_Arrears.csv",index=False)
        pd.DataFrame(state.funding,columns=["year","sector","pre_operating_deficit"]).to_csv(eq/"Finance_Gaps.csv",index=False)
        if state.led.shortfalls:
            pd.DataFrame(state.led.shortfalls,columns=["year","sector","type","amount"]).to_csv(eq/"Unfunded.csv",index=False)
        print("Committed",len(annual),"years; trial rows",len(history),f"elapsed={monotonic()-start:.3f}s",flush=True)
        if len(annual)!=a.through-2025:
            raise SystemExit(2)
