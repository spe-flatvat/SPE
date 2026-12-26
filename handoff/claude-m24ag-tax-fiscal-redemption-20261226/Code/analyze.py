#!/usr/bin/env python3
"""M24ag analysis. usage: python3 -I -B analyze.py RUNS_DIR OUT_DIR
RUNS_DIR holds X_<tag>/ for the M24ag runs (AG_*) and the M24af / M24ae reference runs (AF_CN, AF_NI, AE_SNV, AF_CNIH)."""
import sys, os, hashlib
from pathlib import Path
import numpy as np, pandas as pd

RUNS, OUT = Path(sys.argv[1]), Path(sys.argv[2])
(OUT/"Data").mkdir(parents=True, exist_ok=True); (OUT/"Results").mkdir(parents=True, exist_ok=True)
IDX = pd.RangeIndex(2027, 2056)
CASES = {  # case: (tag, policy, label)
 "SQ_fix": ("AG_OFFQ","SQ","M24af固定構成（切替OFF）"), "F_fix": ("AG_OFFF","F","同上"), "N3_fix": ("AG_OFFN","N3","同上"),
 "SQ_M1": ("AG_RQ1","SQ","共通償還M1"), "F_M1": ("AG_RF1","F","共通償還M1"),
 "N3_M1": ("AG_RN1","N3","共通償還M1"), "N3_M3": ("AG_RN3","N3","共通償還M3（感度）"),
 "N3_C20": ("AG_C20","N3","法人実効20%（感度）"), "N3_CST": ("AG_CST","N3","法人14.66%（感度）"),
 "N3_C20_M1": ("AG_N20R","N3","法人実効20%＋M1"), "N3_CST_M1": ("AG_NSTR","N3","法人14.66%＋M1")}
BASE = {"SQ":"SQ_fix","F":"F_fix","N3":"N3_fix"}

def rd(tag, name):
    p = RUNS/("X_"+tag)/name
    return pd.read_csv(p) if p.exists() else None
def col(d, n):
    if d is None or n not in d: return pd.Series(0.0, index=IDX)
    return d[n].reindex(IDX).fillna(0.0)

ANN, RED, DEBT = {}, [], []
for c, (t, pol, lab) in CASES.items():
    k = rd(t,"Kernel_ON_Annual.csv").set_index("year"); v = rd(t,"Volume_Measure_Annual.csv").set_index("year")
    fs = rd(t,"Fiscal_Source_Components.csv").groupby("year").sum(numeric_only=True)
    cash = rd(t,"Cash_Annual.csv").set_index("year"); cr = rd(t,"Credit_Annual.csv").set_index("year")
    kf = rd(t,"Kernel_ON_Fiscal.csv")
    sc = {s: kf[kf.scope==s].set_index("year") for s in ("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")}
    gc = rd(t,"Native_Government_Cash.csv"); gc = gc[gc.account=="GOV_CENTRAL_LOCAL_POOL"].set_index("year")
    pub = rd(t,"Public_SS_Annual.csv").groupby("year")[["cash_benefits_accrued","in_kind_accrued"]].sum()
    reb = rd(t,"Rebate_Ledger.csv"); reb = None if reb is None or not len(reb) else reb.set_index("year")
    sr = rd(t,"Surplus_Redemption_Annual.csv"); sr = None if sr is None else sr.set_index("year")
    a = pd.DataFrame(index=IDX); a.index.name="year"; a.insert(0,"case",c); a.insert(1,"policy",pol)
    a["nominal_gdp"]=col(v,"gdp_nominal"); a["real_gdp_constant_price"]=col(v,"real_gdp_constant_price")
    a["consumption_nominal"]=col(v,"market_consumption_nominal"); a["consumption_volume"]=col(v,"market_volume_constant_price")
    a["hh_cash_disposable"]=col(k,"HH_disposable"); a["hh_deposit_end"]=col(k,"DEP_HH")
    for n in ("income_tax","consumption_tax","corporate_tax","other_tax","social_contributions"): a[n+"_accrued"]=col(fs,n)
    a["social_cash_benefits"]=col(pub,"cash_benefits_accrued"); a["social_in_kind_benefits"]=col(pub,"in_kind_accrued")
    a["public_transfer_to_social_security"]=col(fs,"transfer_in"); a["rebate_paid"]=col(reb,"paid")
    a["gov_cash_receipts"]=col(gc,"current_receipts"); a["gov_cash_disbursements"]=col(gc,"current_disbursements")
    a["gov_financing_cash"]=col(gc,"financing_net"); a["gov_deposit_end"]=col(gc,"deposits_close")
    a["gov_unpaid_end"]=col(gc,"payables_close")
    gg = sc["GENERAL_GOVERNMENT"]
    a["debt_gross_general"]=col(gg,"debt_close")
    for s,n in (("CENTRAL","central"),("LOCAL","local"),("SOCIAL_SECURITY","social_security")): a["debt_"+n]=col(sc[s],"debt_close")
    a["debt_net_of_gov_deposit"]=a["debt_gross_general"]-a["gov_deposit_end"]
    # the GENERAL_GOVERNMENT row carries no issuance / redemption columns: sum the three scopes
    a["bond_new_issuance"]=sum(col(sc[x],"net_issuance") for x in ("CENTRAL","LOCAL","SOCIAL_SECURITY"))
    a["bond_redemption_from_cash"]=sum(col(sc[x],"net_redemption") for x in ("CENTRAL","LOCAL","SOCIAL_SECURITY"))
    opening = col(sc["CENTRAL"],"debt_open")+col(sc["LOCAL"],"debt_open")
    a["bond_maturing_at_assumed_share"]=opening*135.8/1145.4
    a["bond_refunded"]=a["bond_maturing_at_assumed_share"]-a["bond_redemption_from_cash"]
    a["interest_paid_general"]=col(gg,"interest_paid")
    a["nfc_deposit_end"]=col(k,"DEP_NFC"); a["firm_investment_nominal"]=col(k,"I_firm"); a["nfc_credit_approved"]=col(cr,"approved_nfc")
    a["capital_close"]=col(k,"capital_close"); a["capacity"]=col(k,"capacity"); a["employed_persons"]=col(k,"labor")
    a["row_unpaid_payable_end"]=col(cash,"pay_ROW"); a["row_deposit_end"]=col(k,"DEP_ROW")
    a["unpaid_all_sectors_end"]=col(cash,"payables_close")
    a["iterations"]=col(cash,"iterations")
    a["tax4_over_gdp"]=(a.income_tax_accrued+a.consumption_tax_accrued+a.corporate_tax_accrued+a.other_tax_accrued)/a.nominal_gdp
    ANN[c]=a
    if sr is not None:
        r=sr.reset_index(); r.insert(0,"case",c); RED.append(r)

ann = pd.concat(ANN.values()).reset_index()
ann.to_csv(OUT/"Data/Annual_Compare.csv", index=False, float_format="%.6f")
pd.concat(RED).to_csv(OUT/"Data/Redemption_Ledger.csv", index=False, float_format="%.9f")

FLOW = ["nominal_gdp","real_gdp_constant_price","consumption_nominal","consumption_volume","hh_cash_disposable","income_tax_accrued",
 "consumption_tax_accrued","corporate_tax_accrued","other_tax_accrued","social_contributions_accrued","social_cash_benefits",
 "social_in_kind_benefits","public_transfer_to_social_security","rebate_paid","gov_cash_receipts","gov_cash_disbursements",
 "bond_new_issuance","bond_redemption_from_cash","bond_refunded","interest_paid_general","firm_investment_nominal"]
STOCK = ["hh_deposit_end","gov_deposit_end","gov_unpaid_end","debt_gross_general","debt_central","debt_local","debt_social_security",
 "debt_net_of_gov_deposit","nfc_deposit_end","nfc_credit_approved","capital_close","employed_persons","row_unpaid_payable_end","unpaid_all_sectors_end","tax4_over_gdp"]
rows=[]
for c,a in ANN.items():
    b=ANN[BASE[CASES[c][1]]]
    for m in FLOW+STOCK:
        for per in (2045,2055)+(("cum_2027_2055",) if m in FLOW else ()):
            x=a[m].sum() if per=="cum_2027_2055" else a[m][per]; y=b[m].sum() if per=="cum_2027_2055" else b[m][per]
            rows.append(dict(case=c,label=CASES[c][2],metric=m,period=per,value=x,diff_vs_same_policy_fixed=x-y))
pd.DataFrame(rows).to_csv(OUT/"Data/Summary.csv", index=False, float_format="%.6f")

# ---- tax base ledger (N3 personal tax, corporate) ----
tb=[]
for c,(t,pol,lab) in CASES.items():
    p=rd(t,"Personal_Tax.csv"); p=p[p.year>=2027]
    p.insert(0,"case",c); tb.append(p)
pd.concat(tb).to_csv(OUT/"Data/Personal_Tax_Base.csv",index=False,float_format="%.6f")
tb=[]
for c,(t,pol,lab) in CASES.items():
    d=rd(t,"Corporate_Tax_Diagnostic.csv")
    g=d[["year","sector","profit_proxy","taxable_proxy","tax_total","central","local","lost","carry_in","carry_out"]].copy()
    g.insert(0,"case",c)
    g["effective_rate_on_positive_profit"]=np.where(g.profit_proxy>0,(g.central+g.local)/g.profit_proxy.where(g.profit_proxy>0),np.nan)
    tb.append(g)
pd.concat(tb).to_csv(OUT/"Data/Corporate_Tax_Base.csv",index=False,float_format="%.6f")

# ---- decompositions (cumulative 2027-55) ----
def flows(tag, who):
    d=rd(tag,"ledger.csv"); d=d[d.year>=2027]; r=rd(tag,"repayments.csv"); r=r[r.year>=2027]
    out={}
    for side,key,sign in (("payee","in",1),("payer","out",-1)):
        for item,g in d[d[side]==who].groupby("item"):
            out[(key,item)]=[sign*g.paid.sum(), (g.accrued-g.paid).sum()]
        for item,g in r[r[side]==who].groupby("item"):
            out.setdefault((key,item),[0.,0.]); out[(key,item)][0]+=sign*g.paid.sum(); out[(key,item)][1]-=g.paid.sum()
    return out
def dep_change(tag, who):
    b=rd(tag,"Balance_Sheets.csv"); b=b[(b.year>=2027)&(b.sector==who)&(b.instrument=="DEP")]
    return b.flow.sum()
PAIRS=[("所得課税の効果（非課税分離後）","AF_CN","AG_OFFN"),("所得課税の効果（分離前）","AE_SNV","AF_NI"),
       ("非課税分離の効果（課税前）","AE_SNV","AF_CN"),("合計（M24ae→M24af固定）","AE_SNV","AG_OFFN"),
       ("共通償還M1の効果","AG_OFFN","AG_RN1"),("法人実効20%の効果","AG_OFFN","AG_C20"),("法人14.66%の効果","AG_OFFN","AG_CST")]
hh,row=[],[]
for lab,x,y in PAIRS:
    for who,sink in (("HH",hh),("ROW",row)):
        A,B=flows(x,who),flows(y,who)
        for key in sorted(set(A)|set(B)):
            p,q=A.get(key,[0.,0.]),B.get(key,[0.,0.])
            sink.append(dict(comparison=lab,base=x,case=y,side=key[0],item=key[1],cash_effect_on_deposit=q[0]-p[0],unpaid_accrual_change=q[1]-p[1]))
        cash=sum(v[0] for v in B.values())-sum(v[0] for v in A.values()); total=dep_change(y,who)-dep_change(x,who)
        sink.append(dict(comparison=lab,base=x,case=y,side="other",item="資産取引・清算その他（台帳の支払以外）",cash_effect_on_deposit=total-cash,unpaid_accrual_change=0.))
        sink.append(dict(comparison=lab,base=x,case=y,side="total",item="預金フロー累計の差",cash_effect_on_deposit=total,
                         unpaid_accrual_change=sum(v[1] for v in B.values())-sum(v[1] for v in A.values())))
pd.DataFrame(hh).to_csv(OUT/"Data/Decomposition_Household_Cash.csv",index=False,float_format="%.6f")
pd.DataFrame(row).to_csv(OUT/"Data/Decomposition_ROW.csv",index=False,float_format="%.6f")

# ---- checks ----
CHK=[]
def chk(i,desc,ok,detail): CHK.append(dict(id=i,check=desc,result="PASS" if ok else "FAIL",detail=detail))
def hashes(tag):
    d=RUNS/("X_"+tag); r={}
    for p in d.rglob("*.csv"): r[str(p.relative_to(d))]=hashlib.sha256(p.read_bytes()).hexdigest()
    return r
for i,(x,y) in enumerate((("AF_CQ","AG_OFFQ"),("AF_CF","AG_OFFF"),("AF_CNI","AG_OFFN")),1):
    a,b=hashes(x),hashes(y)
    chk(f"C0{i}",f"新切替OFFは{x}と全CSVバイト一致",a==b and len(a)>0,f"{len(a)} files")
for i,(x,y) in enumerate((("AG_OFFQ","AG_RQ1"),("AG_OFFF","AG_RF1")),4):
    a,b=hashes(x),hashes(y); extra=sorted(set(b)-set(a))
    red=ANN["SQ_M1" if i==4 else "F_M1"].bond_redemption_from_cash.abs().max()
    chk(f"C0{i}","SQ/Fは償還切替ONでも償還0・共通CSV一致",all(a[k]==b[k] for k in a) and extra==["Surplus_Redemption_Annual.csv"] and red<=1e-8,f"max redemption {red:.3g}")
reds=pd.concat(RED)
n3=reds[reds.policy=="N3"]
gap=(n3.debt_close_general-n3.ledger_bond_liability).abs().max()
chk("C06","財政の国・地方債務と台帳の国債負債が一致",gap<=1e-8,f"max gap {gap:.3g}")
g=(reds.paid-reds.redemption).abs().max(); chk("C07","台帳の支払額＝償還予定額",g<=1e-8,f"{g:.3g}")
over=(reds.redemption-reds.redeemable).max(); om=(reds.redemption-reds.maturing).max()
chk("C08","償還は使える現金と満期額を超えない（早期償還なし）",over<=1e-8 and om<=1e-8,f"{over:.3g} / {om:.3g}")
m=min(a.gov_deposit_end.min() for a in ANN.values()); chk("C09","政府預金は負にならない",m>=-1e-8,f"min {m:.6g}")
# C10: first written as "government unpaid = 0 in the N3 redemption cases" (kept below as C10_first). It FAILed because unpaid claims
# already exist without any redemption (SQ / F every year; N3 14.66% corporate case in 2027-28).  The revised C10 compares with the twin case.
u=max(ANN[c].gov_unpaid_end.abs().max() for c in ("N3_M1","N3_M3","N3_C20_M1","N3_CST_M1"))
chk("C10_first","（当初の式・事後に不適切と判明）N3償還ケースの政府未払が全年0",u<=1e-8,f"max {u:.3g}。原因は法人14.66%ケースの2027–28年の未払で、償還前から同じ")
TW=(("SQ_M1","SQ_fix"),("F_M1","F_fix"),("N3_M1","N3_fix"),("N3_M3","N3_fix"),("N3_C20_M1","N3_C20"),("N3_CST_M1","N3_CST"))
u=max((ANN[a].gov_unpaid_end-ANN[b].gov_unpaid_end).max() for a,b in TW); chk("C10","償還を入れても政府の未払は対照ケースより増えない（事後に定式化）",u<=1e-8,f"max increase {u:.3g}")
worst=0.
for c,(t,pol,lab) in CASES.items():
    kf=rd(t,"Kernel_ON_Fiscal.csv")
    r=(kf.debt_close-kf.debt_open)-(kf.net_issuance-kf.net_redemption); worst=max(worst,r.abs().max())
chk("C11","債務増減＝新規発行−償還（全区分・全年）",worst<=1e-8,f"max {worst:.3g}")
worst=0.
for c,(t,pol,lab) in CASES.items():
    gc=rd(t,"Native_Government_Cash.csv")
    worst=max(worst,gc.cash_identity.abs().max(),gc.fin_deposit_counterparty_residual.abs().max())
chk("C12","政府の現金恒等式と銀行の預金負債の一致",worst<=1e-8,f"max {worst:.3g}")
it=max(a.iterations.max() for a in ANN.values()); chk("C13","反復回数は上限1800以内",it<=1800,f"max {it:.0f}")
worst=0.
for c,(t,pol,lab) in CASES.items():
    p=rd(t,"Personal_Tax.csv"); p=p[p.year>=2027]
    fs=rd(t,"Fiscal_Source_Components.csv").groupby("year").income_tax.sum()
    worst=max(worst,(p.set_index("year").target-fs.reindex(p.year)).abs().max())
    if pol=="N3":
        worst=max(worst,(p.displaced-p.common*p.transition*p.coverage).abs().max())
        worst=max(worst,(p.target-(p.common-p.displaced+p[["n3_WAGE","n3_BUSINESS","n3_FIN"]].sum(axis=1))).abs().max())
chk("C14","所得税＝(既存−置換分)＋N3分で二重課税がない",worst<=1e-6,f"max {worst:.3g}")
worst=0.; want={"N3_C20":.20,"N3_C20_M1":.20,"N3_CST":.218*20/29.74,"N3_CST_M1":.218*20/29.74}
for c,(t,pol,lab) in CASES.items():
    d=rd(t,"Corporate_Tax_Diagnostic.csv"); r=want.get(c,.218)
    worst=max(worst,(d.central+d.local-d.profit_proxy.clip(lower=0)*r).abs().max(),(d.tax_total-d.central).abs().max())
chk("C15","国税分＋地方税分＝正の利益×指定率（N3感度以外は21.8%）。tax_total列は国税分",worst<=1e-6,f"max {worst:.3g}")
p=max(ANN[c].rebate_paid.abs().max() for c in ("F_fix","F_M1")); chk("C16","F固有の増収50:50還元は未発動（共通償還と重複なし）",p<=1e-8,f"max rebate {p:.3g}")
d=ANN["N3_M1"].debt_gross_general-ANN["N3_fix"].debt_gross_general
chk("C17","償還で債務は基準より増えない",d.max()<=1e-8,f"max diff {d.max():.3g}")
# C18: same N3 M1 case with the M24q roll ledger switched on (maturity / refunding / extra redemption by holder)
dr=rd("AG_RN1D","Debt_Roll_Annual.csv"); tot=dr[dr.holder=="TOTAL"]
a,b=hashes("AG_RN1"),hashes("AG_RN1D")
chk("C18","借換台帳ONでも他の全CSVは一致・台帳残差0・償還額一致",all(b.get(k)==v for k,v in a.items()) and dr.identity_residual.abs().max()<=1e-8
    and (tot.gov_liability_close-tot.fiscal_debt_close).abs().max()<=1e-8 and abs(tot.extra_redemption.sum()-ANN["N3_M1"].bond_redemption_from_cash.sum())<=1e-6,
    f"holders: "+", ".join(f"{h} {v:.1f}" for h,v in dr[dr.holder!="TOTAL"].groupby("holder").extra_redemption.sum().items()))
dr.to_csv(OUT/"Data/Debt_Roll_Ledger_N3_M1.csv",index=False,float_format="%.9f")
pd.DataFrame(CHK).to_csv(OUT/"Results/Checks.csv",index=False)
for r in CHK: print(r["id"],r["result"],r["check"],r["detail"])
raw=[]
for c,t in [(c,v[0]) for c,v in CASES.items()]+[("N3_M1_roll","AG_RN1D")]:
    for f,h in sorted(hashes(t).items()): raw.append(dict(case=c,tag=t,file=f,bytes=(RUNS/("X_"+t)/f).stat().st_size,sha256=h))
pd.DataFrame(raw).to_csv(OUT/"Results/Raw_Run_Hashes.csv",index=False)
