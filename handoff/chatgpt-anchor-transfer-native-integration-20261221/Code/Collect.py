"""Collect accepted anchor runs as additions to the fixed comparison."""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

runs,fixed,old_runs,out=map(Path,sys.argv[1:])
cases={"SQ_ANCHOR":"SQ_BS","F_ANCHOR":"F_BS","N3_ANCHOR":"N3_BS","N3_BOTH_ANCHOR":"N3_BOTH_BS"}
tests,data,ledger,stocks,scopes,anchor,triples,status,ids,bridges=[],[],[],[],[],[],[],[],[],[]


def read(path,name):
    return pd.read_csv(path/(name+".csv"),float_precision="round_trip")


def check(case,name,error,limit=1e-8):
    vals=pd.Series(error,dtype=float).abs()
    top=vals.max()
    tests.append(dict(series=case,check=name,max_abs=top,limit=limit,
                      passed=bool(len(vals) and vals.notna().all() and top<=limit)))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def match(name,first,second):
    for f in sorted({p.name for p in first.glob("*.csv")}|{p.name for p in second.glob("*.csv")}):
        a,b=digest(first/f),digest(second/f)
        ids.append(dict(comparison=name,file=f,first_sha256=a,second_sha256=b,match=bool(a) and a==b))


def deposit_bridge(path,version,case):
    y=read(path,"Balance_Sheets").query("year==2026 and instrument=='DEP'").set_index("sector")
    y["asset_delta"]=y.close_asset-y.open_asset
    y["liability_delta"]=y.close_liability-y.open_liability
    j=read(path,"accounting_journal").query("year==2026").set_index("sector")
    keys=["SS","SS_PEN","SS_MED","SS_LTC","SS_OTH"]
    j.loc["SS"]=j.reindex(keys).dropna(how="all").sum()
    z=y.join(j[["accrual_net","transformed_net","cash_net","repayment_net","financing_net","noncash_removed","closure_memo_net"]])
    return z.reset_index().assign(series=case,variant=version)


for case,reference in cases.items():
    path=runs/case
    base=old_runs/reference
    if not (path/"Kernel_ON_Annual.csv").is_file():
        status.append(dict(series=case,years=0,last_year=None,status="NO_ANNUAL"))
        continue
    a=read(path,"Kernel_ON_Annual").set_index("year")
    assert a.index.tolist()==list(range(2026,2026+len(a)))
    status.append(dict(series=case,years=len(a),last_year=int(a.index.max()),
                       status="COMPLETE" if len(a)==30 else "PARTIAL"))
    check(case,"2026 GDP anchor",a.loc[2026,["real_gdp","gdp_nominal"]]-[580.,600.],0.)
    trace=read(path,"Anchor_Formation")
    assert len(trace)==1 and trace.year.iloc[0]==2026
    check(case,"2026 transaction formation once",trace.commits-1,0.)
    check(case,"demand allocation replaces remainder",trace.anchor_demand_original-trace.anchor_demand_residual-trace.identified_demand)
    check(case,"one salary accrual",trace.nfc_wage_original-trace.nfc_wage_revised-trace.public_wage)
    check(case,"one employer contribution",trace.nfc_employer_original-trace.nfc_employer_revised-trace.public_employer)
    check(case,"government expenditure allocation",trace.government_outlay_original-trace.government_outlay_residual-trace.identified_demand)
    cash=read(path,"ledger").query("year==2026")
    fixed_cash=read(base,"ledger").query("year==2026")
    other=cash[(cash.payer=="UNID") & (cash.payee=="GOV")]
    check(case,"S1 non-tax cash equals source",other.paid.sum()-trace.non_tax_original)
    check(case,"S1 non-tax accrual equals source",other.accrued.sum()-trace.non_tax_original)
    assert not other.item.str.contains("tax|interest_received").any()
    check(case,"S3a salary delivered once",cash.loc[cash.item.eq("government_cash_wage"),"accrued"].sum()-trace.public_wage)
    check(case,"S3a domestic purchases formed once",cash.loc[cash.item.eq("gov_supplies_via_producer_aggregate"),"accrued"].sum()-trace.public_domestic_supplies)
    check(case,"HH wage claim conserved",
          cash.loc[cash.item.isin(["wage","government_cash_wage"]),"accrued"].sum()-trace.nfc_wage_original)
    check(case,"employer cash claim conserved in accrual",
          cash.loc[cash.item.eq("employer_contribution"),"accrued"].sum()-trace.nfc_employer_original)
    cut=read(path,"noncash").query("year==2026 and item=='demand_remainder_unidentified'")
    check(case,"reduced demand remainder remains noncash",cut.amount.sum()-trace.anchor_demand_residual)
    opening=read(path,"Opening_BS_Native")
    close=opening.query("stage=='2026_CLOSE_SETTLED'").set_index(["sector","instrument"])
    start=opening.query("stage=='2027_OPENING_COMMITTED'").set_index(["sector","instrument"])
    for label in ("model_asset","model_liability"):
        check(case,"committed opening "+label,close[label]-start[label])
    gov=read(path,"Native_Government_Scopes")
    gov_cash=read(path,"Native_Government_Cash")
    check(case,"GOV scope cash balance",gov_cash.cash_identity)
    check(case,"GOV FIN counter position",gov_cash.fin_deposit_counterparty_residual)
    scopes.append(gov.assign(series=case))
    opening.insert(0,"series",case)
    stocks.append(opening)
    anchor.append(trace.assign(series=case))
    # Original unclassified source and resulting cash claim rows. Stable IDs
    # refer to their original order within the model's 2026 stage.
    for version,rows in (("FIXED",fixed_cash),("ANCHOR_DIAGNOSTIC",cash)):
        rows=rows.reset_index(drop=True).assign(transaction_id=lambda x:x.index+1,variant=version,series=case)
        ledger.append(rows)
        def one(keys):
            p,q,item=keys
            qrows=rows[rows.payer.eq(p)&rows.payee.eq(q)]
            if item:
                qrows=qrows[qrows.item.eq(item)]
            return dict(accrued=qrows.accrued.sum(),cash=qrows.paid.sum(),
                        unpaid=qrows.accrued.sum()-qrows.paid.sum())
        for label,keys in (
            ("GOV_TO_UNID",("GOV","UNID","gov_expenditure_unclassified_payee")),
            ("SS_OTH_TO_UNID",("SS_OTH","UNID","ss_inkind_nonmarket_provision_unclassified")),
            ("UNID_TO_GOV_NON_TAX",("UNID","GOV",None))):
            triples.append(dict(series=case,variant=version,flow=label,**one(keys)))
    for b,version in ((path,"ANCHOR_DIAGNOSTIC"),(base,"FIXED")):
        zz=deposit_bridge(b,version,case)
        hh=zz[zz.sector.ne("FIN")]
        check(case,version+" deposit flow identity",hh.asset_delta-hh.cash_net-hh.repayment_net-hh.financing_net)
        check(case,version+" Finn counterpart",[zz.asset_delta.sum()-zz.loc[zz.sector.eq("FIN"),"liability_delta"].sum()])
        bridges.append(zz)

    bs=read(path,"Balance_Sheets")
    stock=bs.set_index(["year","sector","instrument"])
    for instr in ("DEP","LOAN","FUND","BOND"):
        b=bs[bs.instrument.eq(instr)].groupby("year")[["close_asset","close_liability"]].sum()
        check(case,instr+" annual counterpart",b.close_asset-b.close_liability)
    fixed_rows=read(base,"Kernel_ON_Annual").set_index("year")
    check(case,"fixed 2026 government PB",[a.loc[2026,"gg_pb_fixed"]-fixed_rows.loc[2026,"gg_pb_fixed"]])
    u=read(path,"UNID_Native_Annual").set_index("year")
    check(case,"annual UNID cash reconciliation",u.residual)
    check(case,"annual capital roll",a.capital_close-a.capital_open-a.formation_real+a.depreciation_real)
    cols="""real_gdp gdp_nominal capacity HH_cash_resource HH_disposable formation_real I_firm defl
            cash_delivery_household_consumption capital_open capital_close depreciation_real nominal_tax gg_pb gg_debt""".split()
    v=a[cols].copy()
    v["hh_consumption_nominal"]=v.cash_delivery_household_consumption
    v["hh_consumption_real_gdp_price_proxy"]=v.hh_consumption_nominal/v.defl
    p=read(path,"Investment_Price_Annual").set_index("year")
    v=v.join(p[["investment_price","nominal_formation","firm_real_financed","firm_real_formation","replacement","expansion","shortfall"]])
    v["capital_conversion_price"]=v.investment_price
    v.loc[2026,"capital_conversion_price"]=600/580
    v["investment_nominal"]=v.nominal_formation
    v["UNID_deposit_open"]=u.deposit_open
    v["UNID_deposit_close"]=u.deposit_close
    v["UNID_cash_net"]=u.cash_net
    v["UNID_old_cash_net"]=u.cash_old
    v["UNID_financing_net"]=u.financing_net
    v["gov_cash_receipts"]=gov_cash.query("account=='GOV_CENTRAL_LOCAL_POOL'").set_index("year").current_receipts
    v["gov_cash_paid"]=gov_cash.query("account=='GOV_CENTRAL_LOCAL_POOL'").set_index("year").current_disbursements
    v["gov_cash_financing"]=gov_cash.query("account=='GOV_CENTRAL_LOCAL_POOL'").set_index("year").financing_net
    v.loc[2026,"gov_cash_receipts"]=cash.loc[cash.payee.eq("GOV"),"paid"].sum()
    v.loc[2026,"gov_cash_paid"]=cash.loc[cash.payer.eq("GOV"),"paid"].sum()
    nom_anchor=read(path,"accounting_journal").query("year==2026 and sector=='GOV'")
    v.loc[2026,"gov_cash_financing"]=nom_anchor.financing_net.iloc[0]
    v["gov_deposit_close"]=stock.xs(("GOV","DEP"),level=("sector","instrument")).close_asset
    v["ss_deposit_close"]=stock.xs(("SS","DEP"),level=("sector","instrument")).close_asset
    v["fin_deposit_liability_close"]=stock.xs(("FIN","DEP"),level=("sector","instrument")).close_liability
    for s in ("HH","NFC","ROW","GOV","SS","NPISH","UNID","FIN"):
        v[s+"_dep"]=stock.xs((s,"DEP"),level=("sector","instrument")).close_asset
        v[s+"_payables_close"]=a["AP_"+s]
    v["local_surplus_memo"]=gov.query("scope=='LOCAL'").set_index("year").memo_close
    v["uncovered_need"]=gov.groupby("year").funding_uncovered.sum()
    t=read(path,"Tax_Sources")
    for source in ("income_tax","corporate_tax","consumption_tax"):
        sub=t[t.source.eq(source)].groupby("year")[["accrued","cash","unpaid","old_cash"]].sum()
        v=v.join(sub.add_prefix(source+"_"))
    v["origin"]="ANCHOR_TRANSFER_DIAGNOSTIC"
    v["comparator"]=reference
    data.append(v.reset_index().assign(series=case))

pd.DataFrame(status).to_csv(out/"Completion.csv",index=False)
for name,parts in [("Anchor_Fiscal_Rules",anchor),("Anchor_Opening_BS",stocks),("Anchor_Transactions",ledger),
                   ("Anchor_Deposit_and_Financing",bridges),("Government_Scopes",scopes)]:
    pd.concat(parts,ignore_index=True).to_csv(out/(name+".csv"),index=False)
pd.DataFrame(triples).to_csv(out/"Anchor_Three_Transfers.csv",index=False)
match("OFF",runs/"SQ_OFF",old_runs/"SQ_BS")
match("REPRESENTATIVE_REPEAT",runs/"N3_BOTH_ANCHOR",runs/"N3_BOTH_REPEAT")
identity=pd.DataFrame(ids)
identity.to_csv(out/"Byte_Identity.csv",index=False)

prior=read(fixed,"Annual")
assert len(prior)==1170 and prior.groupby("series").size().eq(30).all()
all_data=pd.concat([prior,*data],ignore_index=True)
assert not all_data.duplicated(["series","year"]).any()
all_data.to_csv(out/"Annual.csv",index=False)
back=read(out,"Annual")
pd.testing.assert_frame_equal(prior,back.iloc[:1170][prior.columns],check_exact=True,check_dtype=False)
measures=["real_gdp","gdp_nominal","hh_consumption_nominal","formation_real","HH_cash_resource","nominal_tax","gg_pb",
          "gg_debt","uncovered_need","UNID_deposit_close","gov_deposit_close","ss_deposit_close","fin_deposit_liability_close"]
ik=all_data.set_index(["series","year"])
effects=[]
for case,ref in cases.items():
    if case not in ik.index.get_level_values(0):
        continue
    x=ik.loc[case,measures]-ik.loc[ref,measures]
    effects.append(x.reset_index().assign(series=case,comparator=ref))
pd.concat(effects,ignore_index=True).to_csv(out/"Effects_Annual.csv",index=False)

html=(fixed/"Comparison_Standalone.html").read_text()
old_cols=json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
cols=list(dict.fromkeys([*old_cols,"gov_cash_financing","gov_cash_receipts","gov_cash_paid","SS_payables_close","UNID_payables_close"]))
payload=all_data[cols].to_json(orient="values",double_precision=15,force_ascii=False)
line="const data="+payload+".map(row=>Object.fromEntries("+json.dumps(cols,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html,n=re.subn(r"const data=.*?;\n",lambda _:line,html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>", """<header><h1>SPE 2026年基準年取引形成の限定改善</h1>
<p>2026–2055年、C−0.5%平時。固定39系列とS1・S3a限定診断。単位は兆円。UNIDの保有主体は未同定。</p>
<p>消費の実質値はGDP価格代理。欠損は「—」。</p></header>""",html,count=1,flags=re.DOTALL)
html=html.replace("data.find(r=>r.origin==='OPENING_BS_NATIVE')","data.find(r=>r.origin==='ANCHOR_TRANSFER_DIAGNOSTIC')")
html=html.replace("const names={","const names={gov_cash_financing:'GOV現金財務純額',SS_payables_close:'社保未払',UNID_payables_close:'UNID未払',")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=cols).fillna(float("nan")),back[cols],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
c=pd.DataFrame(tests)
c.to_csv(out/"Checks.csv",index=False)
print("HTML/CSV",len(all_data),"rows;",int(c.passed.sum()),"/",len(c),"checks")
print(c[~c.passed].to_string(index=False))
print(identity.groupby("comparison").match.agg(["sum","count"]).to_string())
