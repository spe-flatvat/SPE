from NativeTrade import settle

purchase = [(2027,"HH","NFC","capex_purchase",20.,12.),
            (2027,"HH","NFC","capex_purchase",15.,10.),
            (2027,"GOV","NFC","capex_purchase",20.,12.)]
key = ("HH","NFC","capex_purchase")
stocks, orders, loss, invoices, roll = settle(purchase,[],{}, {key:730.},2)
assert sum(r["credit"] for r in invoices)==4.
assert invoices[-1]["unidentified_deferral"]==8.
assert loss["capital_orders"]==17.
assert stocks[(2027,*key)]==4.
assert len({r["invoice_id"] for r in invoices})==3
# Retry from the same opening state must produce the same trial state.
assert settle(purchase,[],{}, {key:730.},2)==(stocks,orders,loss,invoices,roll)
after, _, _, _, old = settle([],[(2028,*key,2027,3.)],stocks,orders,2)
assert after[(2027,*key)]==1.
assert stocks[(2027,*key)]==4.
assert old[0]["receivable_close"]==old[0]["payable_close"]==1.
assert old[0]["gdp_from_old_cash"]==0.
print("shared cap, public terms, independent trials, old debt and bilateral balance PASS")
