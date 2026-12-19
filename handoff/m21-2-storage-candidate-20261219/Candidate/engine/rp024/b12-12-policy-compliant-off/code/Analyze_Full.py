"""Validate main native outputs, package ledgers and compare fixed series."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

from Run_Full import MODE,ROUTES,RISKS

NEW='B1212'
POLICIES=('SQ','F','N3')
EVENT={'TAIWAN':2027,'NANKAI':2031,'COMPOUND':2031}
GDP='real_gdp_trn'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('engine','cache','work','base','out'):
        p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    import Analyze as old
    from Integrate import SELECT,first_three
    read,write=old.read,old.write
    wanted='            check("wanted",a("ordinary_wanted"),a("ordinary_finance")*rate)'
    new='''            expected=a("ordinary_finance")*q["neutral"]+a("b129_uplift")-a("b129_deduction")+a("b129_expansion")
            check("wanted",a("ordinary_wanted"),expected)'''
    text=(a.engine/'Analyze.py').read_text()
    assert text.count(wanted)==1
    ctx=dict(vars(old),__name__='B1212_fixed_analyzer')
    exec(compile(text.replace(wanted,new),'B11 inherited analyzer with integrated wanted identity','exec'),ctx)
    projected=a.work/'checked'
    ctx['run'](a.work,a.cache,projected)
    manifest={r['path']:r for r in read(a.base/'Manifest.csv')}
    def fixed(path):
        raw=(a.base/path).read_bytes()
        assert len(raw)==int(manifest[path]['bytes']) and hashlib.sha256(raw).hexdigest()==manifest[path]['sha256'],path
        return read(a.base/path)
    checks=read(projected/'Checks.csv')
    write(a.out/'Inherited_Checks.csv',checks)
    failures=projected/'Check_Failures.csv'
    if failures.exists():
        shutil.copyfile(failures,a.out/failures.name)
    stats=Counter()
    maxerr=Counter()
    problems=[]
    def eq(name,x,y,identity='',tol=1e-9):
        err=abs(x-y)
        stats[name]+=1
        maxerr[name]=max(maxerr[name],err)
        if not math.isfinite(err) or err>tol:
            problems.append(dict(check=name,identity=identity,actual=x,expected=y,error=err,tol=tol))
    all_rows=[]
    reference={}
    diagnostic=[]
    summaries=[]
    provenance=[]
    aux_total=0
    integrated_vat=[]
    ledgers={g:[] for g in ('Investment','Recovery','Allocation')}
    n3_baseline=[]
    for route in ROUTES:
        job=f'{MODE}__{route}'
        native=a.work/'native'/job
        raw=read(native/'Annual_BASE.csv')
        aux=read(native/'Annual_VAT_OFF.csv')
        fiscal=read(native/'Fiscal_BASE.csv')
        assert len(raw)==360 and len(aux)==90 and len(fiscal)==1440
        aux_total+=len(aux)
        raw_index={old.key(r):r for r in raw}
        stage=a.work/'staged'/job
        for file in ('Dependencies.json','Schedule.json','Validation.json'):
            shutil.copyfile(native/file,a.out/f'{route}_{file}')
        shutil.copyfile(stage/'Execution.log',a.out/f'{route}_Native.log')
        g_rate=.01 if route=='C_BASE_1PCT' else -.005
        for r in aux:
            assert r['scenario']=='VAT_OFF' and r['resolution_converged']=='True'
            assert r.get('b5_b125_earned_core') and r.get('b5_b1211_decision_demand')
            eq('VAT_OFF_technology',float(r['b5_b10_technology']),(1+g_rate)**(int(r['year'])-2026),route)
        integrated_vat.extend(read(native/'VAT_Trace.csv'))
        for risk in RISKS:
            tag=f'{job}__{risk}.csv'
            rr=[r for r in raw if r['risk_case']==risk]
            ff=[r for r in fiscal if r['risk_case']==risk]
            assert len(rr)==90 and len(ff)==360
            write(a.out/f'Native_Annual_{route}__{risk}.csv',rr)
            write(a.out/f'Native_Fiscal_{route}__{risk}.csv',ff)
            fiscal_by={(*old.key(r),r['scope']):r for r in ff}
            block=read(projected/'Annual'/tag)
            for g in ledgers:
                path=projected/g/tag
                if path.exists():
                    ledgers[g].extend(read(path))
            for ref_mode in (MODE,'B113_uniform','B10','B10ON','B9'):
                name=f'Annual/{route}__{ref_mode}__{risk}.csv'
                if name in manifest:
                    for r in fixed(name):
                        reference[ref_mode,old.key(r)]=r
            for r in block:
                k=old.key(r)
                src=raw_index[k]
                f=fiscal_by[(*k,'CENTRAL')]
                r.update(mode=NEW,ordinary_issuance=f['ordinary_issuance'],supplemental_issue=f['supplemental_issue'],
                         price_index=old.val(r,'last_price_index'),supply_binding=None if k[-1]=='2026' else int(r['binding']=='SUPPLY'))
                assert src['resolution_converged']=='True'
                if k[-1]=='2026':
                    eq('anchor_C',float(r['consumption_real_trn']),348.,str(k))
                all_rows.append(r)
            for policy in POLICIES:
                hist=[0.,0.]
                prior_wear=0.
                prior_demand_bound=False
                prior_u=1.
                pc=0.
                series=sorted((r for r in rr if r['policy']==policy),key=lambda r:int(r['year']))
                assert [int(r['year']) for r in series]==list(range(2026,2056))
                for r in series:
                    year=int(r['year'])
                    ident=f'{route}/{risk}/{policy}/{year}'
                    v=lambda key:float(r[key])
                    g=lambda key:v('b5_b10_'+key)
                    income=lambda key:v('b5_b125_'+key)
                    decision=lambda key:g('b129_'+key)
                    d=v('desired_real_trn')
                    y=v(GDP)
                    cap=v('supply_potential_real_trn')
                    wanted=g('ordinary_wanted')
                    limit=g('ordinary_funding_cap')
                    frame=g('ordinary_finance')
                    add=decision('expansion')
                    excluded=min(limit,wanted)-min(limit,max(0.,wanted-add))
                    eligible=d-excluded
                    signal=1-y/eligible if y>=cap and eligible>y else 0.
                    assert 0<=excluded<=g('ordinary_authorized')+1e-9
                    eq('filter_exclusion',v('b5_b1211_excluded'),excluded,ident)
                    eq('decision_not_actual_demand',v('b5_b1211_decision_demand'),eligible,ident)
                    eq('actual_GDP_min',y,min(d,cap),ident)
                    eq('signal_filter',v('b5_b1211_filtered_signal'),signal,ident)
                    eq('two_year_signal',decision('level'),min(hist[-2:]),ident)
                    eq('signal_max',decision('signal'),max(min(hist[-2:]),g('prevailing_expansion')),ident)
                    eq('filter_nonnegative_upper',max(0.,wanted-frame),0.,ident)
                    eq('maintenance_prior_wear',decision('prior_wear'),prior_wear,ident)
                    eq('maintenance_prior_binding',decision('prior_demand_bound'),int(prior_demand_bound),ident)
                    eq('utilization_lag',income('utilization'),prior_u,ident)
                    eq('income_core',income('earned_core'),cap*prior_u,ident)
                    eq('consumption_filter',income('increment'),0. if year==2026 else .4*pc+.6*income('target'),ident)
                    eq('consumption_transfer_once',income('realized'),v('consumption_real_trn')-g('allocation_transfer'),ident)
                    eq('technology_schedule',g('technology'),(1+g_rate)**(year-2026),ident)
                    if route.startswith('A_') and policy=='N3':
                        sq=raw_index['A','NEGATIVE_M05',risk,'SQ',str(year)]
                        eq('A_N3_F1_old_core_relative_SQ',g('legacy_demand_core'),float(sq['b5_b10_legacy_demand_core']),ident)
                    diagnostic.append(dict(route=route,risk=risk,policy=policy,year=year,actual_demand=d,decision_demand=eligible,
                        excluded=excluded,filtered_signal=signal,raw_signal=v('b5_b1211_raw_signal'),persistent=min(hist[-2:]),
                        investment_wanted=wanted,ordinary_frame=frame,authorized=g('ordinary_authorized'),
                        frames_pinned=frame>0 and abs(wanted-frame)<=1e-9,capacity=cap,labor_index=g('labor_index'),
                        depreciation_shortfall=max(0.,g('depreciation')-g('formation')),
                        funding_cap=limit,expansion_addition=add,maintenance_uplift=decision('uplift'),
                        capital_sufficiency=(cap/y)**(1/.35),depreciation=g('depreciation'),formation=g('formation'),
                        shrinkage_consistent=d<cap and g('formation')<g('depreciation'),
                        tech=g('technology'),utilization=y/cap,
                        actual_policy_VAT=r.get('policy_vat_standard_rate',''),
                        policy_circuit_halted=r.get('policy_circuit_halted',''),
                        policy_trigger_education=r.get('policy_education_trigger','')))
                    hist.append(signal)
                    prior_wear=g('depreciation')
                    prior_demand_bound=d<cap
                    prior_u=y/cap
                    pc=income('increment')
                provenance.append(dict(mode=NEW,condition=route[0],path=route[2:],risk_case=risk,policy=policy,years=30,
                                       source='NATIVE_B1212_POLICY_COMPLIANT'))
    assert len(all_rows)==1080 and len(provenance)==36
    indexed={old.key(r):r for r in all_rows}
    def val(r,n):
        return old.num(r,n) if r else None
    def sub(x,y):
        return x-y if x is not None and y is not None else None
    comparison=[]
    for r in all_rows:
        k=old.key(r)
        comps={m:reference.get((m,k)) for m in (MODE,'B113_uniform','B10','B9')}
        own=(*k[:2],'BACKGROUND',k[3],k[4])
        sq=(*k[:2],'BACKGROUND','SQ',k[4])
        peers=dict(own=indexed[own],same_sq=indexed[sq],b115=comps[MODE],uniform=comps['B113_uniform'],b10=comps['B10'],b9=comps['B9'])
        for f in sorted(set(SELECT)|{'implicit_gdp_deflator','inflation_pct','unmet_demand_real_trn'}):
            for label,p in peers.items():
                r[f+'_vs_'+label]=sub(val(r,f),val(p,f))
        bg=sub(val(indexed[own],GDP),val(reference[MODE,own],GDP))
        r['peacetime_level_vs_b115']=bg
        r['crisis_gap_change_vs_b115']=r[GDP+'_vs_b115']-bg
        r['apparent_vs_b115']=int(k[2]!='BACKGROUND' and r['crisis_gap_change_vs_b115']>1e-7 and
                                  bg< -1e-7 and r[GDP+'_vs_b115']<=1e-7)
        r['gdp_recovery_ratio']=val(r,GDP)/val(indexed[own],GDP)
        r['household_recovery_ratio']=val(r,'household_real_resources')/val(indexed[own],'household_real_resources')
        r['fiscal_recovery_ratio']=r['gg_pb_vs_own']/val(indexed[own],'nominal_gdp_trn')
        comparison.append({**dict(zip(old.KEY,k)),**{n:v for n,v in r.items() if '_vs_' in n or n.startswith('apparent_')}})
        if k[3]=='N3' and k[2]!='BACKGROUND':
            n3_baseline.append(r)
    for p in provenance:
        subset=sorted((r for r in all_rows if all(r[n]==p[n] for n in ('condition','path','risk_case','policy'))),
                      key=lambda r:int(r['year']))
        risk=p['risk_case']
        after=[r for r in subset if risk in EVENT and int(r['year'])>EVENT[risk]]
        sm=lambda f:math.fsum(float(r[f]) for r in subset if r.get(f) is not None)
        summaries.append(dict(**p,signed_own_bg=sm(GDP+'_vs_own') if after else None,loss_only=sum(max(0.,-r[GDP+'_vs_own']) for r in subset),
              signed_sq_bg=sm(GDP+'_vs_same_sq'),signed_bg_level_vs_sq=sm(GDP+'_vs_same_sq')-sm(GDP+'_vs_own'),
              signed_level_vs_b9=sm(GDP+'_vs_b9'),
              signed_bg_level_vs_b9=math.fsum(
                  val(indexed[r['condition'],r['path'],'BACKGROUND',r['policy'],r['year']],GDP)-
                  val(reference['B9',(r['condition'],r['path'],'BACKGROUND',r['policy'],r['year'])],GDP) for r in subset),
              signed_crisis_gap_change_vs_b9=sm(GDP+'_vs_b9')-math.fsum(
                  val(indexed[r['condition'],r['path'],'BACKGROUND',r['policy'],r['year']],GDP)-
                  val(reference['B9',(r['condition'],r['path'],'BACKGROUND',r['policy'],r['year'])],GDP) for r in subset),
              signed_level_vs_b115=sm(GDP+'_vs_b115'),signed_bg_level_vs_b115=sm('peacetime_level_vs_b115'),
              signed_crisis_gap_change_vs_b115=sm('crisis_gap_change_vs_b115'),
              n3_or_policy_above_own=sum(r[GDP+'_vs_own']>1e-7 for r in subset),
              apparent_years=sm('apparent_vs_b115'),
              physical_clear_year=next((r['year'] for r in after if val(r,'backlog_real_trn')<1e-9),None),
              gdp_recovery_year=first_three(after,lambda r:r['gdp_recovery_ratio']>=.99),
              household_recovery_year=first_three(after,lambda r:r['household_recovery_ratio']>=.99),
              fiscal_recovery_year=first_three(after,lambda r:r['central_uncovered_need_vs_own']<=.01 and r['fiscal_recovery_ratio']>=-.01),
              **{f+'_2055':subset[-1].get(f) for f in SELECT}))
    from UI import FIELDS
    fields=tuple(dict.fromkeys((*old.KEY,'mode','converged','binding',*FIELDS,
        'implicit_gdp_deflator','investment_real_trn','gdp_recovery_ratio','household_recovery_ratio','fiscal_recovery_ratio')))
    compact=[{f:r.get(f) for f in fields} for r in all_rows]
    for route in ROUTES:
        write(a.out/f'Comparison_{route}.csv',(r for r in comparison if r['condition']+'_'+r['path']==route))
    for name,data in [('Annual',compact),('Series_Summary',summaries),('Provenance',provenance),
                      ('Investment_Decision',diagnostic),('VAT',integrated_vat),*ledgers.items(),
                      ('Integrated_Checks',[dict(check=k,count=v,max_abs=maxerr[k]) for k,v in stats.items()])]:
        if data:
            write(a.out/(name+'.csv'),data)
    if problems:
        write(a.out/'Integrated_Failures.csv',problems)
    for name in ('Cases.json','Jobs.json','Patches.json'):
        shutil.copyfile(a.work/name,a.out/name)
    result=dict(series=len(provenance),annual=len(all_rows),internal_VAT_OFF=aux_total,
                inherited_checks=sum(int(r['n']) for r in checks),inherited_failures=sum(int(r['failed']) for r in checks),
                integrated_checks=sum(stats.values()),integrated_failures=len(problems),
                N3_above_own_peace=sum(r[GDP+'_vs_own']>1e-7 for r in n3_baseline))
    (a.out/'Verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return bool(problems or result['inherited_failures'])


if __name__=='__main__':
    sys.exit(main())
