"""Collect annual diagnostics and verify committed funding identities."""
import argparse
from pathlib import Path
import shutil

import pandas as pd


def main(runs, output, old):
    output.mkdir(parents=True,exist_ok=True)
    for old_trace in output.glob("Trace_*.csv"):
        old_trace.unlink()
    cases=("REPRO2","BRACKET2","MAIN","D1","D5","D30","C2","REPEAT","CONTRACT","LATE","LATE_REPEAT")
    series=[]; results=[]
    for name in cases:
        src=runs/name
        annual=src/"Kernel_ON_Annual.csv"
        if not annual.exists():
            continue
        a=pd.read_csv(annual)
        has_trade="cash_delivery_unpaid_domestic_orders" in a
        cols=["year","gdp_nominal","real_gdp","capacity","desired_real","capital_open","capital_close",
              "formation_real","HH_consumption","HH_disposable","HH_cash_resource","nominal_tax","gg_pb","gg_debt",
              "AP_GOV","AP_SS","credit_draw_hh","credit_draw_nfc","cash_delivery_gdp_expenditure",
              "cash_delivery_household_consumption","cash_delivery_unpaid_domestic_orders",
              "cash_delivery_unpaid_capital_orders","cash_delivery_unpaid_household_orders"]
        a=a[[k for k in cols if k in a]]
        assert a.iloc[0].gdp_nominal==600 and a.iloc[0].real_gdp==580
        assert (a.real_gdp<=a.capacity+1e-8).all()
        a.insert(0,"case",name)
        c=pd.read_csv(src/"Cash_Annual.csv").set_index("year")
        j=pd.read_csv(src/"accounting_journal.csv")
        j=j[(j.year>2026)&(j.sector!="SS")].copy()
        j["deposit_delta"]=[c.at[y,"dep_"+s]-c.at[y-1,"dep_"+s] for y,s in zip(j.year,j.sector)]
        j["error"]=j.deposit_delta-j.cash_net-j.repayment_net-j.financing_net
        assert j.error.abs().max()<=1e-6
        a=a.merge(c[["payables_close","bop_ca_financed"]],left_on="year",right_index=True)
        market=pd.read_csv(src/"Government_Market.csv")
        a=a.merge(market[["year","settled","unraised","above_frame"]],how="left",on="year")
        credit=pd.read_csv(src/"Credit_Annual.csv")[["year","reserves_close","executed_total"]]
        book=pd.read_csv(src/"Sector_Book.csv")
        reserves=book.loc[(book.sector=="BOJ") & (book.instrument=="RESERVES"),
                          ["year","liability"]].rename(columns={"liability":"boj_paired_reserves"})
        a=a.merge(credit,how="left",on="year").merge(reserves,how="left",on="year")
        a["reserve_proxy_minus_boj"]=a.reserves_close-a.boj_paired_reserves
        fiscal=pd.read_csv(src/"Kernel_ON_Fiscal.csv")
        gg=fiscal.loc[fiscal.scope=="GENERAL_GOVERNMENT",
                      ["year","pb","interest_paid","interest_received","uncovered_need"]].copy()
        gg["gg_accrual_deficit"]=-gg.pb+gg.interest_paid-gg.interest_received
        a=a.merge(gg[["year","gg_accrual_deficit","uncovered_need"]],how="left",on="year")
        u=pd.read_csv(src/"unpaid_lines.csv")
        o=pd.read_csv(src/"repayments.csv")
        public=["GOV","SS_PEN","SS_MED","SS_LTC","SS_OTH"]
        a["new_public_unpaid"]=a.year.map(u[u.payer.isin(public)].groupby("year").unpaid.sum()).fillna(0.)
        a["old_public_paid"]=a.year.map(o[o.payer.isin(public)].groupby("year").paid.sum()).fillna(0.)
        for y in range(2027,int(a.year.max())+1):
            prev=a.loc[a.year==y-1].iloc[0]
            row=a.loc[a.year==y].iloc[0]
            assert abs(row.AP_GOV+row.AP_SS-prev.AP_GOV-prev.AP_SS-row.new_public_unpaid+row.old_public_paid)<=1e-6
        invoice=src/"Trade_Invoices.csv"
        if invoice.exists() and invoice.stat().st_size>2:
            x=pd.read_csv(invoice)
            assert x.invoice_id.is_unique
            assert (x.order-x.cash-x.credit-x.undelivered).abs().max()<=1e-8
            assert (x.loc[x.terms=="UNIDENTIFIED","credit"]==0).all()
            metrics=["order","cash","credit","undelivered","unidentified_deferral"]
            a=a.merge(x.groupby("year")[metrics].sum(),how="left",on="year")
            roll=pd.read_csv(src/"Trade_Credit_Roll.csv")
            assert (roll.receivable_close-roll.payable_close).abs().max()<=1e-8
            assert (roll.credit_open+roll.credit_new-roll.old_cash-roll.receivable_close).abs().max()<=1e-8
            assert (roll.gdp_from_old_cash==0).all()
            a=a.merge(roll.groupby("year")[["credit_open","credit_new","old_cash","receivable_close"]].sum(),
                      how="left",on="year")
            if name in ("MAIN","CONTRACT","LATE","LATE_REPEAT"):
                x.to_csv(output/f"{name}_Invoice_Recognition.csv",index=False)
                roll.to_csv(output/f"{name}_Trade_Credit_Roll.csv",index=False)
        series.append(a)
        it=pd.read_csv(src/"Iterations.csv")
        it["iteration"]=it.iteration.astype(int)
        it=it.drop(columns=["residual_vector"],errors="ignore")
        for block,frame in it.groupby((it.year-2027)//5):
            for offset in range(0,len(frame),800):
                suffix = "" if len(frame)<=800 else f"_part{offset//800+1:02d}"
                part=frame.iloc[offset:offset+800]
                part.to_csv(output/f"Trace_{name}_{2027+5*block}{suffix}.csv",index=False,float_format="%.12g")
        final=it.loc[it.phase.isna()] if "phase" in it else it
        final=final.groupby("year").tail(1).copy()
        final.insert(0,"case",name)
        final.to_csv(output/f"Year_End_Residuals_{name}.csv",index=False)
        results.append(dict(case=name,first=int(a.year.min()),last=int(a.year.max()),
            years=len(a),cash_error=j.error.abs().max(),trials=len(it)))
        if name in ("MAIN","CONTRACT","LATE","LATE_REPEAT"):
            j.to_csv(output/f"{name}_Cash_Reconciliation.csv",index=False)
            for k in ("Kernel_ON_Fiscal","Government_Market","Public_SS_Annual"):
                shutil.copyfile(src/(k+".csv"),output/(name+"_"+k+".csv"))
        if name=="REPRO2":
            fixed=pd.read_csv(old/"Kernel_ON_Annual.csv")
            current=pd.read_csv(annual).loc[lambda t:t.year<=2048]
            assert len(current)==23
            pd.testing.assert_frame_equal(fixed,current,check_exact=True)
            print("Fixed cash 2026–2048 exact annual frame PASS")
    pd.concat(series,ignore_index=True).to_csv(output/"Annual_Cases.csv",index=False)
    shock=[]
    for name in ("MAIN","EXPORTS","INVESTMENT"):
        src=runs/name/"Kernel_ON_Annual.csv"
        if src.exists():
            v=pd.read_csv(src)
            fields=["year","real_gdp","capacity","formation_real","capital_close"]
            v=v.loc[v.year.isin([2027,2028]),fields].copy()
            v.insert(0,"case",name)
            shock.append(v)
    if len(shock)==3:
        b,x,k=[v.set_index("year") for v in shock]
        assert x.at[2027,"real_gdp"] < x.at[2027,"capacity"]
        assert k.at[2027,"formation_real"] < b.at[2027,"formation_real"]
        assert k.at[2028,"capacity"] < b.at[2028,"capacity"]
        pd.concat(shock).to_csv(output/"S1_Transmission.csv",index=False)
    pd.DataFrame(results).to_csv(output/"Checks.csv",index=False)
    a,b=runs/"MAIN",runs/"REPEAT"
    if (a/"Kernel_ON_Annual.csv").exists() and (b/"Kernel_ON_Annual.csv").exists():
        names=sorted(p.name for p in a.glob("*.csv"))
        same=sum((a/n).read_bytes()==(b/n).read_bytes() for n in names)
        print("Representative CSV bytes",same,len(names))
        assert same==len(names)
    a,b=runs/"LATE",runs/"LATE_REPEAT"
    if (a/"Kernel_ON_Annual.csv").exists() and (b/"Kernel_ON_Annual.csv").exists():
        names=sorted(p.name for p in a.glob("*.csv"))
        same=sum((a/n).read_bytes()==(b/n).read_bytes() for n in names)
        print("30-year representative CSV bytes",same,len(names))
        assert same==len(names)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("runs","output","old"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    main(a.runs,a.output,a.old)
