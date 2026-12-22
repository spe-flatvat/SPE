from ContractPriority import reserve
x=reserve(year=2031, cohorts=[(2030,50.,0.)],term=5,pre_principal=4.,
          ledger=[(2031,"NFC","ROW","capex_purchase_import_content",10.,3.),
                  (2031,"HH","NFC","capex_purchase",100.,20.),
                  (2031,"NFC","NFC","capex_purchase",40.,40.),
                  (2031,"NFC","ROW","imports",30.,8.)],planned=12.)
assert x["principal"]==7. and x["arrears"]==3. and x["investment"]==0.
assert x["paid_nfc_capital_cash"]==3.
print("PASS scheduled principal, financed cash priority, unrelated receipts and own-account exclusion")
