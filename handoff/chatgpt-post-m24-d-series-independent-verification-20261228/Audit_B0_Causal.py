"""Identify candidate constraint dates from fixed B0 raw records."""
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import pandas as pd

ref="9266075115c45552bc2f370f5f7e429e30007606"
folder="handoff/claude-m24at-final-credit-closure-20261227"
out=Path("d-stage-b")
def fetch(name):
    return subprocess.check_output(["git","-C","spe","show",f"{ref}:{folder}/{name}"])
manifest=pd.read_csv(io.BytesIO(fetch("Manifest.csv"))).set_index("path")
inputs=[]
def read(case,table):
    name=f"Raw/{case}/{table}.csv"
    data=fetch(name)
    key=name if name in manifest.index else f"{folder}/{name}"
    row=manifest.loc[key]
    sha=hashlib.sha256(data).hexdigest()
    assert (len(data),sha)==(row["bytes"],row["sha256"])
    inputs.append((ref,f"{folder}/{name}",len(data),sha))
    return pd.read_csv(io.BytesIO(data)).set_index("year")

events=[]
annual=[]
for growth in ("GM","G0"):
    for crisis in ("PZ","CP","TW","NA"):
        for policy in ("SQ","F","N3"):
            case=f"{growth}_{crisis}_P_{policy}"
            cr=read(case,"Credit_Annual")
            c=read(case,"Corporate_Funding_Plan")
            gov=read(case,"Native_Government_Cash")
            cash=read(case,"Cash_Annual")
            v=read(case,"Volume_Measure_Annual")
            y=pd.DataFrame(index=v.index)
            y["gdp"]=v.real_gdp_constant_price
            y["growth_pct"]=y.gdp.pct_change(fill_method=None)*100
            y["export_claims"]=read(case,"External_Finance_Annual").closing_export_claim.groupby(level=0).sum()
            y["row_payables_all"]=cash.pay_ROW
            y["firm_deposit"]=cash.dep_NFC
            y["export_receipt"]=c.old_export_cash
            y["pre_credit_cash"]=c.operating_cash
            y["investment"]=c.investment
            y["credit_request"]=c.credit_request
            y["credit_approval"]=c.credit_approval
            y["borrower_room"]=cr.cap_borrower_nfc
            y["liquidity_room"]=cr.cap_liquidity
            y["liquidity_signed"]=cr.signed_liquidity_at_screen
            y["credit_binding"]=cr.binding
            y["borrower_screen_reason"]=cr.bank_nfc_screen_reason
            y["gov_unpaid"]=gov.loc[gov.account.eq("GOV_CENTRAL_LOCAL_POOL"),"payables_close"]
            y["case"]=case
            annual.append(y.reset_index())
            def first(mask):
                idx=y.index[mask]
                return idx.min() if len(idx) else None
            cut=c.credit_request.sub(c.credit_approval).gt(1e-8).reindex(y.index,fill_value=False)
            events.append(dict(case=case,disaster_year_2031_pct=y.growth_pct.get(2031),worst_2040_onward=y.growth_pct.loc[2040:].min(),
                worst_year=y.growth_pct.loc[2040:].idxmin(),first_liquidity_credit_cut=first(cut & c.credit_approval.sub(c.bank_liquidity_capacity).abs().lt(1e-6)),
                first_borrower_credit_cut=first(cut & c.credit_approval.sub(c.bank_borrower_capacity).abs().lt(1e-6)),
                first_gov_unpaid_gt10=first(y.gov_unpaid.gt(10)),first_zero_investment=first(y.investment.abs().le(1e-8)),
                export_claims2055=y.export_claims.get(2055), pre_credit_cash_negative_years=int(y.pre_credit_cash.lt(0).sum())))
pd.concat(annual,ignore_index=True).to_csv(out/"B0_Fixed_Annual_Causal.csv",index=False)
pd.DataFrame(events).to_csv(out/"B0_Fixed_Causal_Events.csv",index=False)
pd.DataFrame(inputs,columns=["commit","path","bytes","sha256"]).to_csv(out/"B0_Fixed_Custody.csv",index=False)
