"""Use actual model timing and observed primary units without fitting a threshold."""
from pathlib import Path
import argparse
import pandas as pd
from ext_claims import new_claim, recover, transfer

TOL=1e-8


def trace(path):
    k=pd.read_csv(path/"Credit_Annual.csv").set_index("year").loc[2027:]
    epath=path/"External_Annual.csv"
    x=pd.read_csv(epath).set_index("year") if epath.exists() else pd.DataFrame(0.,index=k.index,columns=["bank_close","bank_open","bank_recovered","bank_acquired"])
    leak=.05
    floor=k.reserves_open_proxy.iloc[0]/k.deposits_open.iloc[0]/2
    capital=k.equity_open.iloc[0]/(k.loans_open_hh.iloc[0]+k.loans_open_nfc.iloc[0]+
        k.bonds_open.iloc[0]+k.reserves_open_proxy.iloc[0]+1.48269718786094)/2
    pre_reserve=k.reserves_open_proxy+k.cash_net_before_reserve_memo-x.bank_recovered
    pre_deposit=k.deposits_close-k.executed_total
    enc=leak*x.bank_close
    pre_free=pre_reserve-enc-floor*pre_deposit
    calc=pre_free.clip(lower=0.)/(floor+leak)
    assert (calc-k.cap_liquidity).abs().max()<=TOL
    assert (pre_reserve-k.reserve_leak_memo-k.reserves_close).abs().max()<=TOL
    out=pd.DataFrame(dict(prescreen_reserve_proxy=pre_reserve,prescreen_deposits=pre_deposit,
          closing_reserve_proxy=k.reserves_close,closing_deposits=k.deposits_close,
          floor=floor,bank_encumbrance=enc,domestic_leak=k.reserve_leak_memo,
          domestic_signed_free=pre_free,domestic_recomputed=calc,
          native_domestic_cap=k.cap_liquidity,domestic_residual=calc-k.cap_liquidity,
          nfc_demand=k.demand_nfc,domestic_approved=k.approved_total,
          bank_purchase=x.bank_acquired))
    if "bank_shared_quote" in x:
        rc=k.reserves_close-leak*(x.bank_open-x.bank_recovered)
        dc=k.deposits_close-x.bank_acquired
        fa=k.assets_close-x.bank_acquired+leak*k.executed_total
        ke=((k.equity_open-k.provision)/capital-fa).clip(lower=0.)
        lc=((rc-floor*dc)/(floor+leak)).clip(lower=0.)
        out["bank_quote_recomputed"]=pd.concat([ke,lc,x.common_cap],axis=1).min(axis=1)
        out["bank_quote_residual"]=out.bank_quote_recomputed-x.bank_shared_quote
        assert out.bank_quote_residual.abs().max()<=TOL
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument("external",type=Path)
    p.add_argument("statistics",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    e=trace(a.external/"E2")
    r=trace(a.external/"R2")
    # Difference of unclipped numerators. Then account explicitly for truncation.
    denom=e.floor+.05
    reserve=(r.prescreen_reserve_proxy-e.prescreen_reserve_proxy)/denom
    deposits=(e.floor*e.prescreen_deposits-r.floor*r.prescreen_deposits)/denom
    enc=(e.bank_encumbrance-r.bank_encumbrance)/denom
    normalizer=r.domestic_signed_free*((1/denom)-(1/(r.floor+.05)))
    clip=(r.domestic_recomputed-r.domestic_signed_free/(r.floor+.05))-(e.domestic_recomputed-e.domestic_signed_free/denom)
    gap=r.native_domestic_cap-e.native_domestic_cap
    residual=gap-(reserve+deposits+enc-normalizer+clip)
    assert residual.abs().max()<=TOL
    e.assign(r2_cap=r.native_domestic_cap,capacity_gap=gap,reserve_difference=reserve,
             deposit_difference=deposits,encumbrance_difference=enc,normalizer=-normalizer,
             floor_truncation=clip,unexplained=residual).to_csv(a.output/"E2_Timing_and_Gap.csv")
    assert abs(e.loc[2050:2055,"nfc_demand"].sum()-354.3278882130163)<=TOL
    assert e.loc[2050:2055,"domestic_approved"].eq(0.).all()
    s=pd.read_csv(a.statistics)
    cols=["sheet","cell","unit","period","value"]
    z=s[s.sheet.eq(37)&s.cell.isin(["J33","J40","J29","J34"])&s.period.eq("2025CY")][cols].copy()
    assert len(z)==4 and z.unit.eq("JPY_100_MILLION").all()
    z["trillion_yen"]=z.value/10000.
    z["sector"]=z.cell.map({"J29":"BOJ all holders of current accounts","J33":"deposit-taking institutions","J34":"deposit-taking institutions","J40":"deposit-taking institutions"})
    z.to_csv(a.output/"Observed_Units.csv",index=False)
    book=pd.read_csv(a.external/"E2"/"External_Books.csv")
    e2=pd.read_csv(a.external/"E2"/"External_Annual.csv")
    assert e2.bank_recovered.eq(0.).all()
    out=[]
    for row in book.itertuples():
        claim,_=transfer(new_claim(row.origin,row.item,"NFC",row.balance,due_year=None),row.owner)
        post,paid,_,_=recover(claim,0.)
        assert paid==0. and post==claim
        out.append(dict(year=row.year,**post))
    pd.DataFrame(out).to_csv(a.output/"L1_Claims_Zero_Recovery.csv",index=False)
    print("E2 cap max error",e.domestic_residual.abs().max(),
          "quote max error",e.bank_quote_residual.abs().max(),"gap max error",residual.abs().max())


if __name__=="__main__":
    main()
