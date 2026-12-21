"""Collect native opening, anchor flow lineage, and retained 35-series comparison."""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

runs,fixed,previous,out=map(Path,sys.argv[1:])
cases={"SQ_BS":"SQ_GOV","F_BS":"F_GOV","N3_BS":"N3_GOV","N3_BOTH_BS":"N3_BOTH_GOV"}
SCOPE=("SS_PEN","SS_MED","SS_LTC","SS_OTH","SS")
INSTR=("DEP","LOAN","BOND","FUND","OTHER")
NEW=("Opening_BS_Native.csv","Opening_Counterpart_Checks.csv","UNID_Native_Annual.csv","UNID_Native_2026_Events.csv")
checks,annuals,snapshots,counterparts,stocks,unids,events,transitions,identities,status,fiscals=[],[],[],[],[],[],[],[],[],[],[]


def rd(folder,name):
    return pd.read_csv(folder/(name+".csv"),float_precision="round_trip")


def check(case,name,residual,tol=1e-8):
    v=pd.Series(residual,dtype=float).abs()
    maximum=v.max()
    checks.append(dict(series=case,test=name,maximum=maximum,tolerance=tol,
                       passed=bool(len(v) and v.notna().all() and maximum<=tol)))


def match(name,l,r,exclude=()):
    for f in sorted(({p.name for p in l.glob("*.csv")}|{p.name for p in r.glob("*.csv")})-set(exclude)):
        sha=[hashlib.sha256((b/f).read_bytes()).hexdigest() if (b/f).is_file() else None for b in (l,r)]
        identities.append(dict(check=name,path=f,first_sha256=sha[0],other_sha256=sha[1],
                               match=bool(sha[0]) and sha[0]==sha[1]))


def by_sector(journal):
    j=journal.groupby("sector").sum(numeric_only=True)
    ss=j.reindex(SCOPE).dropna(how="all").sum()
    j.loc["SS"]=ss
    return j


obs=pd.read_csv(out/"Observed_Opening_Cells.csv")
observed=obs.loc[obs.use.eq("VERIFY_EXISTING_MAPPING")].set_index(["sector","instrument","side"])
observations=[]
for case,ref in cases.items():
    folder=runs/case
    if not (folder/"Kernel_ON_Annual.csv").exists():
        status.append(dict(series=case,years=0,last_year=None,status="NO_ANNUAL"))
        continue
    a=rd(folder,"Kernel_ON_Annual").set_index("year")
    years=a.index.tolist()
    assert years==list(range(2026,2026+len(years)))
    status.append(dict(series=case,years=len(years),last_year=years[-1],status="COMPLETE" if len(years)==30 else "PARTIAL"))
    bs=rd(folder,"Balance_Sheets")
    filtered=bs[bs.instrument.isin(INSTR)].copy()
    assert len(filtered)==len(years)*45 and not filtered.duplicated(["year","sector","instrument"]).any()
    p=filtered.sort_values("year")
    first=p.groupby(["sector","instrument"])
    for side in ("asset","liability"):
        stock_diff=p["open_"+side]-first["close_"+side].shift()
        check(case,"opening stock roll "+side,stock_diff[p.year.gt(2026)])
    for instr in INSTR[:-1]:
        for stage in ("open","close"):
            t=p[p.instrument.eq(instr)].groupby("year")[[stage+"_asset",stage+"_liability"]].sum()
            check(case,f"counterpart {instr} {stage}",t.iloc[:,0]-t.iloc[:,1])
    check(case,"fixed anchor",a.loc[2026,["real_gdp","gdp_nominal"]]-[580,600],0)
    native=rd(folder,"Opening_BS_Native")
    for stage,column,yr in [("2026_OPEN_POST_EXISTING_MAPPING","open",2026),
                           ("2026_CLOSE_SETTLED","close",2026),("2027_OPENING_COMMITTED","open",2027)]:
        if yr not in years:
            continue
        q=native[native.stage.eq(stage)].set_index(["sector","instrument"])
        k=filtered[filtered.year.eq(yr)].set_index(["sector","instrument"])
        for side in ("asset","liability"):
            check(case,f"native snapshot {stage} {side}",q["model_"+side]-k[column+"_"+side])
    c=rd(folder,"Opening_Counterpart_Checks")
    assert c.loc[c.type.eq("INSTRUMENT") & c.key.eq("OTHER"),"value"].isna().all()
    assert native.loc[native.instrument.eq("OTHER"),"attributed_liability"].isna().all()
    opening=native[native.stage.eq("2026_OPEN_POST_EXISTING_MAPPING")].set_index(["sector","instrument"])
    for (sector,instrument,side), source in observed.iterrows():
        value=opening.loc[(sector,instrument),"model_"+side]
        check(case, "observed opening "+sector+" "+instrument, [value-source.value_trn],6e-5)
        observations.append(dict(series=case,sector=sector,instrument=instrument,side=side,
                                 observed_date=source.observed_date,sheet=source.sheet,cell=source.cell,
                                 observed=source.value_trn,model_open=value,residual=value-source.value_trn))
    u=rd(folder,"UNID_Native_Annual").set_index("year")
    assert u.index.tolist()==years
    check(case,"native UNID cash balance",u.residual)
    check(case,"native UNID direct flow carry",u.deposit_close.shift().iloc[1:]-u.deposit_open.iloc[1:])
    cash=rd(folder,"accounting_journal").query("year==2026")
    j=by_sector(cash)
    dep=filtered.query("year==2026 and instrument=='DEP'").set_index("sector")
    flows=dep[["open_asset","close_asset","open_liability","close_liability"]].join(
        j[["accrual_net","transformed_net","cash_net","repayment_net","financing_net","noncash_removed","closure_memo_net"]])
    pre=native.query("stage=='2026_PRE_CLEAR_ACCRUAL' and instrument=='DEP'").set_index("sector")
    flows["pre_clear_asset"]=pre.model_asset
    flows["pre_clear_liability"]=pre.model_liability
    flows["deposit_asset_change"]=flows.close_asset-flows.open_asset
    flows["deposit_liability_change"]=flows.close_liability-flows.open_liability
    real=flows.drop(index="FIN")
    check(case,"anchor holder cash flow",real.deposit_asset_change-real.cash_net-real.repayment_net-real.financing_net)
    check(case,"anchor aggregate deposit liability movement",[flows.deposit_asset_change.sum()-flows.loc["FIN","deposit_liability_change"]])
    e=rd(folder,"UNID_Native_2026_Events")
    labels={
        "demand_remainder_unidentified":("Demand accounts remainder","spe_agents/model.py:123; CashBridge.py:95","ANCHOR_ACCRUAL_NONCASH"),
        "imputed_contribution_unclassified_payer":("Imputed contribution; payer not identified","spe_agents/model.py; CashBridge.py:91","NONCASH"),
        "ss_inkind_nonmarket_provision_unclassified":("Non-market social benefits; actual cash recipient unknown","spe_agents/model.py; fce.py:_split_ss","MODEL_CASH_UNIDENTIFIED"),
        "gov_expenditure_unclassified_payee":("Government outlays without identified payee","spe_agents/model.py:117; fce.py:_transform","PARTIAL_EXISTING_RULE"),
        "other_revenue_unclassified_payer":("Government receipts; payer not identified","spe_agents/model.py; CashBridge.py","MODEL_CASH_UNIDENTIFIED"),
        "gov_social_assistance_cash_identified":("Existing social assistance allocation to households","inputs.py:unid_ident_factory; fce.py:_transform","EXISTING_GDP_SCALED_ALLOCATION"),
        "gov_current_transfer_abroad_identified":("Existing current transfer abroad allocation","inputs.py:unid_ident_factory; fce.py:_transform","EXISTING_GDP_SCALED_ALLOCATION")
    }
    assert set(e.item)<=labels.keys()
    for i,k in enumerate(("purpose","code_location","evidence")):
        e[k]=e.item.map({item:v[i] for item,v in labels.items()})
    e["unid_sign"]=e.payee.eq("UNID").astype(int)-e.payer.eq("UNID").astype(int)
    e["unid_cash_net"]=e.unid_sign*e.cash
    anchor = e[e.stage.eq("NATIVE_ACCRUAL")].groupby("item").amount.sum()
    govsplit=e[e.stage.eq("FCE_CASH") & e.item.isin(["gov_expenditure_unclassified_payee",
                "gov_social_assistance_cash_identified","gov_current_transfer_abroad_identified"])]
    check(case,"existing government counterparty allocation conservation",[
        govsplit.amount.sum()-anchor["gov_expenditure_unclassified_payee"]])
    check(case,"UNID anchor settled transaction IDs reconcile",[
        e.loc[e.stage.eq("FCE_CASH"),"unid_cash_net"].sum()-u.loc[2026,"cash_net"]])
    e["attribution_change_this_delivery"]="NONE"
    transitions.append(flows.reset_index().assign(series=case))
    snapshots.append(native.assign(series=case))
    counterparts.append(c.assign(series=case))
    stocks.append(filtered.assign(series=case))
    unids.append(u.reset_index().assign(series=case))
    events.append(e.assign(series=case))

    f=rd(folder,"Financial_Movements").query("year==2026")
    fiscals.append(f.assign(series=case))
    v=a[["real_gdp","gdp_nominal","capacity","HH_cash_resource","HH_disposable","cash_delivery_household_consumption",
         "formation_real","I_firm","capital_open","capital_close","depreciation_real","defl","gg_pb","gg_debt","nominal_tax"]].copy()
    v["hh_consumption_nominal"]=v.cash_delivery_household_consumption
    v["hh_consumption_real_gdp_price_proxy"]=v.hh_consumption_nominal/v.defl
    i=rd(folder,"Investment_Price_Annual").set_index("year")
    v=v.join(i[["investment_price","nominal_formation","firm_real_financed","firm_real_formation","replacement","expansion","shortfall"]])
    v["capital_conversion_price"]=v.investment_price
    v.loc[2026,"capital_conversion_price"]=600/580
    v["investment_nominal"]=v.nominal_formation
    v["UNID_deposit_open"]=u.deposit_open
    v["UNID_deposit_close"]=u.deposit_close
    v["UNID_cash_net"]=u.cash_net
    v["UNID_old_cash_net"]=u.cash_old
    v["UNID_financing_net"]=u.financing_net
    fiscal=rd(folder,"Native_Government_Scopes")
    v["uncovered_need"]=fiscal.groupby("year").funding_uncovered.sum()
    v["local_surplus_memo"]=fiscal.query("scope=='LOCAL'").set_index("year").memo_close
    v["fiscal_assets_close"]=fiscal.groupby("year").assets_close.sum()
    for sector in ("HH","NFC","GOV","SS","FIN","ROW","NPISH","UNID"):
        s=filtered[filtered.sector.eq(sector)]
        for instr,side,label in [("DEP","asset","dep"),("LOAN","asset","loan_asset"),
                                ("LOAN","liability","loan_liability"),("BOND","asset","bond_asset"),
                                ("BOND","liability","bond_liability"),("FUND","asset","insurance_pension_asset"),
                                ("FUND","liability","insurance_pension_liability")]:
            v[sector+"_"+label]=s[s.instrument.eq(instr)].set_index("year")["close_"+side]
        v[sector+"_payables_close"]=a["AP_"+sector]
    v["gov_deposit_close"]=v.GOV_dep
    v["ss_deposit_close"]=v.SS_dep
    v["fin_deposit_liability_close"]=filtered.query("sector=='FIN' and instrument=='DEP'").set_index("year").close_liability
    tax=rd(folder,"Tax_Sources")
    for source in ("income_tax","consumption_tax","corporate_tax"):
        x=tax[tax.source.eq(source)].groupby("year")[["accrued","cash","unpaid","old_cash"]].sum()
        v=v.join(x.add_prefix(source+"_"))
    guard=rd(folder,"Native_Government_Cash")
    check(case,"government-scope cash consistency",guard.cash_identity)
    check(case,"government-scope FIN counterparty",guard.fin_deposit_counterparty_residual)
    v["origin"]="OPENING_BS_NATIVE"
    v["comparator"]=ref
    annuals.append(v.reset_index().assign(series=case))
    match(case+" vs fixed native",folder,previous/ref,NEW)

for prefix,l,r in [("OFF",runs/"SQ_OFF",previous/"SQ_GOV"),
                   ("REPRESENTATIVE_REPEAT",runs/"N3_BOTH_BS",runs/"N3_BOTH_REPEAT")]:
    match(prefix,l,r)
ids=pd.DataFrame(identities)
ids.to_csv(out/"Byte_Identity.csv",index=False)
pd.DataFrame(status).to_csv(out/"Completion.csv",index=False)
pd.DataFrame(observations).to_csv(out/"Observed_Model_Opening_Match.csv",index=False)
for name,groups in [("Opening_BS",snapshots),("Opening_Counterpart",counterparts),("Sector_Stocks_Annual",stocks),
                    ("UNID_Annual",unids),("UNID_2026_Transactions",events),("Opening_Deposit_Transition",transitions),
                    ("Anchor_Financing",fiscals)]:
    pd.concat(groups,ignore_index=True).to_csv(out/(name+".csv"),index=False)

old=rd(fixed,"Annual")
assert len(old)==1050 and old.groupby("series").size().eq(30).all()
data=pd.concat([old,*annuals],ignore_index=True)
data.to_csv(out/"Annual.csv",index=False)
back=rd(out,"Annual")
pd.testing.assert_frame_equal(old,back.iloc[:1050][old.columns],check_dtype=False,check_exact=True)
assert not data.duplicated(["series","year"]).any()
metrics=["real_gdp","gdp_nominal","formation_real","hh_consumption_nominal","investment_price",
         "nominal_tax","gg_pb","gg_debt","uncovered_need","gov_deposit_close","fin_deposit_liability_close"]
indexed=data.set_index(["series","year"])
differences=[]
for case,ref in cases.items():
    if case in indexed.index.get_level_values(0):
        d=indexed.loc[case,metrics]-indexed.loc[ref,metrics]
        differences.append(d.reset_index().assign(series=case,comparator=ref))
pd.concat(differences,ignore_index=True).to_csv(out/"Effects_Annual.csv",index=False)
html=(fixed/"Comparison_Standalone.html").read_text()
old_cols=json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
new_cols=["UNID_deposit_open","UNID_deposit_close","UNID_cash_net","UNID_old_cash_net","UNID_financing_net",
          "HH_loan_liability","NFC_loan_liability","FIN_loan_asset","HH_insurance_pension_asset",
          "FIN_insurance_pension_liability","GOV_bond_liability","SS_bond_asset","ROW_dep","NPISH_dep"]
cols=list(dict.fromkeys([*old_cols,*new_cols]))
payload=data[cols].to_json(orient="values",double_precision=15,force_ascii=False)
line="const data="+payload+".map(row=>Object.fromEntries("+json.dumps(cols,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html,n=re.subn(r"const data=.*?;\n",lambda _:line,html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>", """<header><h1>SPE 基準年移行・共通期首BS・UNID資金</h1>
<p>2026–2055年、C−0.5%平時。固定35系列と期首BS／UNID追跡の4系列。金額は兆円。UNIDの保有主体は未同定。</p>
<p>消費の実質値はGDP価格代理。欠損は「—」。</p></header>""",html,count=1,flags=re.DOTALL)
html=html.replace("data.find(r=>r.origin==='GOV_FUNDS_NATIVE')","data.find(r=>r.origin==='OPENING_BS_NATIVE')")
html=html.replace("const names={","const names={UNID_deposit_close:'UNID預金期末',UNID_deposit_open:'UNID預金期首',UNID_cash_net:'UNID当年現金純額',UNID_old_cash_net:'UNID旧債現金純額',UNID_financing_net:'UNID財務純額',HH_loan_liability:'家計貸出負債代理',NFC_loan_liability:'非金融法人借入残高',FIN_loan_asset:'金融部門貸出資産',HH_insurance_pension_asset:'家計保険・年金',FIN_insurance_pension_liability:'金融部門保険・年金負債',GOV_bond_liability:'政府債券負債',")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=cols).fillna(float("nan")),back[cols],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
proof=pd.DataFrame(checks)
proof.to_csv(out/"Checks.csv",index=False)
print("HTML/CSV",len(data),"rows;",int(proof.passed.sum()),"/",len(proof),"checks")
print(proof[~proof.passed].to_string(index=False))
print(ids.groupby("check").match.agg(["sum","count"]).to_string())
