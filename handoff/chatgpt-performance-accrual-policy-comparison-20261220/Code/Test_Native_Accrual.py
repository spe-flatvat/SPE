"""Tests at the native trade adapter boundary using stipulated invoices."""
from types import SimpleNamespace

from NativeTrade import commit_contingent_orders, post_accrual, settle, tax_sources


def main():
    year = 2027
    legs = [
        (year,"HH","NFC","consumption_incl_vat",4.,1.),
        (year,"FIN","NFC","capex_purchase",5.,1.),
        (year,"NPISH","NFC","consumption",3.,1.),
        (year,"GOV","NFC","capex_purchase",4.,1.),
        (year,"SS_MED","NFC","ss_inkind_market_purchases",5.,2.),
        (year,"NFC","ROW","capex_purchase_import_content",6.,3.),
    ]
    opening = {(2026,"HH","NFC","consumption_incl_vat"):1.}
    previous = {(p,q,k):365. for _,p,q,k,_,_ in legs}
    repayment = (year,"HH","NFC","consumption_incl_vat",2026,1.)
    closing_credit, _, loss, rows, roll = settle(legs,[repayment],opening,previous,2,8.)
    assert [(row["cash"],row["credit"],row["identified_unfulfilled"],
             row["unidentified_deferral"],row["supply_short"]) for row in rows]==[
                 (1.,2.,1.,0.,0.), (1.,0.,2.,0.,2.), (1.,0.,0.,0.,2.),
                 (1.,0.,0.,3.,0.), (2.,0.,0.,3.,0.), (3.,0.,0.,3.,0.)]
    assert loss["domestic_orders"]==7. and loss["capital_orders"]==4.
    assert sum(closing_credit.values())==2.
    assert sum(r["old_cash"] for r in roll)==1.
    assert all(r["gdp_from_old_cash"]==0. for r in roll)
    assert settle(legs,[repayment],opening,previous,2,8.)[3]==rows
    assert next(iter(opening.values()))==1.
    print("PASS exclusive invoice classes, cash reservation and credit reallocation across buyer classes")

    closing = {"arrears":[dict(year=y,payer=p,payee=q,item=k,out=a-b) for y,p,q,k,a,b in legs]}
    closing["arrears"].append(dict(year=2026,payer="FIN",payee="NFC",item="capex_purchase",out=9.))
    result = dict(ledger=legs[:], unpaid_lines=[(y,p,q,k,a,a-b) for y,p,q,k,a,b in legs],
                  annual=dict(new_unpaid=sum(a-b for _,_,_,_,a,b in legs)))
    cuts = commit_contingent_orders(year, closing,result,rows)
    assert sum(a for _,_,_,a in cuts)==7.
    assert [r["out"] for r in closing["arrears"] if r["year"]==2026]==[9.]
    assert [r["out"] for r in closing["arrears"] if r["payer"]=="GOV"]==[3.]
    assert sum(p for _,_,_,_,_,p in result["ledger"])==sum(p for _,_,_,_,_,p in legs)
    account = {}
    totals = {}
    for y,p,q,item,amount,_ in legs:
        account.setdefault((y,p),{})["outlay:"+item]=amount
        account.setdefault((y,q),{}).setdefault("receipt:"+item,0.)
        account[y,q]["receipt:"+item]+=amount
        for sector in (p,q):
            totals.update({key+sector:0. for key in ("NL_","NW_","dNW_")})
    native = SimpleNamespace(year=year,flows=[r[:-1] for r in legs],sector_acct=account)
    post_accrual(native,totals,cuts)
    assert totals["NL_NFC"]==-7. and sum(v for k,v in totals.items() if k.startswith("NL_"))==0.
    print("PASS counterpart accrual reversal, current-only cuts and preserved cash")

    tax = tax_sources(year, dict(ledger=[(year,"HH","GOV","income_tax",2.,1.)],
        noncash=[(year,"UNID","SS","imputed_contribution_unclassified_payer",3.)],
        repayments=[(year,"NFC","GOV","corporate_tax",2026,4.)]))
    assert sum(t["accrued"] for t in tax)==5.
    assert [tax[0]["unpaid"], tax[1]["noncash"],tax[2]["old_cash"]]==[1.,3.,4.]
    assert tax[2]["accrued"]==0.
    print("PASS current, noncash, unpaid and old-tax collections")


if __name__ == "__main__":
    main()
