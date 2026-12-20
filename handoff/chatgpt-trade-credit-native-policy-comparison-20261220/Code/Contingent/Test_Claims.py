from NativeTrade import commit_contingent_orders, settle

key=("HH","NFC","capex_purchase")
orders=[(2027,*key,20.,12.),(2027,"GOV","NFC","capex_purchase",20.,12.)]
_, _, _, invoices, _=settle(orders,[],{}, {key:730.},2)
closing={"dep":{"HH":10.},"arrears":[
    dict(year=2026,payer="HH",payee="NFC",item="capex_purchase",out=2.),
    dict(year=2027,payer="HH",payee="NFC",item="capex_purchase",out=8.),
    dict(year=2027,payer="GOV",payee="NFC",item="capex_purchase",out=8.)]}
result={"unpaid_lines":[(2027,*key,20.,8.),(2027,"GOV","NFC","capex_purchase",20.,8.)],
    "annual":dict(new_unpaid=16.,payables_close=18.,unpaid_HH=8.,unpaid_GOV=8.)}
commit_contingent_orders(2027,closing,result,invoices)
assert [x["out"] for x in closing["arrears"]]==[2.,4.,8.]
assert closing["dep"]=={"HH":10.}
assert result["annual"]["payables_close"]==14.
assert result["annual"]["new_unpaid"]==12.
assert result["unpaid_lines"]==[(2027,*key,16.,4.),(2027,"GOV","NFC","capex_purchase",20.,8.)]
print("New contingent-order gating, old legal debt, public unknown and cash preservation PASS")
