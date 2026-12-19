"""Independent compensation cash and owner-occupation boundary checks."""
import sys
from pathlib import Path

stage, claude, stats = map(Path,sys.argv[1:])
sys.path[:0]=[str(stage.resolve()),str((claude/"Code").resolve())]
from IncomeProduction import observed_cells, payroll_split
from fce_api import settle_year

wage, actual, imputed = payroll_split(10,100,12,3)
assert abs(wage+actual+imputed-10)<1e-12
state=dict(dep={"GOV":4.0,"HH":0.0,"SS":0.0},arrears=[],ext=0.,reserve={})
claims=[("GOV","HH","government_cash_wage",wage),("GOV","SS","employer_contribution",actual),
        ("GOV","HH","government_imputed_compensation",imputed)]
end,result=settle_year(state,2027,claims,{},dict(noncash=True,repay=True),
                       noncash_items=("government_imputed_compensation",))
assert abs(end["dep"]["HH"] - 4*wage/(wage+actual))<1e-10
assert abs(result["annual"]["new_unpaid"]-(wage+actual-4))<1e-10
assert len(result["noncash"])==1 and result["noncash"][0][-1]==imputed
end2,result2=settle_year(end,2028,[],{"GOV":10.},dict(repay=True))
assert abs(result2["annual"]["repaid"]-result["annual"]["new_unpaid"])<1e-10
assert end2["arrears"]==[]
cal=observed_cells(stats)
assert 0<cal["owner_os_share"]<1 and 0<cal["owner_cfc_share"]<1
assert abs(cal["owner_service_ratio"]*642.4147-58.4627)<1e-9
# Own-account rent has no payable: recognized service and owner surplus
# enter separate noncash series. Only the market remainder is a cash claim.
gross_consumption=100.
for rent in (0.,58.4627):
    market=gross_consumption-rent
    end,result=settle_year(dict(dep={"HH":100.,"NFC":0.},arrears=[]),2027,
        [("HH","NFC","consumption_incl_vat",market)],{})
    assert abs(result["annual"]["cash_in_NFC"]+rent-gross_consumption)<1e-10
    assert result["annual"]["cash_in_NFC"]==market
print("PASS payroll conservation and proportional cash payment; unpaid, later repayment, imputation exclusion, owner-occupation split")
