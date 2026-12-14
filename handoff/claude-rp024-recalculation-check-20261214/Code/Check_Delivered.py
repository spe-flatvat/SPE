"""Independent structural/numeric checks of the delivered RP-024 recalculation (afa4cfd7).
Usage: python3 -I Check_Delivered.py DELIVERED_DIR REPO OUT_JSON
Does not import the delivered Run.py/Build.py."""
import csv, json, math, subprocess, sys, re
from collections import defaultdict, Counter
from pathlib import Path
D=Path(sys.argv[1]); REPO=sys.argv[2]; OUT=Path(sys.argv[3])
OLD="9b687e8c56206df5f28eb7eb9b06651f74f46204"; BASE="handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Results"
def rows(p): return list(csv.DictReader(open(p,newline='',encoding='utf-8')))
def old(name): return list(csv.DictReader(subprocess.check_output(["git","-C",REPO,"cat-file","blob",f"{OLD}:{BASE}/{name}"]).decode().splitlines()))
KEY=("scenario","condition","path","risk_case","policy","year")
k=lambda r:tuple(r[x] for x in KEY)
f=lambda v: None if v in ("",None) else float(v)
res={}; checks=[]
def rec(id,desc,ok,detail=""):
    checks.append(dict(id=id,desc=desc,result="PASS" if ok is True else ("FAIL" if ok is False else str(ok)),detail=detail))
A=rows(D/"Annual.csv")
cnt=Counter(r["scenario"] for r in A)
rec("S01","Annual.csv 行数1440、candidate 1080、VAT_OFF/OFF_FIXED 各180",len(A)==1440 and cnt=={"candidate":1080,"VAT_OFF":180,"OFF_FIXED":180},str(dict(cnt)))
rec("S02","キー一意(scenario,condition,path,risk,policy,year)",len({k(r) for r in A})==len(A))
main=[r for r in A if r["scenario"]=="candidate"]
rec("S03","主系列36=3経路×4危機×3政策、年次2026-2055各30",len({k(r)[1:5] for r in main})==36 and all(c==30 for c in Counter(k(r)[1:5] for r in main).values()))
# tax identity
gap=max(abs(f(r["tax_revenue_trn"])-sum(f(r[x]) for x in("income_tax","corporate_tax","consumption_tax","other_tax"))) for r in A)
rec("I01","税収=所得税+法人税+消費税+その他税(全行)",gap<1e-6,f"max gap {gap:.3e}")
tr=max(abs(f(r["tax_ratio_pct"])-100*f(r["tax_revenue_trn"])/f(r["nominal_gdp_trn"])) for r in A if r["tax_ratio_pct"]!="")
rec("I02","税収比=税収/名目GDP×100(再計算)",tr<1e-6,f"max gap {tr:.3e}")
n30=sum(1 for r in main if r["tax_ratio_reconsider"]=="True")
n30c=sum(1 for r in main if f(r["tax_ratio_pct"])>=30)
rec("I03","税収比30%以上フラグ年次=300(Report記載)と定義(>=30)に一致",n30==300 and n30==n30c,f"flag={n30}, recomputed>=30:{n30c}")
by=Counter((r["policy"]) for r in main if r["tax_ratio_reconsider"]=="True"); res["tax30_by_policy"]=dict(by)
rec("I04","資金室超過(funding_over_nominal_trn)全行0",max(abs(f(r["funding_over_nominal_trn"])) for r in A)==0,"")
# controls vs old
mods={"candidate":"Annual_candidate.csv","VAT_OFF":"Annual_VAT_OFF.csv","OFF_FIXED":"Annual_OFF_FIXED.csv"}
oldrows={}
for m,n in mods.items():
    for r in old(n): oldrows[k(r)]=r
MET=("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","income_tax","corporate_tax","consumption_tax","other_tax","pb","central_pb","gg_pb","central_net_issuance","central_debt","central_assets","central_uncovered_need","gg_conditional_debt","household_resource_nominal_trn","consumption_real_trn","investment_real_trn","backlog_real_trn","repairs_real_trn","public_reconstruction_nominal_trn","funding_over_nominal_trn","resource_room_nominal_trn","implicit_gdp_deflator","vat_added_target_nominal_trn","unmet_demand_real_trn")
mx=defaultdict(float); nF=0
for r in A:
    o=oldrows.get(k(r))
    if o is None: rec("C00","旧キー欠落",False,str(k(r))); break
    for m in MET:
        d=abs(f(r[m])-f(o[m]))
        if r["policy"] in("SQ","N3"): mx[r["policy"]]=max(mx[r["policy"]],d)
        if r["year"]=="2026" and r["policy"]=="F": mx["F2026"]=max(mx["F2026"],d)
        if r["policy"]=="F" and int(r["year"])<=2032 and r["scenario"]=="candidate": mx["F_le2032_main"]=max(mx["F_le2032_main"],d)
res["max_diff_vs_old"]=dict(mx)
rec("C01","SQ・N3(全年次・全metrics・全scenario)が旧統合結果と一致(CSV精度内)",mx["SQ"]<1e-4 and mx["N3"]<1e-4,f"max|SQ|={mx['SQ']:.2e} max|N3|={mx['N3']:.2e}")
rec("C02","F の2026年が旧と一致",mx["F2026"]<1e-4,f"{mx['F2026']:.2e}")
res["F_le2032_main_maxdiff"]=mx["F_le2032_main"]
# F old diff 2033-35 cumulative, all 12 cond/path/risk
tab={}
for r in main:
    if r["policy"]!="F" or not 2033<=int(r["year"])<=2035: continue
    o=oldrows[k(r)]; c=tuple(k(r)[1:4])
    t=tab.setdefault(c,[0,0,0])
    t[0]+=f(r["real_gdp_trn"])-f(o["real_gdp_trn"]); t[1]+=f(r["tax_revenue_trn"])-f(o["tax_revenue_trn"]); t[2]+=f(r["gg_pb"])-f(o["gg_pb"])
res["F_2033_35_cum_diff"]={"/".join(c):[round(x,3) for x in v] for c,v in tab.items()}
# parse Report table
rep=open(D/"Report.md",encoding='utf-8').read()
nm={"平時":"BACKGROUND","台湾":"TAIWAN","南海トラフ":"NANKAI","複合危機":"COMPOUND"}
okrep=True; det=[]
for m in re.finditer(r"\| (C|A)／(\w+) \| (平時|台湾|南海トラフ|複合危機) \| ([+\-−]?[\d.]+) \| ([+\-−]?[\d.]+) \| ([+\-−]?[\d.]+) \|",rep):
    c=(m.group(1),m.group(2),nm[m.group(3)]); vals=[float(m.group(i).replace("−","-")) for i in(4,5,6)]
    calc=[round(x,3) for x in tab[c]]
    ok=all(abs(a-b)<=0.0015 for a,b in zip(calc,vals)); okrep&=ok
    det.append(f"{c}:{vals} vs {calc}")
rec("R01","Report記載のF旧版差12行(2033-35累積 GDP/税収/GG PB)をAnnual.csvと旧結果から再計算して一致",okrep and len(det)==12,f"{len(det)} rows")
# 2055 representative table
m2={}
for r in main:
    if r["condition"]=="C" and r["path"]=="NEGATIVE_M05" and r["year"]=="2055" and r["risk_case"] in("BACKGROUND","COMPOUND"): m2[(r["risk_case"],r["policy"])]=r
okt=True
for m in re.finditer(r"\| (平時|複合危機) \| (SQ|F|N3) \| ([\d.\-]+) \| ([\d.\-]+) \| ([\d.\-]+) \| ([\d.\-]+) \| ([\d.\-]+) \| ([\d.\-]+) \|",rep):
    r=m2[(nm[m.group(1)],m.group(2))]; o=oldrows[k(r)]
    exp=[f(r["real_gdp_trn"]),f(r["real_gdp_trn"])-f(o["real_gdp_trn"]),f(r["tax_ratio_pct"]),f(r["gg_pb"]),f(r["central_debt"]),f(r["backlog_real_trn"])]
    got=[float(m.group(i)) for i in range(3,9)]
    if not all(abs(a-b)<=0.0006 for a,b in zip(exp,got)): okt=False; det.append(f"TBL MISMATCH {m.group(1)} {m.group(2)} {got} vs {[round(x,3) for x in exp]}")
rec("R02","Report 2055年表(平時/複合危機×SQ/F/N3)の6指標をAnnual.csvから再計算して一致",okt)
# convergence
nc=sorted({k(r)[1:5] for r in main if r["resolution_converged"]=="False"}); res["nonconverged_main"]=["/".join(x) for x in nc]
rec("V01","主系列の未収束は A/NEGATIVE_M05 の COMPOUND・NANKAI の F の2系列のみ",nc==[("A","NEGATIVE_M05","COMPOUND","F"),("A","NEGATIVE_M05","NANKAI","F")],str(nc))
nc_all=sorted({k(r)[:5] for r in A if r["resolution_converged"]=="False"}); res["nonconverged_all"]=["/".join(x) for x in nc_all]
# N/A fields
for c in("gdp_5pct_formal_trigger","f_increment_allocation_base","f_transition_debt_repayment","f_increment_household_return"):
    vals=Counter(r[c] for r in main); res[f"values_{c}"]=dict(vals)
rec("N01","未定義条件(GDP比5%正式判定、50/50配分基礎・返済・還元)が主系列で値を持たない(N/A)",all(set(Counter(r[c] for r in main))<= {"","N/A"} for c in("gdp_5pct_formal_trigger","f_increment_allocation_base","f_transition_debt_repayment","f_increment_household_return")),str({c:res[f"values_{c}"] for c in("gdp_5pct_formal_trigger","f_increment_allocation_base","f_transition_debt_repayment","f_increment_household_return")}))
# social contributions separate: present for GG
rec("N02","社会保険料(別掲)が全主系列に値を持ち、4税目に含まれない",all(r["social_contributions"]!="" for r in main) and gap<1e-6)
# n3 review column
res["n3_review_values"]=dict(Counter(r["n3_tax_increase_review"] for r in main if r["policy"]=="N3"))
res["n3_review_nonN3"]=dict(Counter(r["n3_tax_increase_review"] for r in main if r["policy"]!="N3"))
# 2026 baseline across policies
b26={(r["policy"]):(f(r["real_gdp_trn"]),f(r["nominal_gdp_trn"]),round(f(r["tax_revenue_trn"]),6)) for r in main if r["year"]=="2026" and r["condition"]=="C" and r["path"]=="NEGATIVE_M05" and r["risk_case"]=="BACKGROUND"}
res["base2026"]=b26
rec("B01","2026基準: SQ・F・N3の実質GDP580/名目GDP600/税収137.32が同一",len(set(b26.values()))==1 and list(b26.values())[0][:2]==(580.0,600.0))
# VAT trace F rates
vt=rows(D/"VAT_Trace.csv"); sel=[r for r in vt if r["scenario"]=="candidate"]
rt={}
for r in sel: rt.setdefault(int(r["year"]),set()).add((r["standard_rate"],r["food_rate"]))
exp={2026:(0.1,0.08),2027:(0.1,0.01),2028:(0.1,0.01),2029:(0.1,0.01),2030:(0.08,0.08),2031:(0.08,0.08),2032:(0.08,0.08)}
ok=all(rt[y]=={tuple(map(str,e))} or {tuple(float(a) for a in x) for x in rt[y]}=={e} for y,e in exp.items())
ok&=all({tuple(float(a) for a in x) for x in rt[y]}=={(0.05,0.05)} for y in range(2033,2056))
rec("F01","F税率経路: 2027-29年 標準10%/食料品1%、2030-32年 8%統一、2033年以降5%",ok)
cov=lambda y,n: {round(float(r[n]),4) for r in sel if int(r["year"])==y}
ok=all(cov(2033,n)=={0.3333} and cov(2034,n)=={0.6667} and cov(2035,n)=={1.0} and cov(2032,n)=={0.0} for n in("medical_coverage","education_coverage","residential_rent_coverage","land_asset_coverage"))
rec("F02","広基化(医療・教育・住宅賃貸・土地)の被覆: 2033年1/3、2034年2/3、2035年全量(暫定)、2032年以前0",ok)
sm={y:cov(y,"small_newly_liable_coverage") for y in(2027,2028,2029,2030,2031)}
res["small_business_ramp"]={y:sorted(v) for y,v in sm.items()}
rec("F03","小規模事業者ランプ: 2027年0、2028年1/3、2029年2/3、2030年1(広基化とは別ランプ)",sm[2027]=={0.0} and sm[2028]=={0.3333} and sm[2029]=={0.6667} and sm[2030]=={1.0})
rec("F04","本人保険料軽減の最大率0.35(30〜40%の中央値、暫定)",{r["maximum_relief_rate"] for r in sel}=={"0.35"})
rec("F05","予測超過基金収入(fund_income_trn)が全年0(停止)",all(float(r["fund_income_trn"])==0 for r in sel))
tsup={y:sorted({round(float(r["transition_support_trn"]),3) for r in sel if int(r["year"])==y}) for y in range(2026,2040)}
res["transition_support_by_year_range"]={y:v for y,v in tsup.items() if any(x>0 for x in v)}
rec("F06","既存の2028-30年移行支援以外の移行支援(2033-35年追加支援)が金額0(N/A)",all(max(v)==0 for y,v in tsup.items() if y>=2031))
OUT.write_text(json.dumps(dict(checks=checks,results=res),ensure_ascii=False,indent=1))
for c in checks: print(c["id"],c["result"],c["desc"][:70],"|",c["detail"][:140])
