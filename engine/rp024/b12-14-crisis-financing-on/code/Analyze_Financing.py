"""Verify finite financing and compare the 27 actual crisis paths."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import shutil
import sys

from Run_Financing import verified

ROUTES=('A_NEGATIVE_M05','C_NEGATIVE_M05','C_BASE_1PCT')
EVENT={'TAIWAN':2027,'NANKAI':2031,'COMPOUND':2031}
POLICIES=('SQ','F','N3')
MODE='B113_reallocation'
EXTRA=('supplemental_interest','supplemental_stock','remaining_total_cap','supplemental_cap',
       'funding_limit_work','physical_limit','ordinary_room_nominal','recovery_stalled')
KEY=('condition','path','risk_case','policy','year')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('engine','cache','work','base','audit','out'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    import Analyze as inherited
    from UI import FIELDS
    from Integrate import first_three
    read,write,key=inherited.read,inherited.write,inherited.key
    a.out.mkdir(parents=True,exist_ok=True)
    n=Counter()
    worst=Counter()
    fails=[]
    def eq(name,x,y,k='',tol=1e-9):
        err=abs(x-y)
        n[name]+=1
        worst[name]=max(worst[name],err)
        if not math.isfinite(err) or err>tol:
            fails.append(dict(check=name,key=str(k),actual=x,expected=y,error=err,tol=tol))
    code=verified(a.engine,'Analyze.py').decode()
    edits={
      '            check("wanted",a("ordinary_wanted"),a("ordinary_finance")*rate)':
      '            check("wanted",a("ordinary_wanted"),a("ordinary_finance")*q["neutral"]+a("b129_uplift")-a("b129_deduction")+a("b129_expansion"))',
      '                check("OFF_supplemental",v("supplemental_issue"),0.)':
      '                if scope not in ("CENTRAL","GENERAL_GOVERNMENT"): check("noncentral_supplemental",v("supplemental_issue"),0.)'}
    for old,new in edits.items():
        assert code.count(old)==1
        code=code.replace(old,new)
    ns=dict(vars(inherited),__name__='B1214_inherited')
    exec(compile(code,'fixed inherited analyzer with ON accounting','exec'),ns)
    checked=a.work/'checked'
    ns['run'](a.work,a.cache,checked)
    checks=read(checked/'Checks.csv')
    write(a.out/'Inherited_Checks.csv',checks)
    fail_path=checked/'Check_Failures.csv'
    if fail_path.exists():
        shutil.copyfile(fail_path,a.out/fail_path.name)
    for name in ('Patches.json','Cases.json'):
        assert (a.work/name).read_bytes()==verified(a.base,name)
    for name in ('Patches.json','Cases.json','Jobs.json'):
        shutil.copyfile(a.work/name,a.out/name)
    old_vat=verified(a.base,'VAT.csv')
    assert old_vat
    pilot_ref={(r['condition'],r['path'],r['policy'],r['year']):r for r in read(a.base/'VAT.csv') if r['scenario']=='VAT_OFF'}
    old_annual=read(a.base/'Annual.csv')
    assert (a.base/'Annual.csv').read_bytes()==verified(a.base,'Annual.csv')
    old_index={key(r):r for r in old_annual}
    known_stalls={(r['route'],r['risk_case'],r['policy']):int(float(r['stall_onset']))
                  for r in read(a.audit/'Results/Recovery_Stall_Summary.csv') if r['stalled']=='1'}
    assert known_stalls=={('A_NEGATIVE_M05','COMPOUND','F'):2054,
                          ('C_NEGATIVE_M05','COMPOUND','F'):2049,('C_NEGATIVE_M05','NANKAI','F'):2051}
    rows_on={}
    rows_off={}
    aux_total=0
    recovery=[]
    capital=[]
    vat=[]
    peace=[]
    for route in ROUTES:
        root=a.work/'native'/f'{MODE}__{route}'
        for name in ('Dependencies.json','Schedule.json','Validation.json'):
            p=root/name
            if name!='Validation.json':
                assert p.read_bytes()==verified(a.base,f'{route}_{name}')
            shutil.copyfile(p,a.out/f'{route}_{name}')
        shutil.copyfile(a.work/'staged'/f'{MODE}__{route}'/'Execution.log',a.out/f'{route}_Native.log')
        guard=(a.work/'staged'/f'{MODE}__{route}'/'Native_Entry.py').read_text()
        assert """code = code.replace("job[3] == 'COMPOUND'", "job[3] != 'BACKGROUND'")""" in guard
        aux=read(root/'Annual_VAT_OFF.csv')
        assert len(aux)==90
        aux_total+=len(aux)
        for row in aux:
            assert row['scenario']=='VAT_OFF' and row['risk_case']=='BACKGROUND' and row['resolution_converged']=='True'
        write(a.out/f'Internal_VAT_{route}.csv',[{f:r[f] for f in (*KEY,'scenario','real_gdp_trn','nominal_gdp_trn','resolution_converged')} for r in aux])
        vat_rows=read(root/'VAT_Trace.csv')
        pilot=[r for r in vat_rows if r['scenario']=='VAT_OFF']
        assert len(pilot)==30
        for row in pilot:
            assert row==pilot_ref[row['condition'],row['path'],row['policy'],row['year']]
            eq('fixed_VAT_pilot_trace',1.,1.)
        vat.extend(vat_rows)
        raw=read(root/'Annual_BASE.csv')
        fisc=read(root/'Fiscal_BASE.csv')
        assert len(raw)==270 and len(fisc)==1080
        prev_fiscal={}
        old_bg_fisc=verified(a.base,f'Native_Fiscal_{route}__BACKGROUND.csv')
        assert old_bg_fisc
        fixed_fisc={(r['policy'],r['year']):r for r in read(a.base/f'Native_Fiscal_{route}__BACKGROUND.csv') if r['scope']=='CENTRAL'}
        for risk in EVENT:
            tag=f'{MODE}__{route}__{risk}.csv'
            rr=[r for r in raw if r['risk_case']==risk]
            ff=[r for r in fisc if r['risk_case']==risk]
            assert len(rr)==90 and len(ff)==360 and len({key(r) for r in rr})==90
            write(a.out/f'Native_Annual_{route}__{risk}.csv',rr)
            write(a.out/f'Native_Fiscal_{route}__{risk}.csv',ff)
            ff_c={key(r):r for r in ff if r['scope']=='CENTRAL'}
            ref_a={key(r):r for r in read(a.base/f'Native_Annual_{route}__{risk}.csv')}
            ref_c={key(r):r for r in read(a.base/f'Native_Fiscal_{route}__{risk}.csv') if r['scope']=='CENTRAL'}
            for kind in ('Annual','Fiscal'):
                verified(a.base,f'Native_{kind}_{route}__{risk}.csv')
            ann={key(r):r for r in read(checked/'Annual'/tag)}
            capital.extend(read(checked/'Investment'/tag))
            recovery.extend(read(checked/'Recovery'/tag))
            for pol in POLICIES:
                hist=[0.,0.]
                stock=0.
                prev_u=1.
                for r in sorted((x for x in rr if x['policy']==pol),key=lambda x:int(x['year'])):
                    k=key(r)
                    yr=int(r['year'])
                    f=ff_c[k]
                    old=ref_a[k]
                    f_off=ref_c[k]
                    d=lambda f:float(r[f])
                    b=lambda f:d('b5_b10_'+f)
                    c=lambda field:float(f[field])
                    issue=c('supplemental_issue')
                    limit=min(4.,max(0.,40.-stock)) if 2028<=yr<=2055 else 0.
                    eq('issue_open_stock',c('supplemental_open'),stock,k)
                    eq('remaining_issue_limit',d('supplemental_cap'),limit,k)
                    eq('issue_nonnegative_upper',max(-issue,issue-limit,0.),0.,k)
                    eq('issue_against_public_cost',issue,min(limit,max(0.,d('work_units')*.6*d('recovery_trial_price')-d('ordinary_room_nominal'))),k,1e-6)
                    eq('public_cost_coefficient',d('public_reconstruction_real_trn'),d('work_units')*.6,k)
                    eq('public_cost_display_price',d('public_reconstruction_nominal_trn'),d('public_reconstruction_real_trn')*d('b5_b7_recovery_price'),k,1e-6)
                    eq('issue_report_agrees',issue,d('supplemental_issue'),k)
                    eq('closing_issue_stock',c('supplemental_close'),stock+issue,k)
                    eq('issue_interest_lag',c('supplemental_interest'),stock*c('effective_interest_rate'),k)
                    eq('ordinary_plus_extra',c('ordinary_issuance')+issue,c('net_issuance'),k)
                    eq('balance_background_dependency',d('background_need'),float(fixed_fisc[pol,str(max(2026,yr-1))]['need']),k,1e-6)
                    eq('filter_two_year_lag',b('b129_level'),min(hist[-2:]),k)
                    want,cap=b('ordinary_wanted'),b('ordinary_funding_cap')
                    removed=min(cap,want)-min(cap,max(0.,want-b('b129_expansion')))
                    eq('filter_removed',d('b5_b1211_excluded'),removed,k)
                    y,capacity,desired=(d(x) for x in ('real_gdp_trn','supply_potential_real_trn','desired_real_trn'))
                    decision_demand=desired-removed
                    obs=1-y/decision_demand if y>=capacity and decision_demand>y else 0.
                    eq('filter_current_signal',d('b5_b1211_filtered_signal'),obs,k)
                    eq('income_prior_utilization',d('b5_b125_utilization'),prev_u,k)
                    if route.startswith('A_') and pol=='N3':
                        sq=next(x for x in rr if x['policy']=='SQ' and x['year']==r['year'])
                        eq('A_F1',b('legacy_demand_core'),float(sq['b5_b10_legacy_demand_core']),k)
                    eq('technology',b('technology'),(1.01 if route=='C_BASE_1PCT' else .995)**(yr-2026),k)
                    eq('finite_issue_convergence',max(0.,d('supplemental_issue_residual')-1e-9),0.,k,0.)
                    assert r['resolution_converged']=='True'
                    hist.append(obs)
                    prev_u=y/capacity
                    stock+=issue
                    for mode,native,finance,annual,result in [('ON',r,f,ann[k],rows_on),
                                                               ('OFF',old,f_off,old_index[k],rows_off)]:
                        z={f:annual.get(f,'') for f in dict.fromkeys((*KEY,'converged','binding',*FIELDS,'implicit_gdp_deflator'))}
                        for f0 in ('supplemental_issue','supplemental_interest','ordinary_issuance'):
                            z[f0]=float(finance[f0])
                        for f0 in ('work_units','backlog_real_trn','physical_limit','funding_limit_work','ordinary_room_nominal'):
                            z[f0]=float(native[f0])
                        z.update(mode=mode,supplemental_stock=float(finance['supplemental_close']),
                                 remaining_total_cap=max(0.,40.-float(finance['supplemental_close'])) if mode=='ON' else None,
                                 supplemental_cap=float(native.get('supplemental_cap') or 0.))
                        z['price_index']=float(z['implicit_gdp_deflator'])/(600./580.)*100
                        z['supply_binding']=None if yr==2026 else int(z['binding']=='SUPPLY')
                        result[k]=z
        for pol in POLICIES:
            for y in range(2026,2056):
                k=(route[0],route[2:],'BACKGROUND',pol,str(y))
                prior=old_index[k]
                f=fixed_fisc[pol,str(y)]
                for field in ('work_units','backlog_real_trn','supplemental_issue'):
                    eq('reused_peace_'+field,float(prior[field]),0.,k)
                eq('reused_peace_supplemental_interest',float(f['supplemental_interest']),0.,k)
                eq('reused_peace_supplemental_stock',float(f['supplemental_close']),0.,k)
                r={name:prior.get(name,'') for name in dict.fromkeys((*KEY,'converged','binding',*FIELDS,'implicit_gdp_deflator'))}
                r.update(supplemental_interest=0.,supplemental_stock=0.,remaining_total_cap=None,
                         supplemental_cap=0.,physical_limit=None,funding_limit_work=None,ordinary_room_nominal=None)
                rows_on[k]=dict(r,mode='REUSED_OFF_PEACE')
                rows_off[k]=dict(r,mode='OFF')
                peace.append(dict(route=route,policy=pol,year=y,issue=0.,work=0.,
                                  background_need=float(f['need']),source='B1212_FIXED_OFF_REUSED'))
    assert len(rows_on)==len(rows_off)==360*len(ROUTES)
    def numeric(r,f):
        x=r.get(f)
        return float(x) if x not in ('',None,'N/A') else None
    def stop(rows):
        return next((int(r['year']) for i,r in enumerate(rows) if i and any(float(q['work_units'])>1e-9 for q in rows[:i])
                     and all(float(q['work_units'])<=1e-9 and float(q['backlog_real_trn'])>1e-9 for q in rows[i:])),None)
    summary=[]
    for mode,data in [('ON',rows_on),('OFF',rows_off)]:
        for route in ROUTES:
            for risk in ('BACKGROUND',*EVENT):
                for pol in POLICIES:
                    ki=lambda risk0,p0,y:(route[0],route[2:],risk0,p0,str(y))
                    years=range(2026,2056)
                    series=[data[ki(risk,pol,y)] for y in years]
                    bg=[data[ki('BACKGROUND',pol,y)] for y in years]
                    sq=[data[ki('BACKGROUND','SQ',y)] for y in years]
                    gap=[float(r['real_gdp_trn'])-float(b['real_gdp_trn']) for r,b in zip(series,bg)]
                    loss=math.fsum(max(0.,-x) for x in gap)
                    upside=math.fsum(max(0.,x) for x in gap)
                    net=-math.fsum(gap)
                    eq('net_loss_identity',net,loss-upside,(mode,route,risk,pol))
                    yy=stop(series) if risk in EVENT else None
                    if mode=='OFF':
                        assert yy==known_stalls.get((route,risk,pol))
                    after=[]
                    for r,b in zip(series,bg):
                        r['recovery_stalled']=int(yy is not None and int(r['year'])>=yy)
                        if risk in EVENT and int(r['year'])>EVENT[risk]:
                            after.append(dict(year=r['year'],physical=float(r['backlog_real_trn'])<1e-9,
                                  gdp=float(r['real_gdp_trn'])/float(b['real_gdp_trn'])>=.99,
                                  household=float(r['household_real_resources'])/float(b['household_real_resources'])>=.99,
                                  fiscal=(float(r['central_uncovered_need'])-float(b['central_uncovered_need'])<=.01 and
                                    (float(r['gg_pb'])-float(b['gg_pb']))/float(b['nominal_gdp_trn'])>=-.01)))
                    sumcol=lambda k:math.fsum(float(r[k]) for r in series)
                    summary.append(dict(mode='B1214_ON' if mode=='ON' else 'B1212',condition=route[0],path=route[2:],route=route,
                        risk_case=risk,policy=pol,stall_onset=yy,stall_years=sum(r['recovery_stalled'] for r in series),
                        signed_own_bg=-net,net_loss=net,loss_only=loss,upside=upside,
                        signed_sq_bg=math.fsum(float(r['real_gdp_trn'])-float(b['real_gdp_trn']) for r,b in zip(series,sq)),
                        signed_bg_level_vs_sq=math.fsum(float(r['real_gdp_trn'])-float(b['real_gdp_trn']) for r,b in zip(bg,sq)),
                        physical_clear_year=next((r['year'] for r in after if r['physical']),None),
                        gdp_recovery_year=first_three(after,lambda r:r['gdp']),
                        household_recovery_year=first_three(after,lambda r:r['household']),
                        fiscal_recovery_year=first_three(after,lambda r:r['fiscal']),
                        demand_bound_years=sum(r['binding']=='DEMAND' for r in series),
                        peacetime_demand_bound_years=sum(r['binding']=='DEMAND' for r in bg),
                        above_own_years=sum(x>1e-9 for x in gap),
                        total_issue=sumcol('supplemental_issue'),total_interest=sumcol('supplemental_interest'),
                        max_annual_issue=max(float(r['supplemental_issue']) for r in series),
                        cum_work=sumcol('work_units'),allocation_shift_total=sumcol('allocation_transfer'),
                        **{f+'_2055':series[-1].get(f) for f in (*FIELDS,'supplemental_interest','supplemental_stock','ordinary_room_nominal')}))
    comparison=[]
    for k,on in rows_on.items():
        off=rows_off[k]
        line=dict(zip(KEY,k))
        for f in (*FIELDS,*EXTRA,'implicit_gdp_deflator'):
            x,y=numeric(on,f),numeric(off,f)
            line.update({f+'_ON':x,f+'_OFF':y,f+'_delta':x-y if x is not None and y is not None else None})
        comparison.append(line)
    for route in ROUTES:
        write(a.out/f'Comparison_{route}.csv',(r for r in comparison if r['condition']+'_'+r['path']==route and r['risk_case']!='BACKGROUND'))
    halted=[r for r in comparison if (r['condition']+'_'+r['path'],r['risk_case'],r['policy']) in known_stalls]
    assert len(halted)==30*sum(route in ROUTES for route,_,_ in known_stalls)
    for name,data in [('F_Stopped_Annual',halted),('Annual_ON',list(rows_on.values())),('Annual_OFF',list(rows_off.values())),
                      ('Loss_and_Recovery_Summary',summary),('F_Stopped_Series',[r for r in summary if (r['route'],r['risk_case'],r['policy']) in known_stalls]),
                      ('Recovery',recovery),('Capital',capital),('VAT',vat),('Reused_Peace',peace),
                      ('Checks',[dict(check=k,count=x,max_abs=worst[k]) for k,x in n.items()])]:
        write(a.out/(name+'.csv'),data)
    if fails: write(a.out/'Failures.csv',fails)
    result=dict(crisis_ON=810,reused_peace=270,internal_VAT_OFF=aux_total,inherited=sum(int(r['n']) for r in checks),
                inherited_failures=sum(int(r['failed']) for r in checks),focused=sum(n.values()),failures=len(fails))
    (a.out/'Verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return bool(fails or result['inherited_failures'])


if __name__=='__main__':
    sys.exit(main())
