"""Derive reproducible timing evidence from the fixed native model outputs."""
import sys
from pathlib import Path

import pandas as pd

fixed, out = map(Path,sys.argv[1:])
a = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip")
assert len(a)==3000 and a.groupby("series").size().eq(30).all()
families = ["SQ","F","N3","N3_BOTH"]
fields = {"debt_nfc_deposit_open":"opening_nfc_deposit",
          "debt_nfc_loan_open":"opening_nfc_loan",
          "debt_inc_principal_open":"opening_incremental_loan","debt_inc_due_current":"current_installment",
          "debt_inc_due_old":"old_overdue_due","debt_inc_due_total":"principal_total_due",
          "debt_bank_reserves_open_proxy":"opening_reserve_proxy","debt_bank_deposits_open":"opening_bank_deposits",
          "debt_bank_reserves_screen_proxy":"screen_reserve_proxy","debt_bank_deposits_screen":"screen_bank_deposits",
          "debt_bank_encumbrance":"screen_encumbrance","debt_bank_free_liquidity_signed":"signed_liquidity_at_screen",
          "debt_inc_funds_r2":"repayment_funds","debt_operating_cash_raw":"operating_cash_model",
          "debt_inc_principal_paid":"principal_paid","debt_inc_unpaid_close":"closing_overdue",
          "debt_credit_request":"credit_requested","debt_credit_approval":"credit_approved",
          "debt_credit_draw":"credit_executed","debt_nfc_deposit_close":"closing_nfc_deposit",
          "debt_nfc_loan_close":"closing_nfc_loan","debt_market_bond_settled":"market_placement",
          "capital_firm_replacement_real":"replacement_real","capital_firm_expansion_real":"expansion_real",
          "capital_unrealised_firm_investment":"unrealised_firm_investment",
          "real_gdp":"real_gdp","capacity":"capacity","HH_disposable":"hh_income",
          "hh_consumption_nominal":"hh_consumption","gg_pb":"pb","gg_debt":"gg_debt",
          "fiscal_uncovered_need":"fiscal_uncovered"}
valid = ["CAP_ON1_"+f+"_ANCHOR" for f in families]
q = a[a.series.isin(valid)&a.year.between(2039,2043)][["series","year",*fields]].rename(columns=fields).copy()
assert len(q)==20,q.series.unique()
q["liquidity_model_coefficient"] = .13159428651214328
q["marginal_bank_liquidity_cost"] = q.liquidity_model_coefficient+.05
q["opening_free_liquidity"] = q.opening_reserve_proxy-q.liquidity_model_coefficient*q.opening_bank_deposits
q["opening_shadow_cap"] = q.opening_free_liquidity.clip(lower=0)/q.marginal_bank_liquidity_cost
q["same_year_reserve_delta"] = q.screen_reserve_proxy-q.opening_reserve_proxy
q["same_year_deposit_delta"] = q.screen_bank_deposits-q.opening_bank_deposits
q["flow_difference_before_encumbrance"] = q.same_year_reserve_delta-q.same_year_deposit_delta*q.liquidity_model_coefficient
q["expected_operating_cash"] = None
q["ex_ante_investment_plan"] = None
q["source"] = "FIXED_NATIVE_ACCEPTED"
q.to_csv(out/"Fixed_Information_Sets.csv",index=False)

cases = pd.read_csv(fixed/"Cases_2041.csv",float_precision="round_trip").set_index("case")
branches = cases.loc[["BOTH_BASE","BOTH_SEED08","BOTH_SEED09"]].reset_index()
branches["opening_information_basis"] = "COMMON_2040_CLOSE"
branches["expectations_identified"] = False
branches["status_of_timing"] = "FIXED_LIVE_SIMULTANEOUS"
branches.to_csv(out/"Fixed_Representative_Branches.csv",index=False)

checks=[]
def verify(name,x,allow=1e-8):
    x=x.abs()
    checks.append(dict(check=name,max_residual=x.max(),tolerance=allow,
                       passed=bool(len(x) and x.notna().all() and x.le(allow).all())))
verify("fixed due legacy installment plus old overdue",q.principal_total_due-q.current_installment-q.old_overdue_due)
verify("fixed bank screen reconstruction",q.signed_liquidity_at_screen-
       q.opening_free_liquidity-q.flow_difference_before_encumbrance+q.screen_encumbrance)
verify("fixed branches native residual",branches.max_residual)
verify("fixed branches never pay more than due",(branches.principal-branches.due).clip(lower=0))
verify("fixed branches never pay more than available funds",(branches.principal-branches.repayment_funds).clip(lower=0))
c=pd.DataFrame(checks)
c.to_csv(out/"Fixed_Evidence_Checks.csv",index=False)
print(c.to_string(index=False))
assert c.passed.all()
