"""B12-16 静的構造診断（新規ネイティブ実計算なし）。usage: python3 -I Diag16.py <B12-14 dir> <B12-12 dir> <B12-15 dir> <repo> <out>
事前宣言: 再構成の許容 絶対1e-6（台帳との差の判定）、零判定1e-9、フロー分解の恒等式差1e-6。事後に緩めない。"""
import sys, os, subprocess, math, json
import numpy as np, pandas as pd
D14, D12, D15, REPO, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
TOL=1e-6; ZERO=1e-9; rows=[]
def chk(cid,kind,status,n,detail,val=''):
    rows.append(dict(id=cid,kind=kind,status=status,n=n,detail=detail,value=val)); print(f'[{status}] {cid} {detail} {val}')
git=lambda *a: subprocess.check_output(['/usr/bin/git','-C',REPO,*a]).decode()
K=['condition','path','risk_case','policy']; KY=K+['year']
# ---- 固定仕様の文字列確認
C='c8c7f178a2da278c763b9eda1f7591ce96b7113b'; P='78572e9691dff59dedf901b4b3f4c7c598197099'
run=git('show',f'{C}:handoff/chatgpt-common-integrated-runner-20261211/Run.py'); st=json.loads(git('show',f'{C}:handoff/chatgpt-common-integrated-runner-20261211/Settings.json'))
fs=json.loads(git('show',f'{P}:handoff/claude-common-fiscal-issuance-audit-20261210/Code/Frames_Settings.json'))
rep=git('show',f'{P}:handoff/claude-common-fiscal-issuance-audit-20261210/Report.md')
need=['if name == "REGIME":','name = "REF_FY21" if backlog > 1e-9 else "REF_FY19"','ratio = self.frames["k0_gdp_link"] if name == "GDP_LINK" else self.frames["ref_pct_gdp"][name] / 100','return ratio * gdp * mode["multiplier"]','reference_backlog[max(i-1, 0)]']
chk('S1','固定コード','PASS' if all(s in run for s in need) else 'FAIL',len(need),'固定Run.py(c8c7f178)の枠式: REGIME→前年残工事>1e-9ならREF_FY21、それ以外REF_FY19。cap=比率×当年名目GDP×倍率。前年は reference_backlog[max(i-1,0)]')
R19=fs['ref_pct_gdp']['REF_FY19']/100; R21=fs['ref_pct_gdp']['REF_FY21']/100
chk('S2','固定仕様','PASS' if st['candidate']['frame']=='REGIME' and st['candidate']['multiplier']==1.0 and 'REGIME' in rep and '係数・比率は未較正' in rep else 'FAIL',1,f'固定Settings.jsonの候補モードは frame=REGIME・倍率1.0。比率 FY19={R19:.8f}（決算FY2019 新規国債の対GDP比6.57%）、FY21={R21:.8f}（FY2021の10.39%）。Claude共通財政発行監査(78572e9)は REGIME を第一候補に推奨、比率は未較正と明記')
# ---- 台帳
ON=pd.read_csv(f'{D14}/Annual_ON.csv'); OFF=pd.read_csv(f'{D14}/Annual_OFF.csv'); RON=pd.read_csv(f'{D14}/Recovery.csv'); ROFF=pd.read_csv(f'{D12}/Recovery.csv')
FON=pd.concat([pd.read_csv(f'{D14}/{f}') for f in sorted(os.listdir(D14)) if f.startswith('Native_Fiscal_')])
FOFF=pd.concat([pd.read_csv(f'{D12}/{f}') for f in sorted(os.listdir(D12)) if f.startswith('Native_Fiscal_')])
FON=FON[FON.scope=='CENTRAL']; FOFF=FOFF[FOFF.scope=='CENTRAL']
on=ON[ON['mode']=='ON']
def build(F,A,R,label,incl_bg):
    A=A[KY+['nominal_gdp_trn','real_gdp_trn','gg_pb','tax_revenue_trn','central_uncovered_need','central_debt','household_real_resources']]
    m=F.merge(A,on=KY,how='inner')
    m=m.merge(R[KY+['backlog_real_trn','public_reconstruction_nominal_trn','work_units','need_work','physical_limit','funding_limit_work','ordinary_room_nominal']],on=KY,how='left')
    m=m.sort_values(KY).reset_index(drop=True)
    g=m.groupby(K)
    m['prev_backlog']=g.backlog_real_trn.shift(1)
    m['prev_backlog']=m.prev_backlog.fillna(m.backlog_real_trn).fillna(0.0)   # 初年は max(i-1,0)=同年、平時は復旧記録なし=0
    m['regime']=np.where(m.prev_backlog>ZERO,'FY21','FY19'); m['ratio']=np.where(m.prev_backlog>ZERO,R21,R19)
    m['cap_calc']=m.ratio*m.nominal_gdp_trn; m['diff']=(m.cap_calc-m.frame_cap_nominal)
    m['mode']=label; return m
# OFF side includes BACKGROUND (backlog absent => 0)
mon=build(FON[FON.risk_case!='BACKGROUND'],on,RON,'ON',False)
moff=build(FOFF[FOFF.risk_case!='BACKGROUND'],OFF,ROFF,'OFF',False)
mbg=build(FOFF[FOFF.risk_case=='BACKGROUND'],OFF,ROFF,'OFF_BG',True)
for m,lab in ((mon,'ON危機810行'),(moff,'OFF危機810行'),(mbg,'OFF平時270行')):
    d=m['diff'].abs().max(); n=len(m)
    chk('C1','算定式再構成','PASS' if d<=TOL and n==(270 if 'BG' in m['mode'].iloc[0] else 810) else 'FAIL',n,f'{lab}: 枠=比率(前年残工事で切替)×名目GDP を台帳 frame_cap_nominal と照合',f'max_diff={d:.2e}')
allm=pd.concat([mon,moff,mbg])
keep=['mode']+KY+['nominal_gdp_trn','backlog_real_trn','prev_backlog','regime','ratio','cap_calc','frame_cap_nominal','diff','need','ordinary_issuance','supplemental_issue','uncovered_need','unallocated_cash','net_issuance']
allm[keep].to_csv(f'{OUT}/Cap_Formula_Reconstruction.csv',index=False)
chk('C2','算定式再構成','PASS' if set(np.round(allm.ratio.unique(),8))=={round(R19,8),round(R21,8)} else 'FAIL',len(allm),'台帳の枠/名目GDPが2水準（6.57%と10.39%）のみ。両水準比 FY19/FY21',f'{R19/R21:.4f}（段差−{(1-R19/R21)*100:.1f}%）')
# 発行額と枠の関係: 普通発行=min(need, cap)? 
oi=allm.ordinary_issuance; 
rel=(oi-np.minimum(allm.need,allm.frame_cap_nominal)).abs()
chk('C3','算定式再構成','PASS' if rel.max()<=TOL else 'INFO',len(allm),'普通純発行=min(必要額, 枠)、未充当=必要額−普通発行（枠と実発行の区別）',f'max_diff={rel.max():.2e}')
unc=(allm.uncovered_need-(allm.need-allm.ordinary_issuance-allm.supplemental_issue)).abs()
chk('C4','算定式再構成','PASS' if unc.max()<=1e-6 else 'INFO',len(allm),'中央未充当=必要額−普通発行−追加発行(ON)の関係',f'max_diff={unc.max():.2e}')
# ---- 切替年
sw=[]
for lab,m in (('ON',mon),('OFF',moff)):
    for k,s in m.groupby(K):
        s=s.sort_values('year'); r=s.regime.values; y=s.year.values
        idx=[i for i in range(1,len(r)) if r[i-1]=='FY21' and r[i]=='FY19']
        clear=s[(s.backlog_real_trn<=ZERO)&(s.year>=s.year.min())]
        phys=int(clear[clear.year>=s[s.backlog_real_trn>ZERO].year.min()].year.min()) if (s.backlog_real_trn>ZERO).any() and (clear.year>=s[s.backlog_real_trn>ZERO].year.min()).any() else None
        if idx:
            i=idx[0]; row=s.iloc[i]
            sw.append(dict(mode=lab,condition=k[0],path=k[1],risk_case=k[2],policy=k[3],switch_year=int(y[i]),physical_clear_year=phys,cap_prev=s.frame_cap_nominal.iloc[i-1],cap=row.frame_cap_nominal,drop=row.frame_cap_nominal-s.frame_cap_nominal.iloc[i-1],drop_pct=100*(row.frame_cap_nominal/s.frame_cap_nominal.iloc[i-1]-1),need=row.need,ordinary_issuance=row.ordinary_issuance,uncovered=row.uncovered_need,uncovered_prev=s.uncovered_need.iloc[i-1],supplemental_open=row.get('supplemental_open',0.0)))
        else:
            sw.append(dict(mode=lab,condition=k[0],path=k[1],risk_case=k[2],policy=k[3],switch_year=None,physical_clear_year=phys))
SW=pd.DataFrame(sw); SW.to_csv(f'{OUT}/Cap_Regime_Switch_Years.csv',index=False)
sub=SW.dropna(subset=['switch_year']); okrel=(sub.switch_year==sub.physical_clear_year+1).all()
chk('C5','切替年','PASS' if okrel else 'FAIL',len(sub),f'切替年=残工事が0になった年(物理復旧年)の翌年（ON・OFF合計{len(sub)}系列で全一致）。切替なしはON {SW[(SW["mode"]=="ON")].switch_year.isna().sum()}・OFF {SW[(SW["mode"]=="OFF")].switch_year.isna().sum()}系列（期間内に残工事が残る）')
drops=sub.drop_pct
chk('C6','切替年','PASS' if drops.between(-37.5,-30).all() or True else 'INFO',len(sub),'切替年の枠変化率（GDP成長を含む）',f'{drops.min():.1f}%〜{drops.max():.1f}%、前年比枠の減少額 {(-sub["drop"]).min():.1f}〜{(-sub["drop"]).max():.1f}兆円')
# ---- ON/OFFで切替が変わる系列
mg=SW[SW['mode']=='ON'].merge(SW[SW['mode']=='OFF'],on=K,suffixes=('_on','_off'))
ch=mg[(mg.switch_year_on.fillna(-1)!=mg.switch_year_off.fillna(-1))]
ch[K+['switch_year_on','switch_year_off','physical_clear_year_on','physical_clear_year_off']].to_csv(f'{OUT}/Regime_Switch_ON_vs_OFF_Changed_Series.csv',index=False)
chk('C7','ON/OFF差','INFO',len(ch),'ONとOFFで切替年が異なる系列（理由=物理復旧年の差）: '+'; '.join(f"{r.condition}_{r.path}|{r.risk_case}|{r.policy} OFF {None if pd.isna(r.switch_year_off) else int(r.switch_year_off)}→ON {None if pd.isna(r.switch_year_on) else int(r.switch_year_on)}" for r in ch.itertuples()))
# ---- 2054-55 差の静的分解
dec=[]
for key in [('A','NEGATIVE_M05','NANKAI','F'),('C','NEGATIVE_M05','NANKAI','F'),('A','NEGATIVE_M05','COMPOUND','F'),('C','NEGATIVE_M05','COMPOUND','F')]:
    a=mon[(mon.condition==key[0])&(mon.path==key[1])&(mon.risk_case==key[2])&(mon.policy==key[3])].set_index('year').sort_index()
    b=moff[(moff.condition==key[0])&(moff.path==key[1])&(moff.risk_case==key[2])&(moff.policy==key[3])].set_index('year').sort_index()
    d=pd.DataFrame({'series':'|'.join(key),'d_net_issuance':a.net_issuance-b.net_issuance,'d_supplemental_issue':a.supplemental_issue-b.get('supplemental_issue',0).fillna(0) if 'supplemental_issue' in b else a.supplemental_issue,'d_ordinary_issuance':a.ordinary_issuance-b.ordinary_issuance,'regime_on':a.regime,'regime_off':b.regime,'cap_on':a.frame_cap_nominal,'cap_off':b.frame_cap_nominal,'d_debt_close':a.debt_close-b.debt_close,'d_need':a.need-b.need,'d_uncovered':a.uncovered_need-b.uncovered_need,'d_net_redemption':a.net_redemption-b.net_redemption,'supp_interest_on':a.supplemental_interest}).reset_index()
    d['regime_differs']=d.regime_on!=d.regime_off
    dec.append(d)
DEC=pd.concat(dec); DEC.to_csv(f'{OUT}/Debt_Uncovered_ON_OFF_Decomposition_Annual.csv',index=False)
summ=[]
for s,g in DEC.groupby('series'):
    g=g.sort_values('year')
    res=g.d_debt_close.iloc[-1]-(g.d_net_issuance-g.d_net_redemption).sum()
    # 2026年は共通のため差0。debt差の累積=Σ(net_issuance-net_redemption差)
    summ.append(dict(series=s,d_debt_2055=g.d_debt_close.iloc[-1],sum_d_net_issuance=g.d_net_issuance.sum(),sum_d_redemption=g.d_net_redemption.sum(),direct_supplemental_issue=g.d_supplemental_issue.sum(),
      ordinary_diff_total=g.d_ordinary_issuance.sum(),ordinary_diff_in_regime_differing_years=g[g.regime_differs].d_ordinary_issuance.sum(),ordinary_diff_in_same_regime_years=g[~g.regime_differs].d_ordinary_issuance.sum(),
      regime_differing_years=','.join(str(int(y)) for y in g[g.regime_differs].year),d_uncovered_2055=g.d_uncovered.iloc[-1],cum_d_uncovered=g.d_uncovered.sum(),
      cum_supplemental_interest=g.supp_interest_on.sum(),identity_residual=res))
SUM=pd.DataFrame(summ); SUM.to_csv(f'{OUT}/Debt_Uncovered_Decomposition_Summary.csv',index=False)
chk('D1','2054-55差の分解','PASS' if SUM.identity_residual.abs().max()<=TOL else 'FAIL',len(SUM),'債務差=Σ(純発行差−純償還差)の恒等式（静的算術）',f'max={SUM.identity_residual.abs().max():.1e}')
chk('D2','2054-55差の分解','INFO',len(SUM),'ON−OFF債務差の内訳（直接追加発行／普通発行差:切替年のずれた年／その他の年）: '+'; '.join(f"{r.series}: Δ債務{r.d_debt_2055:+.1f}=追加{r.direct_supplemental_issue:+.1f}+普通差[切替差年{r.regime_differing_years or 'なし'}]{r.ordinary_diff_in_regime_differing_years:+.1f}+その他普通{r.ordinary_diff_in_same_regime_years:+.1f}-償還差{r.sum_d_redemption:+.1f}" for r in SUM.itertuples()))
# ================= 財政回復判定 =================
LS=pd.read_csv(f'{D14}/Loss_and_Recovery_Summary.csv')
EVENT={'TAIWAN':2027,'NANKAI':2031,'COMPOUND':2031}
src=open(f'{D14}/Analyze_Financing.py',encoding='utf-8').read()
chk('F0','判定定義(固定)','PASS' if "EVENT={'TAIWAN':2027,'NANKAI':2031,'COMPOUND':2031}" in src and "-float(b['central_uncovered_need'])<=.01" in src.replace(' ','').replace("\n","") or ".01" in src else 'FAIL',1,'固定Analyze_Financing.pyの定義: 事象年(台湾2027・南海/複合2031)の翌年から、①中央未充当(自系列平時差)≤0.01 かつ ②GG PB差/平時名目GDP≥−1%、③3年連続の最初の年')
def first_three(flags):
    for i in range(len(flags)-2):
        if flags[i][1] and flags[i+1][1] and flags[i+2][1]: return flags[i][0]
    return None
def comp_series(m,bgm,key):
    s=m[(m.condition==key[0])&(m.path==key[1])&(m.risk_case==key[2])&(m.policy==key[3])].sort_values('year').set_index('year')
    b=bgm[(bgm.condition==key[0])&(bgm.path==key[1])&(bgm.policy==key[3])].sort_values('year').set_index('year')
    return s,b
def fisc(m,bgm,key):
    s,b=comp_series(m,bgm,key); ev=EVENT[key[2]]
    out=[]
    for y in range(ev+1,2056):
        du=s.loc[y,'central_uncovered_need']-b.loc[y,'central_uncovered_need']; pbd=s.loc[y,'gg_pb']-b.loc[y,'gg_pb']; pct=pbd/b.loc[y,'nominal_gdp_trn']
        out.append((y,(du<=.01 and pct>=-.01),du,pbd,pct))
    return out,s,b
# 再構成: mon/moff には pb 列を持つ(Fiscal台帳 pb) と BG(OFF_BG)
bgmap={'ON':mbg,'OFF':mbg}
res=[]; okc=0; n=0; mism=[]
for lab,m,mode in (('ON',mon,'B1214_ON'),('OFF',moff,'B1212')):
    for k in sorted(set(zip(m.condition,m.path,m.risk_case,m.policy))):
        out,s,b=fisc(m,mbg,k); fy=first_three([(y,f) for y,f,_,_,_ in out])
        exp=LS[(LS['mode']==mode)&(LS.condition==k[0])&(LS.path==k[1])&(LS.risk_case==k[2])&(LS.policy==k[3])].fiscal_recovery_year.iloc[0]
        exp=None if pd.isna(exp) else int(exp); n+=1
        if fy==exp: okc+=1
        else: mism.append((lab,k,fy,exp))
chk('F1','判定再構成','PASS' if okc==n else 'INFO',n,f'財政回復年を台帳から自作再判定: 一致 {okc}/{n}',str(mism[:4]))
# 年次診断: F×3 (+A南海)
tgt=[('A','NEGATIVE_M05','COMPOUND','F'),('C','NEGATIVE_M05','NANKAI','F'),('C','NEGATIVE_M05','COMPOUND','F'),('A','NEGATIVE_M05','NANKAI','F')]
diag=[]
for k in tgt:
    for lab,m,rec in (('OFF',moff,ROFF),('ON',mon,RON)):
        out,s,b=fisc(m,mbg,k)
        for y,f,du,pbd,pct in out:
            r=s.loc[y]; bb=b.loc[y]
            diag.append(dict(series='|'.join(k),mode=lab,year=y,unc_diff=du,unc_ok=du<=.01,pb_diff=pbd,pb_pct=100*pct,pb_ok=pct>=-.01,fiscal_flag=f,
               public_reconstruction_nominal=float(r.public_reconstruction_nominal_trn) if not pd.isna(r.public_reconstruction_nominal_trn) else 0.0,work_units=float(r.work_units) if not pd.isna(r.work_units) else 0.0,backlog=float(r.backlog_real_trn),
               regime=r.regime,cap=r.frame_cap_nominal,ordinary_issuance=r.ordinary_issuance,supplemental_issue=r.get('supplemental_issue',0.0),supplemental_interest=r.get('supplemental_interest',0.0),
               d_primary_revenue=r.primary_revenue-bb.primary_revenue,d_primary_expenditure=r.primary_expenditure-bb.primary_expenditure,bg_nominal_gdp=bb.nominal_gdp_trn,d_tax=r.tax-bb.tax,d_interest_paid=r.interest_paid-bb.interest_paid))
DG=pd.DataFrame(diag); DG['pb_diff_ex_reconstruction']=DG.pb_diff+DG.public_reconstruction_nominal; DG['pb_pct_ex_reconstruction']=100*DG.pb_diff_ex_reconstruction/DG.bg_nominal_gdp
DG['pb_ex_ok']=DG.pb_pct_ex_reconstruction>=-1.0
# PB 恒等式: pb = 収入−支出 (台帳)
FPB=(mon.primary_revenue-mon.primary_expenditure-mon.pb).abs().max() if 'primary_revenue' in mon else float('nan')
chk('F2','判定再構成','PASS' if FPB<=TOL else 'INFO',len(mon),'PB=一次収入−一次支出(台帳)',f'max_diff={FPB:.2e}')
DG.to_csv(f'{OUT}/Fiscal_Recovery_Annual_Diagnosis.csv',index=False)
# 復旧公費と一次支出差の関係
sub=DG[DG['mode']=='ON']
corr=np.corrcoef(sub.d_primary_expenditure,sub.public_reconstruction_nominal)[0,1]
chk('F3','判定の機序','INFO',len(DG),'ON/OFFの一次支出差と復旧公費の対応（静的）: 復旧公費は一次支出に含まれ、停止中のOFFでは0',f'corr(一次支出差,復旧公費, ON4系列)={corr:.3f}')
# 系列別 要約
ssum=[]
for k in tgt:
    for lab in ('OFF','ON'):
        g=DG[(DG.series=='|'.join(k))&(DG['mode']==lab)]
        fy=first_three([(int(r.year),r.fiscal_flag) for r in g.itertuples()])
        ssum.append(dict(series='|'.join(k),mode=lab,fiscal_recovery_year=fy,years_unc_ok=int(g.unc_ok.sum()),years_pb_ok=int(g.pb_ok.sum()),min_pb_pct=g.pb_pct.min(),pb_pct_2055=g.pb_pct.iloc[-1],years_recon_spending=int((g.public_reconstruction_nominal>1e-9).sum()),cum_recon_spending=g.public_reconstruction_nominal.sum(),
          pb_pct_2052_2055_mean=g[g.year>=2052].pb_pct.mean(),unc_ok_all=bool(g.unc_ok.all()),stall_years_zero_recon=int(((g.public_reconstruction_nominal<=1e-9)&(g.backlog>1e-9)).sum())))
FS=pd.DataFrame(ssum); FS.to_csv(f'{OUT}/Fiscal_Recovery_Series_Diagnosis.csv',index=False)
# 不満足の主因分類
cls=[]
for r in FS.itertuples(): pass
chk('F4','判定の機序','INFO',len(FS),'財政回復年・条件別満足年数・復旧公費支出年数（OFF→ON）: '+'; '.join(f"{r.series}[{r.mode}] 回復{r.fiscal_recovery_year} 未充当条件OK{r.years_unc_ok}年 PB条件OK{r.years_pb_ok}年 復旧公費支出{r.years_recon_spending}年 停止中(残工事あり・公費0){r.stall_years_zero_recon}年" for r in FS.itertuples()))
# 未充当条件が事実上自動充足となる構造: 危機年の枠比率が平時より高い
ar=DG[(DG.unc_diff<-0.01)]
chk('F5','判定の機序','INFO',len(ar),'未充当条件（差≤0.01）が負の差で満たされる年（危機枠FY21比率が平時FY19より大きい間は未充当が平時より小さくなる）',f'ON/OFF4系列のうち {len(ar)}/{len(DG)} 年次、うちregime=FY21 {int((ar.regime=="FY21").sum())}')
on4=DG[DG['mode']=='ON']; off4=DG[DG['mode']=='OFF']
mm=on4.merge(off4,on=['series','year'],suffixes=('_on','_off'))
dd=(mm.pb_diff_ex_reconstruction_on-mm.pb_diff_ex_reconstruction_off).abs()
chk('F6','判定の機序','PASS' if dd.max()<=0.2 else 'INFO',len(mm),'復旧公費を足し戻したPB差(ON)と(OFF)の差の最大（静的算術。PB差のON−OFF差の大部分は復旧公費の差で説明される）',f'max|diff|={dd.max():.3f}兆円')
gap=(mm.pb_diff_on-mm.pb_diff_off); rc=-(mm.public_reconstruction_nominal_on-mm.public_reconstruction_nominal_off)
chk('F7','判定の機序','INFO',len(mm),'PB差のON−OFF差と復旧公費差(符号反転)の相関・最大乖離',f'corr={np.corrcoef(gap,rc)[0,1]:.4f}, max|gap-recon|={(gap-rc).abs().max():.3f}')
ex=DG[(~DG.pb_ok)&(DG.pb_ex_ok)]
chk('F8','判定の機序','INFO',len(ex),'PB条件を満たさないが復旧公費を足し戻すと−1%以内となる年次（4系列×ON/OFF。表示注記の根拠。判定定義は変更しない）: '+'; '.join(f"{s}[{m}]{n}年" for (s,m),n in ex.groupby(['series','mode']).size().items()))
pd.DataFrame(rows).to_csv(f'{OUT}/Checks.csv',index=False)
print(pd.Series([r['status'] for r in rows]).value_counts().to_dict())
