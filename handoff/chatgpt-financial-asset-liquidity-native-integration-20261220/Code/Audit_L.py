"""Reuse the fixed external integration exporter and verify the new sale legs."""
import argparse
import importlib.util
from pathlib import Path
import pandas as pd

from ext_claims import new_claim,recover,transfer

TOL=1e-8


def main():
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("prior",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location("external_audit",a.prior/"Code/Audit.py")
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    checks=[]
    annual=m.run_case("L3",a.run,a.output,checks)
    sale=pd.read_csv(a.run/"Bond_Sales.csv").set_index("year")
    assert sale.index.tolist()==list(range(2027,2056))
    ext=pd.read_csv(a.run/"External_Annual.csv").set_index("year")
    book=pd.read_csv(a.run/"External_Books.csv")
    bs=pd.read_csv(a.run/"Balance_Sheets.csv")
    c=pd.read_csv(a.run/"Credit_Annual.csv").set_index("year")
    check=lambda n,v: m.check(checks,"L3",n,v)
    check("HH securities against bank",sale.hh_bond_change+sale.fin_bond_change)
    check("HH deposits against FIN liability",sale.hh_deposit_change-sale.fin_deposit_liability_change)
    check("sale never creates reserves",sale.reserve_change)
    check("sale holding roll",sale.opening_sold_stock+sale.sold-sale.closing_sold_stock)
    check("sale holding prior close",sale.opening_sold_stock-sale.closing_sold_stock.shift(fill_value=0.))
    check("purchaser willingness cap",(sale.sold-sale.hh_purchase_willing).clip(lower=0.))
    check("finite FIN balance",(sale.sold-sale.fin_bonds_before).clip(lower=0.))
    bonds=bs[bs.instrument.eq("BOND")].set_index(["year","sector"])
    check("FIN bond supply transaction",bonds.xs("FIN",level="sector").close_asset.loc[2027:]-sale.fin_bonds_after)
    check("GOV issuer liabilities",bonds.xs("GOV",level="sector").close_liability.loc[2027:]-sale.government_bonds_close)
    check("HH acquired stock exclusively from sales",bonds.xs("HH",level="sector").close_asset.loc[2027:]-sale.closing_sold_stock-bonds.loc[(2026,"HH"),"close_asset"])
    check("no duplicate purchase balance",sale.sold+sale.fin_bond_change)
    check("secured capacity shared", (ext.bank_acquired-ext.bank_shared_quote).clip(lower=0.))
    check("no actual recovery",ext.bank_recovered)
    assert book.due_year.isna().all()
    check("claim face conserved",book.face-book.balance)
    check("valuation separated",book.valuation)
    check("no unsupported provision",book.provision)
    check("no writeoff",book.writeoff)
    # A zero recovery is a no-op for every carried position. Metadata-only L1
    # and L2/L3 comparison therefore do not consume another native solve.
    proof=[]
    for line in book.itertuples():
        claim,_=transfer(new_claim(line.origin,line.item,"NFC",line.balance,due_year=None),line.owner)
        successor,paid,_,_=recover(claim,0.)
        assert paid==0. and successor==claim
        proof.append(paid)
    check("L2 and L3 bookkeeping-only difference",proof)
    check("borrower repayment and deposits",c.principal_repaid.loc[2027:]-c.deposits_destroyed.loc[2027:])
    prior=pd.read_csv(a.prior/"Results/Annual_Comparison.csv").set_index("year")
    prior=prior[prior.case.isin(["R2","E1","E2","E3B"])]
    annual=annual.join(sale[["sold","coupon_transferred","hh_purchase_willing","closing_sold_stock"]])
    result=pd.concat([prior,annual])
    result.to_csv(a.output/"Annual_Comparison.csv")
    result[result.index==2055].to_csv(a.output/"Comparison_2055.csv")
    sale.to_csv(a.output/"L3"/"Bond_Sales.csv")
    pd.DataFrame(checks).to_csv(a.output/"Integrated_Checks.csv",index=False)
    keep=["sold","coupon_transferred","bank_acquired","finance_execution","nfc_principal","I_firm","HH_consumption","fiscal_gap"]
    result[result.index>=2027].groupby("case")[keep].sum(min_count=1).to_csv(a.output/"Cumulative.csv")


if __name__=="__main__":
    main()
