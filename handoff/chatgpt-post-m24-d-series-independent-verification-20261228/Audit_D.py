"""Recompute ROW cash, funding, JPY bond and GDP checks from case CSVs."""
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import pandas as pd

root=Path("d-stage-b")
prefix="handoff/claude-post-m24-d-series-symmetry-20261228"
ref="6d2253af10a713874624885e3d1b739a45c0f130"
git=["git","-C","spe"]
manifest=pd.read_csv(Path("d-fixed")/prefix/"Manifest.csv").set_index("path")
inputs=[]
checks=[]
annual=[]

def verify(name,data):
    digest=hashlib.sha256(data).hexdigest()
    row=manifest.loc[name]
    assert (len(data),digest)==(row["bytes"],row["sha256"]),name
    inputs.append((ref,prefix+"/"+name,len(data),digest))

for path in (Path("d-fixed")/prefix).rglob("*"):
    if path.is_file() and path.name!="Manifest.csv":
        verify(path.relative_to(Path("d-fixed")/prefix).as_posix(),path.read_bytes())

def original(tag,name):
    path=f"Raw/{tag}/{name}.csv"
    data=subprocess.check_output(git+["show",f"{ref}:{prefix}/{path}"])
    verify(path,data)
    return pd.read_csv(io.BytesIO(data)).set_index("year")

def audit(source,tag,read):
    f=read("ROW_Funding")
    v=read("Volume_Measure_Annual")
    c=read("Corporate_Funding_Plan")
    credit=read("Credit_Annual")
    gov=read("Native_Government_Cash")
    market=read("Government_Market")
    cash=read("Cash_Annual")
    conversion=read("ROW_Export_Conversions")
    hh=read("HH_Asset_Annual")
    firm=read("enterprise_profit")
    fiscal=read("Kernel_ON_Fiscal")
    fiscal=fiscal.loc[fiscal.scope.eq("GENERAL_GOVERNMENT")]
    assert list(v.index)==list(range(2027,2056)),tag
    assert list(f.index)==list(range(2027,2056)),tag
    def check(name,residual):
        limit=1e-8
        error=residual.abs().max(skipna=False)
        checks.append((source,tag,name,error,limit,"PASS" if error<=limit else "FAIL"))
    check("gdp_components",v.gdp_components_residual.dropna())
    check("funding_issue",f.issue-f.hh_issue-f.nfc_issue-f.fin_issue)
    check("row_cash_receipt",f.row_cash_receipt-f.issue)
    check("household_debit",f.hh_cash_debit-f.hh_issue)
    check("nfc_credit_net",f.nfc_cash_credit-f.issue+f.nfc_issue)
    check("row_jpy_bond_counterpart",f.row_bond_face-f.hh_bond_face-f.nfc_bond_face-f.fin_bond_face)
    check("opening_cash_excess",pd.concat([(f[k+"_issue"]-f[k+"_free"]).clip(lower=0) for k in ("hh","nfc","fin")],axis=1).max(axis=1))
    if tag.startswith(("EO_","EOH_","EL_")):
        cap=.008 if tag.startswith("EL_") else .019
        check("hh_issue_cap",(f.hh_issue-cap*v.gdp_nominal.shift(fill_value=600).reindex(f.index)).clip(lower=0))
    check("export_claim_cash_conversion",f.issue-conversion.amount.groupby(level=0).sum().reindex(f.index,fill_value=0))
    check("direct_boj_underwriting",market.boj_underwriting)
    check("government_cash_identity",gov.cash_identity)
    panel=v[["real_gdp_constant_price","gdp_nominal","market_volume_constant_price"]].join(f[["issue","hh_issue","nfc_cash_credit","row_bond_face"]])
    panel=panel.join(c[["operating_cash","investment_self_funds","credit_approval","investment","bank_borrower_capacity","credit_binding"]])
    panel=panel.join(credit[["signed_liquidity_at_screen","capital_ratio"]])
    panel["export_claims"]=read("External_Finance_Annual").closing_export_claim.groupby(level=0).sum()
    panel=panel.join(cash[["pay_ROW","dep_NFC","dep_HH","dep_ROW"]])
    panel=panel.join(market[["fin_actual","boj_underwriting","unraised"]])
    panel=panel.join(gov.loc[gov.account.eq("GOV_CENTRAL_LOCAL_POOL"),["payables_close"]].rename(columns={"payables_close":"gov_unpaid"}))
    panel=panel.join(hh[["cash_receipts","accrual_disposable_income"]])
    panel=panel.join(firm.loc[firm.sector.eq("NFC"),["dividend_declared","explicit_dividend_paid","retention_accrual"]])
    panel=panel.join(fiscal[["debt_close","interest_paid","pb"]])
    panel=panel.join(credit[["facility_draw","facility_borrowing","approved_nfc"]])
    panel["source"]=source
    panel["case"]=tag
    annual.append(panel.reset_index())

for growth in ("GM","G0"):
    for crisis in ("PZ","CP","TW","NA"):
        for policy in ("SQ","F","N3"):
            tag=f"EO_{growth}_{crisis}_P_{policy}"
            audit("Claude_fixed_reaggregated",tag,lambda name:original(tag,name))
for tag in ("E2_GM_CP_P_N3","E2_GM_PZ_P_N3","EL_GM_CP_P_N3","EL_GM_PZ_P_N3",
            "EOH_GM_CP_P_SQ","EOH_GM_CP_P_F","EOH_GM_CP_P_N3"):
    audit("Claude_fixed_reaggregated",tag,lambda name:original(tag,name))
for path in sorted(Path("d-calc/runs").glob("X_*")):
    if not (path/"Kernel_ON_Annual.csv").exists():
        continue
    audit("Work_fixed_environment",path.name[2:],lambda name:pd.read_csv(path/(name+".csv")).set_index("year"))
pd.concat(annual,ignore_index=True).to_csv(root/"D_Annual_Audit.csv",index=False)
pd.DataFrame(checks,columns=["source","case","check","max_residual","tolerance","result"]).to_csv(root/"D_Independent_Checks.csv",index=False)
with (root/"D_Input_Custody.csv").open("w",newline="") as stream:
    w=csv.writer(stream)
    w.writerow(["commit","path","bytes","sha256"])
    w.writerows(inputs)
