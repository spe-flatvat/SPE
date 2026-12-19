"""Verify continuation outputs and compare the four SQ paths."""
import argparse
from pathlib import Path

import pandas as pd


def year_csv(path):
    return pd.read_csv(path).set_index("year")


def inspect_previous(prior):
    past = pd.read_csv(prior/"Unfunded.csv")
    flows = pd.read_csv(prior/"Transactions.csv")
    rows=[]
    for case in past.itertuples():
        related = flows[(flows.year == case.year) &
                        ((flows.payer == case.sector) | (flows.payee == case.sector))]
        for tr in related.itertuples():
            if tr.payer == tr.payee:
                continue
            reason = ("unidentified bilateral clearing flows" if case.sector=="CLR"
                      else "social insurance accrued outlays versus cash receipts and assigned financing"
                      if case.sector=="SS" else "booked payments exceed funding")
            rows.append((case.year,case.sector,case.amount,tr.item,tr.payer,tr.payee,tr.amount_nominal_trn,reason))
    return past,pd.DataFrame(rows,columns=["year","deficit_sector","closing_deficit",
        "item","payer","payee","transaction_nominal_trn","diagnosis"])


def main(a):
    n=a.native
    o=a.out
    on=year_csv(n/"Kernel_ON_Annual.csv")
    test=year_csv(a.test/"Kernel_ON_Annual.csv")
    off=year_csv(a.prior/"Native_SQ_Annual.csv")
    diag=year_csv(a.prior/"Kernel_ON_Annual.csv")
    b4=year_csv(a.claude/"Results/Scenario_Annual_All.csv").query("mode == 'B4_integrated'")
    assert list(on.index)==list(range(2026,2056))
    columns={
      "real_gdp": ("real_gdp_trn","real_gdp","real_gdp",None),
      "nominal_gdp": ("nominal_gdp_trn","gdp_nominal","gdp_nominal","gdp_nominal"),
      "deflator": ("implicit_gdp_deflator","defl","defl",None),
      "capital": ("b5_b10_capital_close","capital_close","capital_close","K_cand"),
      "firm_investment_nominal": (None,"I_firm","I_firm","I_firm"),
      "hh_consumption_nominal": (None,"HH_consumption","HH_consumption","HH_consumption"),
      "hh_disposable": (None,"HH_disposable","HH_disposable","HH_disposable"),
      "hh_net_lending": (None,"NL_HH","NL_HH","NL_HH"),
      "firm_net_lending": (None,"NL_NFC","NL_NFC","NL_NFC"),
      "demand_residual": (None,"demand_gap_vs_fixed_gdp","demand_gap_vs_fixed_gdp","demand_gap_vs_fixed_gdp"),
      "national_tax": (None,"nominal_tax","nominal_tax",None),
      "contributions": ("social_contributions","contributions","contributions",None),
      "gg_pb": (None,"gg_pb","gg_pb","gg_pb_fixed"),
      "gg_debt": (None,"gg_debt","gg_debt",None),
      "ss_uncovered": (None,"ss_uncovered","ss_uncovered",None)
    }
    comp=pd.DataFrame(index=on.index)
    for metric, sources in columns.items():
        for tag, frame, key in zip(("M21_OFF","diagnostic","agent_ON","Claude_B4"),(off,diag,on,b4),sources):
            if key and key in frame:
                comp[tag+"_"+metric]=frame[key]
    og=year_csv(a.prior/"Native_SQ_Fiscal.csv").query("scope == 'GENERAL_GOVERNMENT'")
    for key,nm in (("tax","national_tax"),("pb","gg_pb"),("debt_close","gg_debt")):
        comp["M21_OFF_"+nm]=og[key]
    comp.to_csv(o/"Comparison.csv")

    series=("I_firm","HH_housing_inv","formation_real","capital_open","capital_close","capacity","real_gdp")
    delta=test.loc[[2027,2028],list(series)]-on.loc[[2027,2028],list(series)]
    records=[(year,key,on.loc[year,key],test.loc[year,key],delta.loc[year,key])
             for year in delta.index for key in series]
    pd.DataFrame(records,columns=["year","field","baseline","test","delta"]).to_csv(o/"Firm_Transmission.csv",index=False)
    final=pd.read_csv(n/"Iterations.csv").groupby("year").tail(1)
    final.to_csv(o/"Converged_Residuals.csv",index=False)
    cash_res=final["cash_fiscal_delta"].max()
    price_res=final["price_identity_residual"].max()
    model_res=final[["gdp_residual","consumption_residual","income_residual","expenditure_residual"]].abs().max().max()

    prior,detail=inspect_previous(a.prior)
    assert len(prior)==56
    detail.to_csv(o/"Prior_Deposit_Deficits.csv",index=False)
    bil=pd.read_csv(n/"Bilateral_Arrears.csv")
    yearly=bil.groupby(["year","debtor"]).unpaid.agg(["size","sum"])
    yearly.to_csv(o/"Cash_Shortfall_By_Year.csv")
    ap=on.filter(regex="^AP_").sum(axis=1)
    ar=on.filter(regex="^AR_").sum(axis=1)
    balance=pd.read_csv(n/"Balance_Sheets.csv").sort_values("year")
    group=balance.groupby(["sector","instrument"])
    carry=max((balance["open_"+side]-group["close_"+side].shift()).abs().max() for side in ("asset","liability"))
    recurrent=(on.capital_open-on.depreciation_real+on.formation_real-on.capital_close).abs().max()
    deficit=(on.filter(regex="^DEP_") < -1e-8).sum().sum()
    checks=[
        ("annual horizon",len(on),len(on)==30),
        ("GDP demand income and expenditure tolerance",model_res,model_res<=1e-8),
        ("cash and fiscal successive-trial tolerance",cash_res,cash_res<=1e-8),
        ("predetermined price identity",price_res,price_res<=1e-12),
        ("cash stock carry",carry,carry<=1e-8),
        ("capital stock recurrence",recurrent,recurrent<=1e-8),
        ("payable versus receivable",max(abs(ap-ar)),max(abs(ap-ar))<=1e-8),
        ("unpaid accrual roll-forward",max(abs(ap-bil.groupby("year").unpaid.sum().reindex(on.index).fillna(0).cumsum())),
          max(abs(ap-bil.groupby("year").unpaid.sum().reindex(on.index).fillna(0).cumsum()))<=1e-8),
        ("negative deposits beyond roundoff",deficit,deficit==0),
        ("full payment closure",len(bil),len(bil)==0),
        ("firm delivered investment test",delta.loc[2027,"I_firm"],abs(delta.loc[2027,"I_firm"])>1e-8),
        ("next year capital test",delta.loc[2028,"capital_open"],abs(delta.loc[2028,"capital_open"])>1e-8),
        ("next year supply test",delta.loc[2028,"capacity"],abs(delta.loc[2028,"capacity"])>1e-8),
    ]
    df=pd.DataFrame(checks,columns=["check","value","passes"])
    df.to_csv(o/"Verification.csv",index=False)
    print(df.to_string(index=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("native","test","prior","claude","out"):
        p.add_argument("--"+name,type=Path,required=True)
    main(p.parse_args())
