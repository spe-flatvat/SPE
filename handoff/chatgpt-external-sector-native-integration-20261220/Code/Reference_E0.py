"""Publish the older native E0 current and cash ledger without running it again."""
from pathlib import Path
import argparse
import pandas as pd
from NativeROW import category


def main():
    p=argparse.ArgumentParser()
    p.add_argument("runs",type=Path)
    p.add_argument("fixed",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    for stem in ("C1","C2"):
        root=a.runs/(stem+"S2")
        if not root.exists():raise FileNotFoundError(root)
        for n in ("repayments","accounting_journal"):
            assert (root/(n+".csv")).read_bytes()==(a.fixed/(stem+"S2")/(n+".csv")).read_bytes()
        pieces=[]
        for channel,name in (("ORIGINAL","Transactions"),("CURRENT_SETTLEMENT","ledger"),
                              ("OLD_REPAYMENT","repayments"),("NONCASH","noncash"),
                              ("NEW_UNPAID","unpaid_lines")):
            t=pd.read_csv(root/(name+".csv"))
            t=t[t.payer.eq("ROW")|t.payee.eq("ROW")].copy()
            t["channel"]=channel
            t["group"]=[category(i,p,q) for i,p,q in zip(t.item,t.payer,t.payee)]
            pieces.append(t)
        dest=a.out/(stem+"E0")
        dest.mkdir(exist_ok=True)
        pd.concat(pieces,ignore_index=True).to_csv(dest/"ROW_Items.csv",index=False)
        pd.read_csv(root/"trade_offset.csv").to_csv(dest/"Existing_Offset_Reference.csv",index=False)
        k=pd.read_csv(root/"Kernel_ON_Annual.csv").set_index("year")
        t=pieces[1]
        old=pieces[2]
        all_cash=pd.concat([t,old])
        def get(party):
            return all_cash[all_cash[party].eq("ROW")].groupby("year").paid.sum().reindex(k.index,fill_value=0.)
        b=pd.DataFrame(dict(row_payables=k.AP_ROW,row_receivables=k.AR_ROW,row_dep_close=k.DEP_ROW,
                           cash_paid_row=get("payer"),cash_received_row=get("payee")))
        for kind,key in (("trade_export","export"),("trade_import_content","import")):
            z=t[t.group.eq(kind)].groupby("year")[["paid","accrued"]].sum()
            b=b.join(z.rename(columns=lambda col:key+"_"+col))
        b["export_old_paid_serviced"]=old[old.payer.eq("ROW") & old.item.eq("exports")].groupby("year").paid.sum()
        b["anchor_trade_availability"]=b.export_accrued.map(lambda v:"UNESTIMATED" if pd.isna(v) else "PRESENT")
        b.to_csv(dest/"ROW_Cash_Comparison.csv")


if __name__=="__main__":
    main()
