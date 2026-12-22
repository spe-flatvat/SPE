"""Collect replayed timing windows and retain fixed policy trajectories."""
import base64
import gzip
import hashlib
import shutil
import json
import re
import sys
from pathlib import Path

import pandas as pd

runs,fixed,out = map(Path,sys.argv[1:])
specs = {"TIME_SQ":("CAP_ON1_SQ_ANCHOR",None,1.),"TIME_F":("CAP_ON1_F_ANCHOR",None,1.),
         "TIME_N3":("CAP_ON1_N3_ANCHOR",None,1.),"TIME_BOTH":("CAP_ON1_N3_BOTH_ANCHOR","BOTH_BASE",1.),
         "TIME_BOTH08":("CAP_ON1_N3_BOTH_ANCHOR","BOTH_SEED08",.8),
         "TIME_BOTH09":("CAP_ON1_N3_BOTH_ANCHOR","BOTH_SEED09",.9)}
prior = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip",low_memory=False)
paths = pd.read_csv(fixed/"Native_Paths.csv",float_precision="round_trip")
branch = pd.read_csv(fixed/"Cases_2041.csv",float_precision="round_trip").set_index("case")
checks=[]
books={k:[] for k in ("Accepted_Timing","NFC_Cash_Sources","Trial_2041","Live_Annual","Credit_Cohorts_Window",
                      "Bank_Reserve_Window","Investment_Delivery_Window","Branches_2041","Accepted_Constraints","NFC_Source_Totals")}
to_append=[]


def read(folder,name):
    return pd.read_csv(folder/(name+".csv"),float_precision="round_trip",low_memory=False)


def check(case,name,value,tol=1e-8):
    v=pd.Series(value,dtype=float).abs()
    checks.append(dict(case=case,check=name,max_abs=v.max(),limit=tol,
                       passed=bool(len(v) and v.notna().all() and v.le(tol).all())))


for case,(ref,branch_id,seed) in specs.items():
    p=runs/case
    a=read(p,"Kernel_ON_Annual").set_index("year")
    assert a.index.tolist()==list(range(2026,2056)),case
    check(case,"fixed GDP anchor",a.loc[2026,["real_gdp","gdp_nominal"]]-[580.,600.],0.)
    t=read(p,"Intraperiod_Accepted").set_index("year")
    assert t.index.tolist()==list(range(2039,2044))
    invoice = read(p,"Intraperiod_NFC_Cash")
    receipts = invoice[invoice.payee.eq("NFC")].copy()
    assert not invoice.duplicated(["year","settlement_row"]).any()
    known = {"consumption":"NPISH_CONSUMPTION","ss_inkind_market_purchases":"SOCIAL_SECURITY_MARKET_PURCHASE",
             "ss_inkind_nonmarket_provision_via_producer_aggregate":"SOCIAL_SECURITY_NONMARKET",
             "production_subsidies":"SUBSIDY","gg_interest_direct_holder":"PROPERTY_INCOME",
             "direct_deposit_interest":"PROPERTY_INCOME","property_income_received":"PROPERTY_INCOME",
             "other_current_transfers_received":"TRANSFER"}
    receipts["detailed_source"] = receipts.item.map(known).fillna(receipts.source)
    buyers = receipts.groupby("year").paid.sum()
    sellers = invoice[invoice.payer.eq("NFC")].groupby("year").paid.sum()
    check(case,"dated NFC inflows",t.nfc_invoice_receipts-buyers)
    check(case,"dated NFC outflows",t.nfc_invoice_disbursements-sellers)
    check(case,"principal due bound",(t.principal_paid_nfc-t.contract_total_due_nfc).clip(lower=0))
    check(case,"repayment funding bound",(t.principal_paid_nfc-t.repayment_funds_nfc).clip(lower=0))
    check(case,"reserve and deposit contributions",t.screen_signed_liquidity-
          (t.opening_free_liquidity+t.screen_reserve_delta-t.liquidity_ratio*t.screen_deposit_delta-t.screen_encumbrance))
    check(case,"R2 funding reconstruction",t.repayment_funds_nfc-t.r2_reconstructed_funds)
    check(case,"cash settlement bounded",(invoice.paid-invoice.accrued).clip(lower=0))
    check(case,"credit execution bounded",(t.credit_executed-t.credit_approved).clip(lower=0))
    j=read(p,"accounting_journal").query("sector=='NFC'").set_index("year").loc[t.index]
    check(case,"NFC cash roll forward",t.closing_nfc_deposit-t.opening_nfc_deposit-j.cash_net-j.repayment_net-j.financing_net)
    bs=read(p,"Balance_Sheets")
    b=bs[bs.instrument.isin(["DEP","LOAN","BOND","FUND"])].groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
    check(case,"annual BS counterpart",b.close_asset-b.close_liability)
    check(case,"no BOP financing",read(p,"Cash_Annual").bop_ca_financed,0.)
    trial=read(p,"Debt_Solver_2041")
    hit=trial[trial.committed.eq(True)]
    assert len(hit)==1
    x=hit.iloc[0]
    check(case,"native 2041 residual",[x.residual])
    check(case,"native 2041 cash residual",[x.cash_residual])
    check(case,"native 2041 expenditure residual",[x.expenditure_residual])
    if branch_id:
        old=branch.loc[branch_id]
        for c,u in (("real_gdp","real_gdp"),("firm_investment","firm_investment"),
                    ("principal_payment_candidate","principal"),("credit_approval","approval")):
            check(case,"fixed representative "+c,[x[c]-old[u]],1e-8)
        assert x.active==old.active
    if seed==1.:
        previous=prior[prior.series.eq(ref)].set_index("year")
        for k in ("real_gdp","gdp_nominal","I_firm","gg_pb","gg_debt","HH_disposable","cash_delivery_household_consumption"):
            published=previous[k].dropna()
            check(case,"fixed reported "+k,a.loc[published.index,k]-published,0.)
    market=read(p,"Government_Market").set_index("year")
    t=t.join(market[["fin_actual","settled","unraised"]].add_prefix("gov_"))
    investment=read(p,"Investment_Price_Annual").set_index("year")
    t=t.join(investment[["replacement","expansion","shortfall","firm_real_financed","firm_real_formation",
                         "firm_real_wanted_replacement","firm_real_wanted_expansion","firm_nominal_replacement_order",
                         "firm_nominal_expansion_order","firm_nominal_identified_undelivered","firm_invoices_cash","firm_invoices_credit"]])
    t=t.join(j[["cash_net","repayment_net","financing_net"]].add_prefix("nfc_ledger_"))
    annual_columns=["real_gdp","gdp_nominal","I_firm","HH_disposable","cash_delivery_household_consumption",
                    "nominal_tax","gg_pb","gg_debt","capacity","capital_close"]
    live=a[annual_columns].copy()
    fiscal=read(p,"Native_Government_Scopes")
    live["uncovered_need"]=fiscal.groupby("year").funding_uncovered.sum()
    credit=read(p,"Credit_Annual").set_index("year")
    live=live.join(credit[["arrears_nfc_close","principal_nfc","approved_nfc","executed_nfc","signed_liquidity_at_screen"]])
    accept=read(p,"Iterations").groupby("year",sort=True).tail(1)
    for key,df in (("Accepted_Timing",t.reset_index()),("NFC_Cash_Sources",invoice),("Trial_2041",trial),
                   ("Live_Annual",live.reset_index()),("Credit_Cohorts_Window",read(p,"Credit_Cohorts").query("year>=2039 and year<=2043 and borrower=='NFC'")),
                   ("Bank_Reserve_Window",read(p,"Bank_Reserve_Entries").query("year>=2039 and year<=2043")),
                   ("Investment_Delivery_Window",read(p,"Trade_Invoices").query("year>=2039 and year<=2043")),
                   ("Branches_2041",hit[["year","active","real_gdp","firm_investment","principal_payment_candidate","credit_approval","residual"]].assign(seed=seed)),
                   ("Accepted_Constraints",accept),
                   ("NFC_Source_Totals",receipts.groupby(["year","detailed_source","payer"],as_index=False)[["accrued","paid"]].sum())):
        books[key].append(df.assign(case=case,fixed_comparator=ref))
    if case=="TIME_BOTH08":
        # The fixed work already reports this native path. Add it only if absent
        # from the comparison, after independently confirming the replay.
        published=paths[paths.case.eq("BOTH_SEED08")].set_index("year").real_gdp.dropna()
        check(case,"fixed path overlap",a.loc[published.index,"real_gdp"]-published)
        for name,group in prior.groupby("series",sort=False):
            path=group.set_index("year").real_gdp
            if path.index.equals(a.index) and (path-a.real_gdp).abs().le(1e-8).all():
                break
        else:
            w=live.copy()
            w["series"],w["comparator"],w["origin"]=case,ref,"TIMING_EXISTING_RULE_REPLAY"
            w["eq_condition"]="2041 seed .8; existing map"
            w["eq_active_2041"]=x.active
            w["eq_residual_2041"]=x.residual
            to_append.append(w.reset_index())

for name,frames in books.items():
    pd.concat(frames,ignore_index=True).to_csv(out/(name+".csv"),index=False)
identities=[]
for label,other,include in (("OFF","TIME_BOTH_OFF",False),("REPEAT","TIME_BOTH_REPEAT",True)):
    def files(run):
        return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (runs/run).glob("*.csv")
                if include or not p.name.startswith("Intraperiod_")}
    left,right=files("TIME_BOTH"),files(other)
    assert len(left)>=60
    for name in sorted(left.keys()|right.keys()):
        identities.append(dict(check=label,file=name,first=left.get(name),second=right.get(name),
                               passed=name in left and left.get(name)==right.get(name)))
ids=pd.DataFrame(identities)
ids.to_csv(out/"Byte_Identity.csv",index=False)

all_data=pd.concat([prior,*to_append],ignore_index=True)
assert len(prior)==3000 and prior.series.nunique()==100
if to_append:
    all_data.to_csv(out/"Annual.csv",index=False)
else:
    shutil.copyfile(fixed/"Annual.csv",out/"Annual.csv")
back=read(out,"Annual")
pd.testing.assert_frame_equal(back.iloc[:3000][prior.columns],prior,check_exact=True,check_dtype=False)
html=(fixed/"Comparison_Standalone.html").read_text()
columns=json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
payload=all_data[columns].to_json(orient="values",double_precision=15,force_ascii=False)
compressed = base64.b64encode(gzip.compress(payload.encode(),mtime=0)).decode()
line = f"const packed='{compressed}';\n"
line += """const raw = Uint8Array.from(atob(packed), char => char.charCodeAt(0));
const unpacked = await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
"""
line += "const data=unpacked.map(row=>Object.fromEntries("+json.dumps(columns,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html,n=re.subn(r"const data=.*?;\n",lambda _:line,html,count=1)
assert n==1
html=html.replace("</header>","<p>期中診断は既存規則を再実行した条件付き比較。期待・契約時点の未同定項目は別台帳に記録。</p></header>",1)
assert gzip.decompress(base64.b64decode(compressed)).decode()==payload
html=html.replace("<script>","<script>\n(async()=>{",1)
html=html.replace("</script>","\n/*UI_VERIFICATION_POINT*/\n})().catch(error => { document.querySelector('header').append(error.message); });\n</script>",1)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=columns).infer_objects(copy=False),back[columns],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
result=pd.DataFrame(checks)
result.to_csv(out/"Checks.csv",index=False)
print(result.groupby("passed").size().to_string())
print(result[~result.passed].to_string(index=False))
print(ids.groupby("check").passed.agg(["sum","count"]).to_string())
print("HTML rows",len(back),"series",back.series.nunique())
assert result.passed.all() and ids.passed.all()
