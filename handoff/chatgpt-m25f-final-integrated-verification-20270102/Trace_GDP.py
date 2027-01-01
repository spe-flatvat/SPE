from pathlib import Path
import hashlib
import pandas as pd

src=Path("fixed")
index=pd.read_csv(src/"Manifest.csv").set_index("path")
files=[]
for p in sorted(src.rglob("*")):
    name=p.relative_to(src).as_posix()
    if not p.is_file() or name not in index.index:
        continue
    b=p.read_bytes()
    h=hashlib.sha256(b).hexdigest()
    expected=index.loc[name]
    assert (len(b),h)==(expected["bytes"],expected.sha256), name
    files.append((name,len(b),h))
pd.DataFrame(files,columns=["path","bytes","sha256"]).to_csv("delivery/Input_Proof.csv",index=False)
r=[]
for folder in [src/"raw"/"DW_M05_N3",src/"raw"/"DWC_M05_N3"]:
    k=pd.read_csv(folder/"Kernel_ON_Annual.csv").set_index("year").loc[2027:]
    invoices=pd.read_csv(folder/"Trade_Invoices.csv")
    p=pd.read_csv(folder/"Investment_Price_Annual.csv").set_index("year")
    delta=k.gdp_expenditure_side-k.gdp_nominal
    y=delta.abs().idxmax()
    t=invoices[invoices.year.eq(y)].copy()
    t["cut"]=t.identified_unfulfilled+t.supply_short
    fin=t[t.payer.eq("FIN")&t.payee.eq("NFC")&t.item.eq("capex_purchase")]
    domestic=t[t.payee.eq("NFC")].cut.sum()
    capex=t[t.item.str.startswith("capex_purchase")].cut.sum()
    expected_formation=(k.loc[y,["HH_housing_inv","I_firm","I_gg","I_npish"]].sum()-capex)/p.loc[y,"investment_price"]
    # The investment-price ledger sits before any later asset-scope reclassification.
    observed=p.loc[y,"realised_formation"]
    corrected=delta.loc[y]-domestic
    assert len(fin)==1 and abs(fin.cut.sum()-domestic)<1e-8
    assert abs(corrected)<1e-8
    assert abs(expected_formation-observed)<1e-8
    l=fin.iloc[0]
    assert abs(l.order-l.cash-l.credit-l.undelivered)<1e-8
    assert abs(l.delivered-l.cash-l.credit)<1e-8
    r.append(dict(case=folder.name,year=y,original_check="FAIL",gross_gap=delta.loc[y],
                  invoice=l.invoice_id,order=l.order,cash=l.cash,credit=l.credit,
                  delivered=l.delivered,undelivered=l.undelivered,domestic_cut=domestic,
                  delivered_gdp_residual=corrected,formation_from_orders_net_of_cuts=expected_formation,
                  recorded_formation=observed,formation_residual=observed-expected_formation))
pd.DataFrame(r).to_csv("delivery/GDP_Trace.csv",index=False)
print(pd.DataFrame(r).to_string(index=False))
