"""B12-15 比較UI(Comparison_Standalone.html)の独立検証（自作。納品のCheck_UI.py/Build_UI.pyは使わない）。UIは一切変更しない。
使い方: python3 -I CheckUI15.py <B12-14原本dir> <B12-12原本dir> <出力dir> <chromium>
事前宣言: 画面値とCSVの照合は相対1e-12または絶対1e-9。390 CSS px・オフライン。Android実機・他ブラウザは未検証。"""
import sys, os, re, io, csv, gzip, json, math
from base64 import b64decode
from urllib.parse import unquote
import pandas as pd, numpy as np
from playwright.sync_api import sync_playwright
D14, D12, OUT, CHROME = [os.path.abspath(a) for a in sys.argv[1:5]]
os.makedirs(OUT, exist_ok=True)
rows=[]
def chk(cid,kind,status,desc,detail=''):
    rows.append(dict(id=cid,kind=kind,status=status,desc=desc,detail=detail)); print(f'[{status}] {cid} {desc} {detail}')
def close(a,b): 
    if a is None or (isinstance(a,float) and math.isnan(a)): return b is None or (isinstance(b,float) and math.isnan(b))
    if b is None or (isinstance(b,float) and math.isnan(b)): return False
    return math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-9)
def load(d):
    h=open(os.path.join(d,'Comparison_Standalone.html'),encoding='utf-8').read()
    p=json.loads(gzip.decompress(b64decode(re.search(r'<script id="offline-data" type="application/octet-stream">([^<]+)</script>',h)[1])))
    return h,p
H,PL=load(D14); H12,PL12=load(D12)
FIELDS=list(json.loads(re.search(r'const fields=(\{[^\n]+\});',H)[1]).keys())
ON=pd.read_csv(os.path.join(D14,'Annual_ON.csv')); OFF=pd.read_csv(os.path.join(D14,'Annual_OFF.csv'))
for d in (ON,OFF): d['route']=d.condition+'_'+d.path
# ---- U-DATA
res={}
for mode,df in (('B1214_ON',ON),('B1212',OFF)):
    n=bad=0
    for route in ('A_NEGATIVE_M05','C_NEGATIVE_M05','C_BASE_1PCT'):
        data=PL['series'][route][mode]; assert len(data)==360,(route,mode,len(data))
        idx={(r.risk_case,r.policy,int(r.year)):r for r in df[df.route==route].itertuples()}
        for row in data:
            r=idx.get((row[2],row[3],int(row[4])))
            if r is None: bad+=1; continue
            for j,f in enumerate(FIELDS):
                n+=1; v=row[6+j]; b=getattr(r,f,np.nan)
                if not close(v,None if pd.isna(b) else float(b)): bad+=1
            n+=1; bad+=int(bool(row[5])!=(str(r.converged)=='True'))
    res[mode]=(n,bad)
chk('U1','UI(データ)','PASS' if all(b==0 for _,b in res.values()) else 'FAIL','内蔵データのB12-14 ON・B12-12 OFF(各1,080行×36指標+収束旗)をCSVと全セル照合',str(res))
fixed=[v for v in PL['series']['C_NEGATIVE_M05'] if v not in ('B1214_ON','B1212')]
def keyed(rows): return {(r[2],r[3],int(r[4])):r for r in rows}
def eqv(a,b,strict=True):
    ext=a[len(b):]
    if strict and any(e is not None for e in ext): return False
    a=a[:len(b)]
    return all((x==y) or (isinstance(x,(int,float)) and isinstance(y,(int,float)) and not isinstance(x,bool) and math.isclose(x,y,rel_tol=1e-12,abs_tol=1e-9)) for x,y in zip(a,b)) and len(a)>=len(b)
def same_ver(v,strict=True):
    out=True
    for r in PL['series']:
        A,B=keyed(PL['series'][r][v]),keyed(PL12['series'][r].get(v,[]))
        if A.keys()!=B.keys() or not all(eqv(A[k],B[k],strict) for k in A): out=False
    return out
same=all(same_ver(v) for v in fixed); same2=same_ver('B1212',False)
chk('U2','UI(固定参考)','PASS' if same and same2 else 'FAIL','固定参考7版(B11-5更新優先/一律・B10・B10ON・B9・B11-2・B11-3)の内蔵行が、B12-12固定版の内蔵データと完全一致（追加8指標は空欄）、B12-12 OFFは共通28指標が一致',str(fixed))
LS=pd.read_csv(os.path.join(D14,'Loss_and_Recovery_Summary.csv'))
sm=PL['summaries']; bads=0; ns=0
for s in sm:
    if s['mode'] not in ('B1214_ON','B1212'): continue
    r=LS[(LS['mode']==s['mode'])&(LS.condition==s['condition'])&(LS.path==s['path'])&(LS.risk_case==s['risk_case'])&(LS.policy==s['policy'])]
    ns+=1
    if len(r)!=1: bads+=1; continue
    r=r.iloc[0]
    for k in ('net_loss','loss_only','upside','signed_sq_bg','signed_own_bg','total_issue','total_interest','backlog_real_trn_2055','physical_clear_year','gdp_recovery_year','household_recovery_year','fiscal_recovery_year','stall_onset','demand_bound_years','peacetime_demand_bound_years'):
        if k in s:
            a=s[k]; b=r[k]; 
            if a in ('',None) and (pd.isna(b)): continue
            try:
                if not close(float(a),float(b)): bads+=1
            except Exception: bads+=int(str(a)!=str(b))
chk('U3','UI(データ)','PASS' if bads==0 and ns==72 else 'FAIL','内蔵の回復・損失集計72件をLoss_and_Recovery_Summary.csvと照合',f'n={ns} bad={bads}')
links=re.findall(r'<a href="(data:[^"]+)" download="([^"]+)"',H); lk={n:b64decode(u.split(',',1)[1]) for u,n in links}
ok=all(lk.get(n)==open(os.path.join(D14,n),'rb').read() for n in ('Loss_and_Recovery_Summary.csv','Source_Receipts.csv','Report.md')) and len(links)==3
chk('U4','UI(参照)','PASS' if ok else 'FAIL','画面の参考リンク3件がB12-14のLoss_and_Recovery_Summary.csv・Source_Receipts.csv・Report.mdと実バイト一致')
# text/labeling checks
vis=re.sub(r'<script id="offline-data"[^>]*>[^<]+</script>','',H); vis=re.sub(r'href="data:[^"]+"','',vis)
labels_ok=('有限危機資金調達 ON（診断）' in vis and '政策準拠 OFF（固定対照）' in vis and '正式未採用' in vis and '政策優劣の判定には使えません' in vis and '条件付き中央債務は残高' in vis)
bad_words=[w for w in ('採用推奨','最良','最適','ランキング','優れて') if w in vis]
chk('U5','UI(表示)','PASS' if labels_ok and not bad_words else 'FAIL','政策準拠OFFと診断ONの区別、正式未採用、条件付き債務=残高の注記、政策優劣を示さない表示（禁止語なし）',str(bad_words))
chk('U6','UI(表示)','INFO' if 'N/A' in vis or '未計算' in vis else 'FAIL','未計算・適用外はN/A表示、新版一律納入は未計算と明記')
# ---- browser
ops=dict(select=0,views=0,cells=0,export=0,export_cells=0,chart=0,summary=0,overflow=0)
errors=[]; requests=[]; fails=[]
OFFi={(r.route,r.risk_case,r.policy,int(r.year)):r for r in OFF.itertuples()}
ONi={(r.route,r.risk_case,r.policy,int(r.year)):r for r in ON.itertuples()}
import tempfile, shutil
with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
    f=os.path.join(td,'Comparison_Standalone.html'); shutil.copy(os.path.join(D14,'Comparison_Standalone.html'),f)
    br=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    pg=br.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    pg.context.set_offline(True)
    pg.on('request',lambda r:requests.append(r.url)); pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    pg.goto('file://'+f); pg.locator('#annual tbody tr').first.wait_for()
    first=pg.input_value('#version'); nm=pg.locator('#metric option').count()
    chk('B0','UI(操作)','PASS' if first=='B1214_ON' and nm==36 else 'FAIL','初期表示はB12-14 ON、指標36',f'{first}/{nm}')
    pg.uncheck('#own'); pg.uncheck('#common')
    for mode,src in (('B1214_ON',ONi),('B1212',OFFi)):
        pg.select_option('#version',mode); ops['select']+=1
        for route in ('A_NEGATIVE_M05','C_NEGATIVE_M05','C_BASE_1PCT'):
            pg.select_option('#route',route)
            for risk in ('BACKGROUND','TAIWAN','NANKAI','COMPOUND'):
                pg.select_option('#risk',risk)
                for m in FIELDS:
                    pg.select_option('#metric',m); ops['select']+=1
                    vals=pg.eval_on_selector_all('#annual tbody tr',"rows=>rows.map(r=>[...r.querySelectorAll('td')].map(c=>c.dataset.value??null))")
                    if len(vals)!=30: fails.append((mode,route,risk,m,'rows',len(vals))); continue
                    for y,row in enumerate(vals,2026):
                        for pol,v in zip(('SQ','F','N3'),row):
                            want=getattr(src[(route,risk,pol,y)],m); want=None if pd.isna(want) else float(want)
                            ok=(v is None and want is None) or (v is not None and want is not None and close(float(v),want))
                            ops['cells']+=1
                            if not ok: fails.append((mode,route,risk,m,y,pol,v,want))
                    ops['views']+=1
                    if not pg.evaluate('document.documentElement.scrollWidth<=390 && innerWidth===390'): fails.append(('overflow',mode,route,risk,m))
                    else: ops['overflow']+=1
    chk('B1','UI(操作)','PASS' if not fails else 'FAIL',f"390 CSS px・オフラインで ON/OFF×3経路×4危機×36指標={ops['views']}ビューの表セル{ops['cells']}件をCSVと照合し、横溢れなしを確認",f'fails={len(fails)} {fails[:3]}')
    # difference basis: ON minus OFF (b1212)
    pg.select_option('#version','B1214_ON'); pg.select_option('#route','C_NEGATIVE_M05'); pg.select_option('#risk','COMPOUND')
    cnt=0; badd=[]
    for m in ('real_gdp_trn','central_debt','central_uncovered_need','supplemental_issue','backlog_real_trn','work_units','tax_revenue_trn','capital_close'):
        pg.select_option('#metric',m); pg.select_option('#basis','b1212'); pg.uncheck('#cumulative'); ops['select']+=3
        vals=pg.eval_on_selector_all('#annual tbody tr',"rows=>rows.map(r=>[...r.querySelectorAll('td')].map(c=>c.dataset.value??null))")
        for y,row in enumerate(vals,2026):
            for pol,v in zip(('SQ','F','N3'),row):
                a=getattr(ONi[('C_NEGATIVE_M05','COMPOUND',pol,y)],m); b=getattr(OFFi[('C_NEGATIVE_M05','COMPOUND',pol,y)],m)
                w=None if (pd.isna(a) or pd.isna(b)) else float(a)-float(b); cnt+=1
                if not ((v is None and w is None) or (v is not None and w is not None and close(float(v),w))): badd.append((m,y,pol,v,w))
        pg.check('#cumulative'); vals=pg.eval_on_selector_all('#annual tbody tr',"rows=>rows.map(r=>[...r.querySelectorAll('td')].map(c=>c.dataset.value??null))")
        for pol,idx in (('F',1),):
            tot=math.fsum(float(getattr(ONi[('C_NEGATIVE_M05','COMPOUND',pol,y)],m))-float(getattr(OFFi[('C_NEGATIVE_M05','COMPOUND',pol,y)],m)) for y in range(2026,2056))
            v=vals[-1][idx]; cnt+=1
            if v is None or not close(float(v),tot): badd.append((m,'cum',pol,v,tot))
        pg.uncheck('#cumulative')
    chk('B2','UI(操作)','PASS' if not badd else 'FAIL',f'「政策準拠OFFとの差」「年次差の累積」(ON−OFF)をC−0.5複合・8指標で自前計算と照合 {cnt}件',str(badd[:3]))
    # own / sq baselines
    badb=[]; cnt=0
    for basis in ('own','sq'):
        pg.select_option('#basis',basis); pg.select_option('#metric','real_gdp_trn'); ops['select']+=2
        vals=pg.eval_on_selector_all('#annual tbody tr',"rows=>rows.map(r=>[...r.querySelectorAll('td')].map(c=>c.dataset.value??null))")
        for y,row in enumerate(vals,2026):
            for pol,v in zip(('SQ','F','N3'),row):
                a=ONi[('C_NEGATIVE_M05','COMPOUND',pol,y)].real_gdp_trn; b=ONi[('C_NEGATIVE_M05','BACKGROUND','SQ' if basis=='sq' else pol,y)].real_gdp_trn
                cnt+=1
                if v is None or not close(float(v),a-b): badb.append((basis,y,pol))
    chk('B3','UI(操作)','PASS' if not badb else 'FAIL',f'同施策平時差・共通SQ平時差の表示値を自前計算と照合 {cnt}件',str(badb[:3]))
    # summary text
    pg.select_option('#basis','level'); pg.select_option('#version','B1214_ON'); pg.select_option('#route','C_NEGATIVE_M05'); pg.select_option('#risk','COMPOUND'); ops['select']+=4
    txt=pg.inner_text('#recovery-summary')
    LSr=LS[(LS['mode']=='B1214_ON')&(LS.path=='NEGATIVE_M05')&(LS.condition=='C')&(LS.risk_case=='COMPOUND')&(LS.policy=='F')].iloc[0]
    need=['純損失','損失年のみ','上振れ','復旧停止 なし','累積追加発行 36.49','累積追加利払い 1.5','2055残工事 6.92']
    miss=[w for w in need if w not in txt]
    chk('B4','UI(操作)','PASS' if not miss else 'FAIL','ON・C−0.5複合の集計表示（純損失/損失年のみ/上振れ/復旧停止なし/累積発行36.49/利払い1.5/2055残工事6.92）',f'miss={miss}')
    pg.select_option('#version','B1212'); ops['select']+=1; txt0=pg.inner_text('#recovery-summary')
    chk('B5','UI(操作)','PASS' if '復旧停止 2049年〜' in txt0 and '累積追加発行 0' in txt0 else 'FAIL','OFF切替でC−0.5複合Fの復旧停止2049年〜・追加発行0が表示される')
    # export link
    pg.select_option('#version','B1214_ON'); pg.select_option('#risk','NANKAI'); ops['select']+=2
    href=pg.get_attribute('#csv','href'); dl=pg.get_attribute('#csv','download')
    ex=list(csv.DictReader(io.StringIO(unquote(href.split(',',1)[1])))); okx=len(ex)==90; bx=0
    for r in ex:
        w=ONi[('C_NEGATIVE_M05','NANKAI',r['policy'],int(r['year']))]
        for m in FIELDS:
            ops['export_cells']+=1
            a=r[m]; b=getattr(w,m)
            if not ((a=='' and pd.isna(b)) or (a!='' and not pd.isna(b) and close(float(a),float(b)))): bx+=1
    ops['export']+=1
    chk('B6','UI(操作)','PASS' if okx and bx==0 and dl=='C_NEGATIVE_M05__B1214_ON__NANKAI__Display.csv' else 'FAIL',f"CSV出力(ON・C−0.5南海 90行×36指標={ops['export_cells']}セル)が台帳と一致、ファイル名正常",f'{dl} bad={bx}')
    # chart changes
    pg.select_option('#metric','real_gdp_trn'); pg.select_option('#risk','COMPOUND'); pg.select_option('#basis','level'); a=pg.eval_on_selector('#chart','c=>c.toDataURL()')
    pg.select_option('#basis','b1212'); b=pg.eval_on_selector('#chart','c=>c.toDataURL()'); pg.check('#cumulative'); c=pg.eval_on_selector('#chart','c=>c.toDataURL()')
    chk('B7','UI(操作)','PASS' if a!=b and b!=c else 'FAIL','グラフ(canvas)が絶対水準・OFF差・累積で再描画される（3状態が相違）')
    pg.uncheck('#cumulative')
    # unavailable versions
    pg.select_option('#basis','level'); pg.select_option('#version','B113'); pg.select_option('#risk','BACKGROUND'); st=pg.inner_text('#status'); ops['select']+=3
    chk('B8','UI(表示)','PASS' if ('未計算' in st or 'N/A' in pg.inner_text('#annual')) else 'INFO','限定範囲版の平時など未計算条件での表示',st)
    # policy toggle & baselines
    pg.select_option('#version','B1214_ON'); pg.select_option('#risk','COMPOUND'); pg.check('#own'); pg.check('#common'); ncol=pg.locator('#annual thead th').count()
    pg.uncheck('#policies input[value=F]'); pg.uncheck('#policies input[value=N3]'); ncol2=pg.locator('#annual thead th').count(); ops['select']+=5
    chk('B9','UI(操作)','PASS' if ncol>ncol2>=2 else 'FAIL','施策・基準線の切替で列数が変化',f'{ncol}->{ncol2}')
    if requests!=['file://'+f] and any(not r.startswith('file://') for r in requests): ext=[r for r in requests if not r.startswith('file://')]
    else: ext=[]
    ver=br.version; br.close()
chk('B10','UI(安全)','PASS' if not errors and not ext else 'FAIL','コンソール/ページエラー0、外部通信0（CSP default-src none）',f'errors={errors[:2]} ext={ext[:2]}')
chk('B11','UI(範囲)','未検証','Android実機・他ブラウザ・実利用者の操作は未検証。Chromium '+ver+' ヘッドレス390px限定')
chk('B12','件数','INFO','機械照合セルと実操作件数の区別',json.dumps(ops))
pd.DataFrame(rows).to_csv(os.path.join(OUT,'UI_Checks.csv'),index=False)
json.dump(dict(browser=ver,viewport_css=390,offline=True,ops=ops,errors=len(errors),external_requests=len(ext)),open(os.path.join(OUT,'UI_Verification_Independent.json'),'w'),ensure_ascii=False,indent=1)
print(pd.Series([r['status'] for r in rows]).value_counts().to_dict())
