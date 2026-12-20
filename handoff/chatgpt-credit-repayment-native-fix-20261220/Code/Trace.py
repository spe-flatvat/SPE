"""Evidence for the fixed CONTROL sales change and the latest STANDARD cash gap."""
import argparse
from pathlib import Path
import pandas as pd


def main():
    p=argparse.ArgumentParser()
    p.add_argument("runs",type=Path)
    p.add_argument("results",type=Path)
    a=p.parse_args()
    rows=[]
    for case,source in (("CONTROL","CONTROL"),("STANDARD","FIN_FINAL_STANDARD")):
        root=a.runs/source
        ledger=pd.read_csv(root/"ledger.csv")
        old=pd.read_csv(root/"repayments.csv")
        k=pd.read_csv(root/"Kernel_ON_Annual.csv").set_index("year")
        sales=ledger.query("payee=='NFC'").copy()
        sales["uncollected_current"]=sales.accrued-sales.paid
        grouped=sales.groupby(["year","payer"])[["accrued","paid","uncollected_current"]].sum()
        recover=old.query("payee=='NFC'").groupby(["year","payer"]).paid.sum()
        grouped["prior_cash_recovery"]=recover.reindex(grouped.index,fill_value=0.)
        grouped.assign(case=case).to_csv(a.results/f"{case}_NFC_Settled_Receipts.csv")
        for year in (2042,2043):
            direct=ledger.query("year==@year and payer=='HH' and payee=='NFC' and item=='consumption_incl_vat'")
            patient=ledger.query("year==@year and payer=='HH' and payee=='NFC' and item=='patient_charge_within_consumption'")
            row=k.loc[year]
            rows.append(dict(case=case,year=year,hh_disposable=row.HH_disposable,
                             hh_resource=row.HH_cash_resource,hh_demand=row.HH_C_desired,
                             hh_financed=row.HH_C_financed,hh_unrealized=row.RAT_unrealised_C_hh,
                             hh_final=row.HH_consumption,hh_deposit_close=row.DEP_HH,
                             nfc_sales_to_hh_explicit=direct.accrued.sum(),
                             nfc_cash_from_hh_explicit=direct.paid.sum(),
                             nfc_patient_sales=patient.accrued.sum(),
                             nfc_patient_cash=patient.paid.sum(),
                             nfc_row_uncollected_2027_to_2042=grouped.loc[(slice(2027,2042),"ROW"),"uncollected_current"].sum()))
    pd.DataFrame(rows).to_csv(a.results/"Household_Sales_2043.csv",index=False)


if __name__=="__main__":
    main()
