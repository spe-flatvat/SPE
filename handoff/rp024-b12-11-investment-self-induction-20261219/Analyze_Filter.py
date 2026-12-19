"""Validate the decision-only splice and compare fixed and new native paths."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import shutil
import sys

from Decision_Filter import adjusted_unmet,marginal_authorized
from Static_Filter import fixed,rows,write

JOB='B113_reallocation__C_NEGATIVE_M05'
PHASES=('Annual_BASE.csv','Annual_VAT_OFF.csv')
POLICIES=('SQ','F','N3')
FIELDS=('real_gdp_trn','desired_real_trn','supply_potential_real_trn','nominal_gdp_trn',
        'implicit_gdp_deflator','tax_revenue_trn','gg_pb','central_uncovered_need','central_debt')
CAPITAL=('ordinary_wanted','ordinary_authorized','ordinary_preallocation_delivered','formation',
         'depreciation','capital_close','ordinary_finance','ordinary_funding_cap','allocation_transfer')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('engine','cache','base','audit','on','off','out'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    import Analyze as engine
    n=Counter()
    e=Counter()
    def eq(k,x,y,tol=1e-9):
        err=abs(x-y)
        assert math.isfinite(err) and err<=tol,(k,x,y,err)
        n[k]+=1
        e[k]=max(e[k],err)
    for args,out in [((100.,98.,10.),10.),((90.,98.,10.),2.),((80.,98.,10.),0.),((90.,90.,0.),0.)]:
        eq('pattern_marginal_decision',marginal_authorized(*args),out)
    eq('pattern_retained_market',adjusted_unmet(120,100,100,10),1.-100/110)
    eq('pattern_removed_self_orders',adjusted_unmet(110,100,100,10),0.)
    eq('pattern_slack',adjusted_unmet(120,95,100,10),0.)
    eq('pattern_missing_second_year',min(0.,adjusted_unmet(120,100,100,10)),0.)
    analyzer=fixed(a.engine,'Analyze.py').read_text()
    old='            check("wanted",a("ordinary_wanted"),a("ordinary_finance")*rate)'
    new='''            expected=a("ordinary_finance")*rate
            if opt("b129_signal") is not None:
                expected=(a("ordinary_finance")*q["neutral"]+a("b129_uplift")
                          -a("b129_deduction")+a("b129_expansion"))
            check("wanted",a("ordinary_wanted"),expected)'''
    assert analyzer.count(old)==1
    ns=dict(vars(engine),__name__='B1211_analyzer')
    exec(compile(analyzer.replace(old,new),'fixed inherited analyzer','exec'),ns)
    def table(path):
        data=rows(path)
        result={(r['policy'],int(r['year'])):r for r in data}
        assert len(data)==len(result)==90 and set(result)=={(p,y) for p in POLICIES for y in range(2026,2056)}
        return result
    prior={phase:table(fixed(a.base,'ON_Native_'+phase)) for phase in PHASES}
    current={}
    inherited={}
    off_verified=[]
    for mode,work in [('ON',a.on),('OFF',a.off)]:
        src=work/'native'/JOB
        ns['run'](work,a.cache,work/'checked')
        checks=rows(work/'checked/Checks.csv')
        assert sum(int(r['failed']) for r in checks)==0
        inherited[mode]=sum(int(r['n']) for r in checks)
        write(a.out/f'{mode}_Inherited_Checks.csv',checks)
        for name in (*PHASES,'Fiscal_BASE.csv','VAT_Trace.csv','Dependencies.json','Schedule.json','Validation.json'):
            p=src/name
            shutil.copyfile(p,a.out/f'{mode}_Native_{name}')
            if (mode=='OFF' and name!='Validation.json') or name in ('Dependencies.json','Schedule.json'):
                assert p.read_bytes()==fixed(a.base,'ON_Native_'+name).read_bytes()
                if mode=='OFF': off_verified.append(name)
            if name in PHASES:
                tab=table(p)
                assert all(r['resolution_converged']=='True' and r.get('b5_b125_earned_core') for r in tab.values())
                assert all(bool(r.get('b5_b1211_excluded'))==(mode=='ON') for r in tab.values())
                if mode=='ON': current[name]=tab
        shutil.copyfile(work/'Patches.json',a.out/f'{mode}_Patches.json')
        shutil.copyfile(work/'staged'/JOB/'Execution.log',a.out/f'{mode}_Native.log')
    x=json.loads((a.on/'Patches.json').read_text())
    off=json.loads((a.off/'Patches.json').read_text())
    extra=[entry for entry in x if entry not in off]
    assert len(extra)==2 and [entry for entry in x if entry in off]==off
    assert extra[-1][0]=='unmet_at_capacity(desired,output,state["capacity"])))'
    fixed_vat={(r['scenario'],r['year']):r for r in rows(fixed(a.base,'ON_Native_VAT_Trace.csv'))}
    for r in rows(a.out/'ON_Native_VAT_Trace.csv'):
        ref=fixed_vat[r['scenario'],r['year']]
        for field in ('standard_rate','food_rate','medical_coverage','education_coverage','residential_rent_coverage'):
            eq('VAT_schedule',float(r[field]),float(ref[field]))
    claude_suff={(r['policy'],int(r['year'])):r for r in rows(a.audit/'Results/Annual_A_Stop_vs_Capital_Sufficiency.csv')}
    claude_frame={(r['policy'],int(r['year'])):r for r in rows(a.audit/'Results/Annual_Frame_Pinning_Stage_Decomposition.csv')
                  if r['version']=='ON'}
    decisions=[]
    comparison=[]
    for phase in PHASES:
        for policy in POLICIES:
            histories={k:[0.,0.] for k in ('raw','filtered','growth')}
            previous_wear=0.
            prior_demand_bound=False
            previous_gdp=580.
            for y in range(2026,2056):
                key=policy,y
                r=current[phase][key]
                old=prior[phase][key]
                v=lambda k:float(r[k])
                c=lambda k:v('b5_b10_'+k)
                h=lambda k:c('b129_'+k)
                wanted,cap,auth,frame=(c(k) for k in ('ordinary_wanted','ordinary_funding_cap','ordinary_authorized','ordinary_finance'))
                demand,capacity,gdp=(v(k) for k in ('desired_real_trn','supply_potential_real_trn','real_gdp_trn'))
                addition=h('expansion')
                excluded=marginal_authorized(cap,wanted,addition)
                eligible=demand-excluded
                raw=adjusted_unmet(demand,gdp,capacity,0.)
                filtered=adjusted_unmet(demand,gdp,capacity,excluded)
                assert 0<=excluded<=auth and 0<=filtered<=raw and wanted<=frame+1e-9
                for k,value in [('excluded',excluded),('decision_demand',eligible),('raw_signal',raw),('filtered_signal',filtered)]:
                    eq('trace_'+k,v('b5_b1211_'+k),value)
                level=min(histories['filtered'][-2:])
                eq('lagged_filtered_2y',h('level'),level)
                eq('lagged_growth_2y',c('prevailing_expansion'),min(histories['growth'][-2:]))
                eq('nonadditive_signal',h('signal'),max(level,c('prevailing_expansion')))
                neutral=.90*frame
                uplift=max(0.,min(frame,previous_wear)-neutral) if not prior_demand_bound else 0.
                eq('unchanged_A',h('uplift'),uplift)
                eq('unchanged_weakness_deduction',h('deduction'),frame*min(.35,2*c('prevailing_weakness')))
                eq('unchanged_expansion_headroom',addition,min(max(0.,frame-neutral-uplift),frame*min(.10,2*h('signal'))))
                eq('authorized',auth,min(cap,wanted))
                eq('funding_frame',frame,0. if y==2026 else previous_gdp*.2576219467189541)
                eq('actual_demand_native',v('b5_b10_desired'),demand)
                eq('actual_demand_shift',c('demand_shift'),auth-c('b11_preexisting_demand_envelope'))
                eq('actual_GDP_min',gdp,min(demand,capacity))
                eq('unchanged_technology',c('technology'),1.)
                eq('capital_stock',c('capital_close'),c('capital_open')-c('depreciation')-c('damage')+c('formation')+c('repair'))
                eq('formed_from_delivered',c('formation'),c('available_orders')*c('delivery_ratio')+c('allocation_transfer'))
                eq('one_transfer',v('b5_b125_realized'),v('consumption_real_trn')-c('allocation_transfer'))
                assert min(gdp,auth,c('formation'),v('b5_b125_realized'))>=0.
                if y==2026:
                    eq('anchor_real',gdp,580.)
                    eq('anchor_nominal',v('nominal_gdp_trn'),600.)
                    eq('anchor_consumption',v('b5_b125_realized'),348.)
                suff=(capacity/gdp)**(1/.35)
                shortfall=max(0.,c('depreciation')-c('formation'))
                decision=dict(scenario=r['scenario'],policy=policy,year=y,desired=demand,decision_demand=eligible,excluded=excluded,
                    raw_current=raw,filtered_current=filtered,raw_persistent_same_state=min(histories['raw'][-2:]),
                    filtered_persistent=level,growth_persistent=c('prevailing_expansion'),combined_signal=h('signal'),
                    expansion=addition,neutral=neutral,maintenance_uplift=uplift,weakness_deduction=h('deduction'),
                    ordinary_wanted=wanted,ordinary_authorized=auth,ordinary_delivery=c('ordinary_preallocation_delivered'),
                    frame=frame,funding_cap=cap,frame_binding=frame>0 and abs(wanted-frame)<=1e-9,
                    unused_funding=cap-auth,unmet=max(0.,demand-gdp),capacity=capacity,gdp=gdp,utilization=gdp/capacity,
                    binding='ANCHOR' if y==2026 else 'DEMAND' if demand<capacity else 'SUPPLY' if demand>capacity else 'TIE',
                    depreciation=c('depreciation'),formation=c('formation'),capital_close=c('capital_close'),
                    old_shortfall=shortfall,capital_sufficiency_output=suff,
                    shrinkage_consistent=shortfall>0. and demand<capacity and suff>1.)
                decisions.append(decision)
                if phase==PHASES[0]:
                    row=dict(policy=policy,year=y,binding_ON=decision['binding'],
                             binding_B129='ANCHOR' if y==2026 else 'DEMAND' if float(old['desired_real_trn'])<float(old['supply_potential_real_trn']) else 'SUPPLY',
                             utilization_ON=gdp/capacity,utilization_B129=float(old['real_gdp_trn'])/float(old['supply_potential_real_trn']))
                    common={f:(v(f),float(old[f])) for f in FIELDS}
                    common.update({f:(c(f),float(old['b5_b10_'+f])) for f in CAPITAL})
                    common.update(consumption=(v('b5_b125_realized'),float(old['b5_b125_realized'])),
                       household_resources=(v('household_resource_nominal_trn')/v('implicit_gdp_deflator'),
                         float(old['household_resource_nominal_trn'])/float(old['implicit_gdp_deflator'])))
                    for f,(new,ref) in common.items():
                        row.update({f+'_ON':new,f+'_B129':ref,f+'_delta':new-ref})
                    if y>2026:
                        ref=claude_suff[key]
                        old_suff=(float(old['supply_potential_real_trn'])/float(old['real_gdp_trn']))**(1/.35)
                        eq('Claude_capital_sufficiency_reuse',old_suff,float(ref['K_over_Kreq_output']))
                        eq('Claude_shortfall_reuse',max(0.,common['depreciation'][1]-common['formation'][1]),float(ref['shortfall']))
                        eq('Claude_frame_reuse',common['ordinary_finance'][1],float(claude_frame[key]['frame']))
                        row.update(Claude_B129_sufficiency=ref['K_over_Kreq_output'],Claude_B129_pin_class=claude_frame[key]['pin_class'])
                    else:
                        row.update(Claude_B129_sufficiency='',Claude_B129_pin_class='')
                    comparison.append(row)
                histories['filtered'].append(filtered)
                histories['raw'].append(raw)
                histories['growth'].append(v('b5_b102_current_expansion'))
                previous_wear=c('depreciation')
                prior_demand_bound=demand<capacity
                previous_gdp=gdp
    write(a.out/'Decision_Trace.csv',decisions)
    write(a.out/'Comparison.csv',comparison)
    summary=[]
    for pcy in POLICIES:
        r=[x for x in comparison if x['policy']==pcy]
        d=[x for x in decisions if x['policy']==pcy and x['scenario']=='BASE']
        for mode in ('B129','ON'):
            b='binding_'+mode
            summary.append(dict(policy=pcy,mode=mode,
                demand_first=next((x['year'] for x in r if x[b]=='DEMAND'),None),
                demand_years=sum(x[b]=='DEMAND' for x in r),min_util=min(x['utilization_'+mode] for x in r),
                transitions=';'.join(f"{x['year']}:{x[b]}" for q,x in zip(r,r[1:]) if q[b]!=x[b]),
                frame_pinned_years=sum((x['year']>2026 and abs(x['ordinary_wanted_'+mode]-x['ordinary_finance_'+mode])<=1e-9) for x in r),
                positive_addition_years=sum(x['expansion']>0 for x in d) if mode=='ON' else sum(
                    float(prior[PHASES[0]][pcy,x['year']]['b5_b10_b129_expansion'])>0 for x in r),
                sum_addition=math.fsum(x['expansion'] for x in d) if mode=='ON' else math.fsum(
                    float(prior[PHASES[0]][pcy,x['year']]['b5_b10_b129_expansion']) for x in r),
                total_unmet=math.fsum(max(0.,x['desired_real_trn_'+mode]-x['real_gdp_trn_'+mode]) for x in r),
                total_gdp=math.fsum(x['real_gdp_trn_'+mode] for x in r),
                total_shortfall=math.fsum(max(0.,x['depreciation_'+mode]-x['formation_'+mode]) for x in r),
                **{f+'_2055':r[-1][f+'_'+mode] for f in (*FIELDS,*CAPITAL,'consumption','household_resources')}))
    write(a.out/'Period_Summary.csv',summary)
    write(a.out/'Checks.csv',[dict(check=k,count=v,max_abs=e[k]) for k,v in n.items()])
    (a.out/'Verification.json').write_text(json.dumps(dict(ON_BASE=90,OFF_N3=30,OFF_required_SQ_F=60,
        VAT_OFF_each=90,OFF_byte_identical=off_verified,inherited=inherited,checks=sum(n.values()),failures=0),indent=2)+'\n')


if __name__=='__main__':
    main()
