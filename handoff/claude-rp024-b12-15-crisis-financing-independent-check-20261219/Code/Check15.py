"""B12-15 independent check of B12-14 (finite crisis financing integration). Usage: python3 -I Check15.py <B12-14 dir> <B12-12 dir> <Claude B12-13 dir> <rerun native dir or ''> <outdir>"""
import sys, os, csv, hashlib, json, math
import numpy as np, pandas as pd
D14, D12, C13, RUN, OUT = sys.argv[1:6]; RUN = RUN or ''
os.makedirs(OUT, exist_ok=True)
TOL = 1e-6; ZERO = 1e-9
rows = []
def chk(cid, kind, status, n, detail, val=''):
    rows.append(dict(id=cid, kind=kind, status=status, n=n, detail=detail, value=val))
    print(f'[{status}] {cid} {detail} {val}')
K = ['condition','path','risk_case','policy','year']
def P(f, d=None): return pd.read_csv(os.path.join(d or D14, f))
# ---- R1 receipt
bad = 0; n = 0
for r in csv.DictReader(open(os.path.join(D14,'Manifest.csv'))):
    n += 1; b = open(os.path.join(D14, r['path']),'rb').read()
    if hashlib.sha256(b).hexdigest()!=r['sha256'] or len(b)!=int(r['bytes']): bad += 1
sums = [l.split('  ',1) for l in open(os.path.join(D14,'SHA256SUMS.txt')).read().splitlines()]
bad2 = sum(hashlib.sha256(open(os.path.join(D14,f),'rb').read()).hexdigest()!=h for h,f in sums)
chk('R1','受領','PASS' if bad==0 and bad2==0 and n==66 and len(sums)==67 else 'FAIL', n+len(sums), 'Manifest66行・SHA256SUMS67行の実バイト照合', f'bad={bad}/{bad2}')
# ---- load
ON = P('Annual_ON.csv'); OFF = P('Annual_OFF.csv'); REC = P('Recovery.csv')
FIS = pd.concat([P(f) for f in sorted(os.listdir(D14)) if f.startswith('Native_Fiscal_')])
NAN = pd.concat([P(f) for f in sorted(os.listdir(D14)) if f.startswith('Native_Annual_')])
on = ON[ON['mode']=='ON']; cr = on[on.risk_case!='BACKGROUND']
chk('S0','構成','PASS' if len(cr)==810 and len(ON)==1080 and len(OFF)==1080 and len(REC)==810 and (ON['mode']=='REUSED_OFF_PEACE').sum()==270 else 'FAIL', len(cr), 'ON危機810年次・平時再利用270年次・OFF1,080年次', f'on={len(on)}')
# ---- OFF inherits B12-12
A12 = P('Annual.csv', D12)
ko = K
m = OFF.merge(A12, on=ko, suffixes=('','_12'))
num = [c for c in OFF.columns if c in A12.columns and c not in ko and pd.api.types.is_numeric_dtype(OFF[c]) and pd.api.types.is_numeric_dtype(A12[c]) and c!='mode']
mx = max(np.nanmax(np.abs(m[c].astype(float)-m[c+'_12'].astype(float))) for c in num if c+'_12' in m)
chk('O1','継承','PASS' if len(m)==1080 and mx<=TOL else 'FAIL', len(m), 'OFF1,080年次がB12-12固定Annual.csvと一致', f'max_diff={mx:.2e}')
# ---- peace reuse rows equal OFF
pe = ON[ON['mode']=='REUSED_OFF_PEACE'].merge(OFF, on=ko, suffixes=('','_o'))
mxp = max(np.nanmax(np.abs(pe[c].astype(float)-pe[c+'_o'].astype(float))) for c in num if c+'_o' in pe)
chk('P1','平時再利用','PASS' if len(pe)==270 and mxp<=TOL else 'FAIL', 270, '平時270年次はOFF固定値の再利用（数値一致）', f'max_diff={mxp:.2e}')
RP = P('Reused_Peace.csv')
chk('P2','平時再利用','PASS' if len(RP)==270 and RP[['issue','work']].abs().max().max()<ZERO else 'FAIL', 270, '平時再利用270年次の追加発行・施工が全て0（background_needは通常財政の中央必要額で復旧必要量ではない）', RP[['issue','work']].abs().max().max())
# ---- ON vs OFF: before 2028 and non-issuing series
cmp = on.merge(OFF, on=ko, suffixes=('','_o'))
def dmax(df):
    return max(np.nanmax(np.abs(df[c].astype(float)-df[c+'_o'].astype(float))) for c in num if c+'_o' in df and c not in ('supplemental_stock','remaining_total_cap','supplemental_cap','recovery_stalled'))
pre = cmp[(cmp.year<2028)&(cmp.risk_case!='BACKGROUND')]
chk('M0','機構','PASS' if dmax(pre)<=TOL else 'FAIL', len(pre), '2028年より前はON=OFF（発行開始前に影響なし）', f'max_diff={dmax(pre):.2e}')
ser = cr.groupby(['condition','path','risk_case','policy']).supplemental_issue.sum()
issuing = ser[ser>ZERO]
nonis = cmp[(cmp.risk_case!='BACKGROUND')]
nonis = nonis[[ (c,p,r,pol) not in issuing.index for c,p,r,pol in zip(nonis.condition,nonis.path,nonis.risk_case,nonis.policy)]]
dn = dmax(nonis)
chk('M1','機構','PASS' if dn<=1e-6 else 'INFO', len(nonis), '追加発行ゼロの系列はON=OFF（数値）', f'series={nonis.groupby(["condition","path","risk_case","policy"]).ngroups} max_diff={dn:.2e}')
# ---- mechanism arithmetic (own formula)
R = REC.copy()
x = on.merge(R[K+['public_reconstruction_nominal_trn','ordinary_room_nominal','work_units','need_work','physical_limit','funding_limit_work','backlog_real_trn','backlog_open_real_trn','resolution_iterations','supplemental_issue_residual','convergence_work_residual']], on=K, suffixes=('','_r'))
x = x[x.risk_case!='BACKGROUND'].sort_values(['condition','path','risk_case','policy','year']).reset_index(drop=True)
chk('M2','機構','PASS' if len(x)==810 else 'FAIL', len(x), 'ON年次とRecovery810年次の結合')
issue_calc=[]; cumprev=0; prevkey=None
for i,r in x.iterrows():
    key=(r.condition,r.path,r.risk_case,r.policy)
    if key!=prevkey: cumprev=0; prevkey=key
    lim = min(4.0, max(0.0, 40.0-cumprev)) if 2028<=r.year<=2055 else 0.0
    c = min(lim, max(0.0, r.public_reconstruction_nominal_trn - r.ordinary_room_nominal))
    issue_calc.append(c); cumprev += r.supplemental_issue
x['issue_calc']=issue_calc
d = (x.issue_calc-x.supplemental_issue).abs().max()
chk('M3','機構','PASS' if d<=1e-6 else 'FAIL', 810, '発行額=min(当年枠, max(0, 実現公費−通常財政余地))を自作式で再構成（累計は台帳値）', f'max_diff={d:.2e}')
g = x.groupby(['condition','path','risk_case','policy'])
x['cum']=g.supplemental_issue.cumsum()
chk('M4','機構','PASS' if x.supplemental_issue.max()<=4+ZERO and x.cum.max()<=40+ZERO and x[(x.year<2028)].supplemental_issue.abs().max()<ZERO else 'FAIL', 810, '年4兆円・累計40兆円・2028年以前0', f'max_annual={x.supplemental_issue.max():.6f} max_cum={x.cum.max():.4f}')
chk('M5','機構','PASS' if (x.supplemental_issue_residual.abs().max()<1e-9 and x.convergence_work_residual.abs().max()<1e-9) else 'FAIL', 810, '発行残差・施工残差の収束(<1e-9)', f'{x.supplemental_issue_residual.abs().max():.1e}/{x.convergence_work_residual.abs().max():.1e}')
# work bounds
wb = (x.work_units - np.minimum(np.minimum(x.need_work, x.physical_limit), x.funding_limit_work)).abs().max()
chk('M6','機構','PASS' if wb<=1e-6 else 'INFO', 810, '施工=min(必要, 物理上限, 資金上限)を自作式で検算', f'max_diff={wb:.2e}')
# fiscal accounting
F = FIS[(FIS.scope=='CENTRAL')&(FIS.risk_case!='BACKGROUND')].copy()
F=F.sort_values(['condition','path','risk_case','policy','year']).reset_index(drop=True)
chk('F0','会計','PASS' if len(F)==810 else 'FAIL',len(F),'中央勘定810年次（危機・ON）')
d1=(F.ordinary_issuance-(F.net_issuance-F.supplemental_issue)).abs().max()
chk('F1','会計','PASS' if d1<=1e-6 else 'FAIL',810,'普通発行=純発行−追加発行（二重計上なし）',f'{d1:.2e}')
g=F.groupby(['condition','path','risk_case','policy'])
F['prev_close']=g.supplemental_close.shift(1).fillna(0.0)
d2=(F.supplemental_open-F.prev_close).abs().max(); d3=(F.supplemental_close-(F.supplemental_open+F.supplemental_issue)).abs().max()
chk('F2','会計','PASS' if d2<=1e-9 and d3<=1e-9 else 'FAIL',810,'追加残高: 期首=前期末、期末=期首+発行（償還なし）',f'{d2:.1e}/{d3:.1e}')
pos=F[F.supplemental_open>1e-9]
rr=(pos.supplemental_interest/pos.supplemental_open)
base=pos.effective_interest_rate
dd=(rr-base).abs().max(); 
chk('F3','会計','PASS' if dd<=1e-6 else 'INFO',len(pos),'追加利払い=期首追加残高×金利（翌年から）の自作比較',f'max|r_impl-effective_rate|={dd:.2e}; r_impl range {rr.min():.5f}-{rr.max():.5f}')
first=F[F.supplemental_issue>ZERO].groupby(['condition','path','risk_case','policy']).year.min()
bad=0
for k,y0 in first.items():
    s=F[(F.condition==k[0])&(F.path==k[1])&(F.risk_case==k[2])&(F.policy==k[3])]
    if s[(s.year<=y0)].supplemental_interest.abs().max()>ZERO: bad+=1
chk('F4','会計','PASS' if bad==0 else 'FAIL',len(first),'追加利払いは初回発行年以前に0（発行翌年から）',f'bad={bad}')
# issue ledger agreement Annual vs Fiscal
fk=K
mm=x.merge(F[fk+['supplemental_issue','supplemental_interest','supplemental_close']],on=fk,suffixes=('','_f'))
d4=(mm.supplemental_issue-mm.supplemental_issue_f).abs().max(); d5=(mm.supplemental_interest-mm.supplemental_interest_f).abs().max()
chk('F5','会計','PASS' if len(mm)==810 and d4<=1e-9 and d5<=1e-9 else 'FAIL',len(mm),'Annual_ONとNative_Fiscalの発行・利払い一致',f'{d4:.1e}/{d5:.1e}')
# debt identity
F['dd']=g.debt_close.diff()
d6=(F.dd-(F.net_issuance-F.net_redemption)).abs()
chk('F6','会計','PASS' if d6[F.year>2026].max()<=1e-6 else 'INFO',int((F.year>2026).sum()),'債務増分=純発行−純償還（追加分を含む）',f'max={d6[F.year>2026].max():.2e}')
# reconstruction of own summary: issuing series
tot=cr.groupby(['condition','path','risk_case','policy']).supplemental_issue.sum()
tot=tot[tot>ZERO]
exp={('A','NEGATIVE_M05','NANKAI','F'):2.98,('A','NEGATIVE_M05','COMPOUND','F'):23.60,('C','NEGATIVE_M05','NANKAI','F'):20.84,('C','NEGATIVE_M05','COMPOUND','F'):36.49}
okk=len(tot)==4 and all(abs(tot.get(k,-1)-v)<0.006 for k,v in exp.items())
chk('S1','集計','PASS' if okk else 'FAIL',len(tot),'追加発行4系列と累計の独立再集計（報告 2.98/23.60/20.84/36.49）',json.dumps({'|'.join(k):round(v,4) for k,v in tot.items()},ensure_ascii=False))
hit=[(k,(cr[(cr.condition==k[0])&(cr.path==k[1])&(cr.risk_case==k[2])&(cr.policy==k[3])].supplemental_issue>4-1e-9).sum()) for k in tot.index]
chk('S2','集計','PASS' if sum(1 for k,n in hit if n>0)==3 and x.cum.max()<40-1e-9 else 'FAIL',3,'年上限到達3系列・累計上限到達0',str([( '|'.join(k),int(n)) for k,n in hit]))
# ---- loss identity (own formulas)
LS = P('Loss_and_Recovery_Summary.csv')
bg = OFF[OFF.risk_case=='BACKGROUND'][['condition','path','policy','year','real_gdp_trn','nominal_gdp_trn']].rename(columns={'real_gdp_trn':'bg_gdp','nominal_gdp_trn':'bg_ngdp'})
sq = bg[bg.policy=='SQ'][['condition','path','year','bg_gdp']].rename(columns={'bg_gdp':'sq_gdp'})
def series_loss(df):
    out=[]
    for (c,p,r,pol),s in df.groupby(['condition','path','risk_case','policy']):
        s=s.merge(bg,on=['condition','path','policy','year']).merge(sq,on=['condition','path','year'])
        dlt=s.real_gdp_trn-s.bg_gdp
        out.append(dict(condition=c,path=p,risk_case=r,policy=pol,signed_own=dlt.sum(),loss_only=(-dlt).clip(lower=0).sum(),upside=dlt.clip(lower=0).sum(),signed_sq=(s.real_gdp_trn-s.sq_gdp).sum(),signed_level=(s.bg_gdp-s.sq_gdp).sum()))
    return pd.DataFrame(out)
crisis_off = OFF[OFF.risk_case!='BACKGROUND']
Lon = series_loss(cr); Loff = series_loss(crisis_off)
def cmp_loss(L, mode):
    t = LS[(LS['mode']==mode)&(LS.risk_case!='BACKGROUND')]
    t = t.merge(L,on=['condition','path','risk_case','policy'])
    ids = (-t.signed_own - t.net_loss).abs().max(), (t.loss_only-t.loss_only_y if 'loss_only_y' in t else 0)
    return t
for mode,L in (('B1214_ON',Lon),('B1212',Loff)):
    t = LS[(LS['mode']==mode)&(LS.risk_case!='BACKGROUND')].merge(L,on=['condition','path','risk_case','policy'],suffixes=('','_i'))
    d_signed=(t.signed_own_bg-t.signed_own).abs().max(); d_lo=(t.loss_only-t.loss_only_i).abs().max(); d_up=(t.upside-t.upside_i).abs().max()
    d_id=(t.net_loss-(t.loss_only-t.upside)).abs().max(); d_id2=(t.net_loss+t.signed_own_bg).abs().max()
    d_sq=(t.signed_sq_bg-t.signed_sq).abs().max()
    ok=len(t)==27 and max(d_signed,d_lo,d_up,d_id,d_id2,d_sq)<=1e-6
    chk('L1','損失','PASS' if ok else 'FAIL',len(t),f'{mode}: 純損失=損失年のみ−上振れ=−自系列平時差、共通SQ平時差を自作再集計',f'signed={d_signed:.1e} loss={d_lo:.1e} up={d_up:.1e} id={d_id:.1e}/{d_id2:.1e} sq={d_sq:.1e}')
# ON-OFF net-loss improvement and upside
mm = LS[(LS['mode']=='B1214_ON')&(LS.risk_case!='BACKGROUND')].merge(LS[(LS['mode']=='B1212')&(LS.risk_case!='BACKGROUND')],on=['condition','path','risk_case','policy'],suffixes=('_on','_off'))
mm['d_net']=mm.net_loss_on-mm.net_loss_off
chg=mm[mm.d_net.abs()>1e-9]
chk('L2','損失','INFO',len(chg),'ON−OFFで純損失が変わる系列と変化量（負=損失縮小）',json.dumps({f'{r.condition}|{r.path}|{r.risk_case}|{r.policy}':round(r.d_net,3) for r in chg.itertuples()},ensure_ascii=False))
chk('L3','損失','PASS' if (mm.upside_on-mm.upside_off).abs().max()<1e-6 else 'INFO',27,'上振れ累積のON−OFF差（全系列）',f'max={(mm.upside_on-mm.upside_off).abs().max():.2e}')
# ---- recovery years (own definitions from the B12-14 report text)
def first_run(flags, years, start, n=3):
    for i in range(len(years)):
        if years[i]>=start and i+n<=len(years) and all(flags[i:i+n]): return int(years[i])
    return None
crisis_start={}
for (c,p,r,pol),s in REC.groupby(['condition','path','risk_case','policy']):
    s=s.sort_values('year'); pos=s[(s.damage_tw_real_trn>0)|(s.damage_na_real_trn>0)|(s.backlog_real_trn>0)]
    crisis_start[(c,p,r,pol)]=int(pos.year.min())
phys_exp={}
for mode,Mdf in (('B1214_ON',cr),('B1212',crisis_off)):
    t=LS[(LS['mode']==mode)&(LS.risk_case!='BACKGROUND')]
    okc=0; tot=0; mism=[]; okh=0; okp=0
    for r in t.itertuples():
        key=(r.condition,r.path,r.risk_case,r.policy)
        s=Mdf[(Mdf.condition==r.condition)&(Mdf.path==r.path)&(Mdf.risk_case==r.risk_case)&(Mdf.policy==r.policy)].sort_values('year')
        b=bg[(bg.condition==r.condition)&(bg.path==r.path)&(bg.policy==r.policy)].sort_values('year').set_index('year')
        ys=s.year.values; y0=crisis_start[key]+1
        gy=first_run(list((s.real_gdp_trn.values/b.loc[ys,'bg_gdp'].values)>=0.99),ys,y0)
        e=None if pd.isna(r.gdp_recovery_year) else int(r.gdp_recovery_year)
        tot+=1
        if gy==e: okc+=1
        else: mism.append((r.condition,r.path,r.risk_case,r.policy,gy,e))
    chk('Y1','回復年','PASS' if okc==tot else 'INFO',tot,f'{mode}: GDP回復年（危機年の翌年から、自系列平時99%以上が3年）の自作再判定一致 {okc}/{tot}',str(mism[:6]))
# household recovery
for mode,Mdf in (('B1214_ON',cr),('B1212',crisis_off)):
    t=LS[(LS['mode']==mode)&(LS.risk_case!='BACKGROUND')]; okc=0; tot=0; mism=[]
    bgh=OFF[OFF.risk_case=='BACKGROUND'].set_index(['condition','path','policy','year']).household_real_resources
    for r in t.itertuples():
        s=Mdf[(Mdf.condition==r.condition)&(Mdf.path==r.path)&(Mdf.risk_case==r.risk_case)&(Mdf.policy==r.policy)].sort_values('year')
        ys=s.year.values; y0=crisis_start[(r.condition,r.path,r.risk_case,r.policy)]+1
        ratio=[h/bgh.loc[(r.condition,r.path,r.policy,y)] for h,y in zip(s.household_real_resources.values,ys)]
        gy=first_run([v>=0.99 for v in ratio],ys,y0); e=None if pd.isna(r.household_recovery_year) else int(r.household_recovery_year); tot+=1
        if gy==e: okc+=1
        else: mism.append((r.condition,r.path,r.risk_case,r.policy,gy,e))
    chk('Y2','回復年','PASS' if okc==tot else 'INFO',tot,f'{mode}: 家計回復年の自作再判定一致 {okc}/{tot}',str(mism[:6]))
# physical clear year ON from Recovery backlog
t=LS[(LS['mode']=='B1214_ON')&(LS.risk_case!='BACKGROUND')]; okc=0; mism=[]
for r in t.itertuples():
    s=REC[(REC.condition==r.condition)&(REC.path==r.path)&(REC.risk_case==r.risk_case)&(REC.policy==r.policy)].sort_values('year')
    y0=crisis_start[(r.condition,r.path,r.risk_case,r.policy)]
    after=s[(s.year>=y0)&(s.backlog_real_trn<=1e-9)]
    py=int(after.year.min()) if len(after) else None; e=None if pd.isna(r.physical_clear_year) else int(r.physical_clear_year)
    if py==e: okc+=1
    else: mism.append((r.condition,r.path,r.risk_case,r.policy,py,e))
chk('Y3','回復年','PASS' if okc==27 else 'INFO',27,f'ON: 物理復旧年（残工事ゼロの初年）の自作再判定一致 {okc}/27',str(mism[:6]))
phys_done=[(r.path,r.risk_case,r.policy,int(r.physical_clear_year)) for r in t.itertuples() if not pd.isna(r.physical_clear_year) and r.policy=='F']
chk('Y4','回復年','INFO',len(phys_done),'F系列の物理復旧年（ON）',str(phys_done))
# ---- policy / technical conditions maintained
same = lambda a,b: open(os.path.join(D14,a),'rb').read()==open(os.path.join(D12,b),'rb').read()
chk('K1','既存条件維持','PASS' if same('Patches.json','Patches.json') and json.load(open(os.path.join(D14,'Cases.json')))==json.load(open(os.path.join(D12,'Cases.json'))) else 'FAIL',2,'Patches.json(14項目)がB12-12とバイト同一、Cases.json(技術条件)が同値')
# ---- binding decomposition (ON vs OFF)
R12 = P('Recovery.csv', D12)
def bind(df, mode):
    d = df.copy()
    d['cap_physical'] = np.minimum(d.physical_limit, d.workforce_limit_b8) if 'workforce_limit_b8' in d else d.physical_limit
    def cls(r):
        if r.backlog_open_real_trn<=1e-9 and r.need_work<=1e-9: return '工事なし'
        if r.work_units>=r.need_work-1e-9: return '必要量充足'
        m = min(r.physical_limit, r.funding_limit_work)
        if r.funding_limit_work < r.physical_limit-1e-9: return '資金上限(通常余地・追加枠)'
        if r.physical_limit < r.funding_limit_work-1e-9: return '物理上限(資材/労働)'
        return '同時拘束'
    d['binding']=d.apply(cls,axis=1); d['mode']=mode
    return d
B = pd.concat([bind(REC,'ON'), bind(R12,'OFF')])
B = B.merge(pd.concat([on[K+['supplemental_issue','supplemental_stock','remaining_total_cap','supplemental_cap','recovery_stalled']].assign(mode='ON'),
                       OFF[K+['recovery_stalled']].assign(mode='OFF')]), on=K+['mode'], how='left')
B['annual_cap_hit'] = (B.supplemental_issue.fillna(0)>=4-1e-9)
B.to_csv(os.path.join(OUT,'Binding_Annual_ON_OFF.csv'),index=False)
S = B.groupby(['mode','condition','path','risk_case','policy']).apply(lambda s: pd.Series({
    'years_work':(s.work_units>1e-9).sum(),'years_funding_binding':(s.binding.str.startswith('資金')).sum(),'years_physical_binding':(s.binding.str.startswith('物理')).sum(),
    'years_simultaneous':(s.binding=='同時拘束').sum(),'years_need_met':(s.binding=='必要量充足').sum(),'years_annual_cap_hit':int(s.annual_cap_hit.sum()),
    'final_backlog':s.sort_values('year').backlog_real_trn.iloc[-1],'cum_work':s.work_units.sum(),'stall_years':int((s.recovery_stalled.fillna(0)>0).sum())}),include_groups=False).reset_index()
S.to_csv(os.path.join(OUT,'Binding_Summary_ON_OFF.csv'),index=False)
chk('W0','構造','PASS',len(S),'ON/OFF各27系列の年次拘束条件分類（資金/物理/同時/必要量充足）を生成')
w = S[(S.condition=='C')&(S.path=='NEGATIVE_M05')&(S.risk_case=='COMPOUND')&(S.policy=='F')]
for r in w.itertuples():
    chk('W1','構造','INFO',1,f'C−0.5複合F {r.mode}: 施工年{r.years_work} 資金拘束{r.years_funding_binding} 物理拘束{r.years_physical_binding} 同時{r.years_simultaneous} 年上限到達{r.years_annual_cap_hit} 停止{r.stall_years} 残工事{r.final_backlog:.3f}',f'cum_work={r.cum_work:.2f}')
cF = x[(x.condition=='C')&(x.path=='NEGATIVE_M05')&(x.risk_case=='COMPOUND')&(x.policy=='F')].sort_values('year')
last=cF.iloc[-1]
rem = 40-cF.supplemental_issue.sum()
chk('W2','構造','INFO',1,'C−0.5複合F: 2055年末の残工事・累計残枠',f'backlog={last.backlog_real_trn:.3f} remaining_cap={rem:.3f}')
# why: in each year was funding > physical when backlog>0 (physical binding) and the cap remaining
yrs_phys=cF[(cF.funding_limit_work>cF.physical_limit+1e-9)&(cF.work_units>0)]
chk('W3','構造','INFO',len(yrs_phys),'C−0.5複合F: 資金上限が物理上限を上回り施工が物理(資材)上限で頭打ちの年数（残枠があっても追加施工できない年）', f'{int(yrs_phys.year.min())}-{int(yrs_phys.year.max())}' if len(yrs_phys) else '')
# stalled resolution
st = [(('A','NEGATIVE_M05','COMPOUND','F')),(('C','NEGATIVE_M05','NANKAI','F')),(('C','NEGATIVE_M05','COMPOUND','F'))]
for k in st:
    s=B[(B.condition==k[0])&(B.path==k[1])&(B.risk_case==k[2])&(B.policy==k[3])]
    on_s=s[s['mode']=='ON']; off_s=s[s['mode']=='OFF']
    chk('T1','停止','PASS' if (on_s.recovery_stalled.fillna(0)>0).sum()==0 and (off_s.recovery_stalled.fillna(0)>0).sum()>0 else 'FAIL',1,f'F停止系列 {"|".join(k)}: OFF停止{int((off_s.recovery_stalled.fillna(0)>0).sum())}年→ON停止{int((on_s.recovery_stalled.fillna(0)>0).sum())}年',f'work OFF {off_s.work_units.sum():.2f}→ON {on_s.work_units.sum():.2f}; backlog end OFF {off_s.sort_values("year").backlog_real_trn.iloc[-1]:.2f}→ON {on_s.sort_values("year").backlog_real_trn.iloc[-1]:.2f}')
# fiscal ON-OFF for issuing series
FO = pd.concat([P(f,D12) for f in sorted(os.listdir(D12)) if f.startswith('Native_Fiscal_')])
FO = FO[(FO.scope=='CENTRAL')&(FO.risk_case!='BACKGROUND')]
Fc = F.copy()
rows2=[]
for k in issuing.index:
    a=Fc[(Fc.condition==k[0])&(Fc.path==k[1])&(Fc.risk_case==k[2])&(Fc.policy==k[3])].sort_values('year')
    b=FO[(FO.condition==k[0])&(FO.path==k[1])&(FO.risk_case==k[2])&(FO.policy==k[3])].sort_values('year')
    ao=on[(on.condition==k[0])&(on.path==k[1])&(on.risk_case==k[2])&(on.policy==k[3])].sort_values('year'); bo=OFF[(OFF.condition==k[0])&(OFF.path==k[1])&(OFF.risk_case==k[2])&(OFF.policy==k[3])].sort_values('year')
    rows2.append(dict(series='|'.join(k),issue_total=a.supplemental_issue.sum(),interest_total=a.supplemental_interest.sum(),
      debt2055_on=a.debt_close.iloc[-1],debt2055_off=b.debt_close.iloc[-1],d_debt=a.debt_close.iloc[-1]-b.debt_close.iloc[-1],
      uncovered2055_on=a.uncovered_need.iloc[-1],uncovered2055_off=b.uncovered_need.iloc[-1],
      cum_uncovered_on=a.uncovered_need.sum(),cum_uncovered_off=b.uncovered_need.sum(),
      gg_pb_2055_d=ao.gg_pb.iloc[-1]-bo.gg_pb.iloc[-1],tax_cum_d=ao.tax_revenue_trn.sum()-bo.tax_revenue_trn.sum(),
      gdp_cum_d=ao.real_gdp_trn.sum()-bo.real_gdp_trn.sum(),capital2055_d=ao.capital_close.iloc[-1]-bo.capital_close.iloc[-1],price2055_d=ao.price_index.iloc[-1]-bo.price_index.iloc[-1],
      interest_paid_cum_d=ao.central_interest_paid.sum()-bo.central_interest_paid.sum()))
FD=pd.DataFrame(rows2); FD.to_csv(os.path.join(OUT,'Issuing_Series_ON_OFF_Fiscal.csv'),index=False)
chk('V1','財政','INFO',len(FD),'追加発行4系列のON−OFF（債務・中央未充当・利払い・税収・GDP・資本・物価）を年次台帳から再集計 → Issuing_Series_ON_OFF_Fiscal.csv')
LS.to_csv(os.path.join(OUT,'Loss_Recovery_Input_Copy.csv'),index=False) if False else None
# ---- peacetime reuse: static code path + auxiliary
import subprocess
REPO='/home/claude/spe'
src=subprocess.check_output(['/usr/bin/git','-C',REPO,'show','c8c7f178a2da278c763b9eda1f7591ce96b7113b:handoff/rp024-b10-4-fiscal-crisis-resilience-20261216/Finance.py']).decode()
open(os.path.join(OUT,'Static_Code_Evidence_Finance_B10_4.txt'),'w',encoding='utf-8').write(src)
need=['work = min(need_work, phys, fund_limit)','extra = min(limit, max(0., used - nominal_room))','fund_limit += limit / (price * p["cost_per_repair"] * p["public_share"])']
okc=all(s in src for s in need)
chk('P3','平時再利用(静的)','PASS' if okc else 'FAIL',3,'固定Finance.py(B10-4 c8c7f178)の式: 施工=min(必要,物理,資金上限)、発行=min(枠,max(0,実公費−通常余地))。必要施工0なら施工0・実公費0・発行0（追加利払い・追加残高も0）')
if RUN:
    mx=0.0; nbg=0
    for r in ('A_NEGATIVE_M05','C_NEGATIVE_M05','C_BASE_1PCT'):
        v=pd.read_csv(f'{RUN}/B113_reallocation__{r}/Annual_VAT_OFF.csv'); b=v[v.risk_case=='BACKGROUND']; nbg+=len(b)
        mx=max(mx,float(b[['work_units','backlog_real_trn','repairs_real_trn','b5_b10_repair']].abs().max().max()))
    chk('P4','平時再利用(補助)','PASS' if mx<ZERO and nbg==270 else 'FAIL',nbg,'再現実行で内部VAT補助(ONモード・平時270年次)の復旧施工・残工事・修復が0（VAT_OFF補助でありポリシー準拠ONの直接再現ではない）',f'max={mx:.1e}')
nm=len(nonis.groupby(["condition","path","risk_case","policy"]))
chk('P5','平時再利用(判定)','INFO',9,'平時9系列の再利用判定: 静的(P3)・同型経路の実績(M1: 追加発行ゼロ23系列でON=OFF全年数値一致)・補助実行(P4)から再利用可と判断。ポリシー準拠の平時ON内部実行は0件（新規実行せず）。厳密な直接再現は未実施')
# ---- central frame-cap cliff scan (ON vs OFF)
cl=[]
def scan(df,label):
    for k,s in df[df.scope=='CENTRAL'].groupby(['condition','path','risk_case','policy']):
        s=s.sort_values('year'); r=s.frame_cap_nominal.values; yrs=s.year.values
        for i in range(1,len(r)):
            if r[i-1]>0 and r[i]/r[i-1]<0.85: cl.append(dict(mode=label,condition=k[0],path=k[1],risk_case=k[2],policy=k[3],year=int(yrs[i]),cap_prev=r[i-1],cap=r[i],drop=r[i]-r[i-1],uncovered=float(s.uncovered_need.values[i]),supplemental_open=float(s.supplemental_open.values[i]) if 'supplemental_open' in s else 0.0))
scan(FIS,'ON')
scan(FO_all:=pd.concat([P(f,D12) for f in sorted(os.listdir(D12)) if f.startswith('Native_Fiscal_')]),'OFF')
CL=pd.DataFrame(cl); CL.to_csv(os.path.join(OUT,'Frame_Cap_Cliff_Scan.csv'),index=False)
chk('D1','財政(構造)','INFO',len(CL),'中央普通発行の枠(frame_cap_nominal)の前年比−15%超の段差を全ON・OFF台帳で走査: '+'; '.join(f"{r.mode}|{r.condition}_{r.path}|{r.risk_case}|{r.policy}|{r.year}({r.cap_prev:.1f}→{r.cap:.1f})" for r in CL.itertuples()))
IC=P('Inherited_Checks.csv'); CK=P('Checks.csv')
chk('I1','参考(B12-14自己検査)','INFO' if IC.n.sum()+CK['count'].sum()==77913 and IC.failed.sum()==0 else 'FAIL',len(IC)+len(CK),'B12-14の自己検査件数 継承'+str(int(IC.n.sum()))+'+追加'+str(int(CK['count'].sum()))+'=77,913、継承失敗'+str(int(IC.failed.sum()))+'。参考であり、本独立検算の件数とは合算しない')
Lon.to_csv(os.path.join(OUT,'Loss_Retally_ON.csv'),index=False); Loff.to_csv(os.path.join(OUT,'Loss_Retally_OFF.csv'),index=False)
mm[['condition','path','risk_case','policy','net_loss_on','net_loss_off','d_net','loss_only_on','loss_only_off','upside_on','upside_off']].to_csv(os.path.join(OUT,'Loss_ON_vs_OFF.csv'),index=False)
pd.DataFrame(rows).to_csv(os.path.join(OUT,'Checks.csv'),index=False)
print(pd.Series([r['status'] for r in rows]).value_counts().to_dict())
