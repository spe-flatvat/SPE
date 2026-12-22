from Intraperiod import Timing, receipt_class

assert receipt_class("GOV","gov_supplies_via_producer_aggregate")=="GOVERNMENT_SUPPLIES"
assert receipt_class("ROW","exports")=="EXPORT"
assert receipt_class("ROW","income_unclassified")=="UNIDENTIFIED_OR_OTHER"
assert receipt_class("HH","capex_purchase")=="INVESTMENT"
assert receipt_class("HH","patient_charge_within_consumption")=="CONSUMPTION"
credit=dict(reserves_open_proxy=10.,deposits_open=100.,liq_min_parameter=.1,leakage_parameter=.05,
            proxy_at_screen=14.,deposits_at_screen=100.,principal_nfc=9.,opening_due_nfc=2.,
            repayment_funds_nfc=11.,scheduled_nfc=7.,arrears_nfc_close=0.,proxy_encumbered=1.,
            signed_liquidity_at_screen=3.,cap_liquidity=20.,reserves_close=10.,deposits_close=100.,
            demand_nfc=5.,approved_nfc=5.,executed_nfc=5.)
state=dict(dep=dict(NFC=10.))
ledger=dict(ledger=[(2041,"GOV","NFC","gov_supplies_via_producer_aggregate",10.,8.),
                    (2041,"NFC","HH","wage",4.,4.)])
a=Timing()
a.accept(2040,credit,{},dict(ledger=[]),state,state)
a.accept(2041,credit,{},ledger,state,state)
r=a.rows[-1]
assert r["nfc_invoice_receipts"]==8. and r["nfc_invoice_disbursements"]==4.
assert r["opening_capacity_shadow"]==0. and r["expected_operating_cash"] is None
assert len(a.sources)==2
for year,c in ((2041,credit),(2042,dict(credit,principal_nfc=10.))):
    try:
        a.accept(year,c,{},ledger,state,state)
    except ValueError:
        assert len(a.rows)==2
    else:
        raise AssertionError("duplicate year or payment beyond due was accepted")
print("PASS classification, cash amounts, shadow, unknown expectations, duplicate and principal boundaries")
