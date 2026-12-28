"""Add raw B0 fields from the public-environment fixed case originals."""
import csv,hashlib,io,subprocess,sys
from pathlib import Path
import pandas as pd

public,out=map(Path,sys.argv[1:])
commit="41c9527c85c7afd6355f8e0b524db9d84d7c0643"
folder="handoff/chatgpt-m24at-final-independent-verification-20261228"
def blob(p):
    return subprocess.check_output(["git","-C","spe","cat-file","blob",f"{commit}:{folder}/{p}"])
manifest={r["path"]:(int(r["bytes"]),r["sha256"]) for r in csv.DictReader(blob("Manifest.csv").decode().splitlines())}
verified=[]
def read(tag,file):
    path=f"Raw/{tag}/{file}.csv"
    local=Path("runtime/runs","X_"+tag,file+".csv")
    b=local.read_bytes()
    h=(len(b),hashlib.sha256(b).hexdigest())
    if path in manifest:
        b=blob(path)
        h=(len(b),hashlib.sha256(b).hexdigest())
        assert h==manifest[path],path
        verified.append((commit,folder+"/"+path,*h,"MATCH_FIXED_MANIFEST"))
    else:
        verified.append((commit,str(local),*h,"PRIOR_WORK_OUTPUT_GDP_CROSSCHECK_ONLY"))
    return pd.read_csv(io.BytesIO(b),low_memory=False)
public_annual=pd.read_csv(public/"Public_Baseline_Annual.csv")
rows=[]
for tag,b in public_annual.groupby("case"):
    b=b.set_index("year").loc[2027:2055]
    k=read(tag,"Kernel_ON_Annual").set_index("year").loc[2027:2055]
    v=read(tag,"Volume_Measure_Annual").set_index("year").loc[2027:2055]
    econ_error=(v.real_gdp_constant_price-b.real_gdp).abs().max()
    assert econ_error<=5.1e-9,(tag,econ_error)
    e=read(tag,"enterprise_profit").query('sector=="NFC"').set_index("year").loc[2027:2055]
    credit=read(tag,"Credit_Annual").set_index("year").loc[2027:2055]
    hh=read(tag,"HH_Asset_Annual").set_index("year").loc[2027:2055]
    cf=read(tag,"Corporate_Funding_Plan").set_index("year").loc[2027:2055]
    h=pd.DataFrame(dict(
        firm_investment_real=k.I_firm/v.deflator,
        firm_dividends_declared=e.dividend_declared,firm_dividends_paid=e.explicit_dividend_paid,
        firm_retention_accrual=e.retention_accrual,firm_deposits=e.deposits_close,
        hh_cash_receipts=hh.cash_receipts,hh_consumption_real=(k.HH_market_consumption+k.owner_service)/v.deflator,
        maintenance_demand=cf.maintenance_demand,maintenance_unfunded=(cf.maintenance_demand-cf.investment_budget).clip(lower=0),
        firm_credit_request=credit.demand_nfc,firm_loans=credit.loans_nfc_close,bank_equity=credit.equity_close,
        bank_bonds=credit.bonds_close,bank_reserves=credit.reserves_close,bank_deposits=credit.deposits_close,
        bank_capital_ratio=credit.capital_ratio,bank_signed_liquidity=credit.signed_liquidity_at_screen,
        resource_volume=k.real_volume,desired_volume=k.desired_volume,capacity=k.capacity,
        export_supply_clamp=k.EX_supply_clamp,maintenance_physical_shortfall=k.capital_replacement_shortfall,
        firm_maintenance_funded=k.F_fin_repl))
    if "cb_loan_close" in credit:
        h["cb_loan"]=credit.cb_loan_close
    if tag.endswith("_F"):
        f=read(tag,"F_Rebate_Annual").set_index("year")
        for name in ("planned_rebate","planned_repayment","rebate_booked","repayment_paid","rebate_cash_paid","deferred_balance"):
            h["f_"+name]=f[name]
    rows.append(h.assign(case="B0_"+tag,year=h.index))
pd.concat(rows).to_csv(out/"B0_Additional_Fixed_Fields.csv",index=False,float_format="%.12g")
with (out/"B0_Raw_Reference_Verification.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["fixed_commit","path","bytes","sha256","result"])
    w.writerows(verified)
print(len(verified),"B0 source CSVs registered with evidence levels")
