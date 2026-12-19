"""Fixed-state A/B arithmetic, native verification and comparison."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from collections import Counter
import shutil

from Maintenance import desired_parts,unmet_at_capacity
from Run_Maintenance import patches

WORD='B113_reallocation__C_NEGATIVE_M05'
PHASES=('Annual_BASE.csv','Annual_VAT_OFF.csv')
POLICIES=('SQ','F','N3')
MACRO=('real_gdp_trn','desired_real_trn','supply_potential_real_trn','nominal_gdp_trn',
       'implicit_gdp_deflator','tax_revenue_trn','gg_pb','central_uncovered_need','central_debt')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('engine','cache','b128','on','off','out'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    import Analyze as engine
    read,write=engine.read,engine.write
    manifest={r['path']:r for r in read(a.b128/'Manifest.csv')}
    def fixed(name):
        path=a.b128/name
        data=path.read_bytes()
        assert len(data)==int(manifest[name]['bytes']) and hashlib.sha256(data).hexdigest()==manifest[name]['sha256']
        return path
    stats=Counter()
    maxima=Counter()
    def eq(name,x,y,eps=1e-9):
        d=abs(x-y)
        assert math.isfinite(d) and d<=eps,(name,x,y,d)
        stats[name]+=1
        maxima[name]=max(maxima[name],d)
    assert patches(False,False,'')==[]
    for label,values,expected in (
        ('anchor',(0,0,0,False,0,0,0,True,True),(0,0,0,0)),
        ('A_only',(100,90,96,False,0,.03,0,True,False),(6,0,0,0)),
        ('B_only',(100,90,96,False,.02,.03,0,False,True),(0,.03,0,6)),
        ('shared_headroom',(100,90,96,False,.02,.03,0,True,True),(6,.03,0,4)),
        ('frame_limit',(100,90,120,False,0,.3,0,True,True),(10,.3,0,0)),
        ('demand_bound_A_off',(100,90,96,True,0,0,.01,True,True),(0,0,2,0))):
        for x,y in zip(desired_parts(*values),expected):
            eq(label,x,y)
    eq('no_unmet_at_slack',unmet_at_capacity(90,90,100),0.)
    eq('unmet_at_full_capacity',unmet_at_capacity(120,100,100),1-100/120)
    case=json.loads(fixed('Cases.json').read_text())['B113_reallocation']
    static=[]
    dynamic=[]
    sets={}
    verified={}
    comparisons=[]
    def table(path):
        rows=read(path)
        result={(r['policy'],int(r['year'])):r for r in rows}
        assert len(rows)==len(result)==90 and set(result)=={(p,y) for p in POLICIES for y in range(2026,2056)}
        return result
    for phase in PHASES:
        sets['fixed',phase]=table(fixed('ON_Native_'+phase))
    def investment_rows(annual,active):
        rows=[]
        for policy in POLICIES:
            history=[]
            prior_growth=[]
            prior_weak=[]
            for year in range(2026,2056):
                r=annual[policy,year]
                g=lambda name:float(r[name])
                v=lambda name:g('b5_b10_'+name)
                d=lambda name:g('b5_b102_'+name)
                frame=v('ordinary_finance')
                neutral=.9*frame
                cw=v('depreciation')
                want=v('ordinary_wanted')
                authorized=v('ordinary_authorized')
                cap=v('capacity')
                y=g('real_gdp_trn')
                demand=g('desired_real_trn')
                wear,bound,_=history[-1] if history else (0.,False,0.)
                level=min(history[-2][2],history[-1][2]) if len(history)>=2 else 0.
                growth=v('prevailing_expansion')
                weakness=v('prevailing_weakness')
                def parts(ma,pe):
                    return desired_parts(frame,neutral,wear,bound,growth,level,weakness,ma,pe)
                def total(parts_):
                    up,_,cut,exp=parts_
                    return neutral+up-cut+exp
                pa,pb,pab=parts(True,False),parts(False,True),parts(True,True)
                up,signal,cut,exp=pab if active else parts(False,False)
                eq('wanted_components',want,neutral+up-cut+exp,1e-6)
                eq('two_year_growth_history',growth,min(([0.,0.]+prior_growth)[-2:]))
                eq('two_year_weakness_history',weakness,min(([0.,0.]+prior_weak)[-2:]))
                eq('decision',authorized,min(want,v('ordinary_funding_cap')))
                eq('capital_identity',v('capital_close'),v('capital_open')-cw-v('damage')+v('formation')+v('repair'))
                eq('resource_GDP_min',y,min(cap,demand))
                if active:
                    for label,expected in [('prior_wear',wear),('prior_demand_bound',float(bound)),('level',level),
                                           ('signal',signal),('uplift',up),('expansion',exp),('deduction',cut)]:
                        eq('native_trace_'+label,v('b129_'+label),expected)
                    eq('tech',v('technology'),1.)
                    assert r['resolution_converged']=='True' and r['b5_b125_earned_core']
                assert min(want,authorized,v('formation'),v('ordinary_preallocation_delivered'))>=0 and want<=frame+1e-9
                delivered=v('ordinary_preallocation_delivered')
                transfer=v('allocation_transfer')
                frame_gap=max(0.,cw-frame)
                desire_gap=max(0.,min(cw,frame)-min(cw,frame,want))
                funding_gap=max(0.,min(cw,frame,want)-min(cw,frame,want,authorized))
                delivery_gap=max(0.,min(cw,authorized)-delivered)
                excess_delivery=max(0.,min(cw,delivered)-min(cw,authorized))
                recovery=min(max(0.,cw-delivered),transfer)
                gap=max(0.,cw-delivered-transfer)
                eq('maintenance_shortfall_bridge',gap,frame_gap+desire_gap+funding_gap+delivery_gap-excess_delivery-recovery)
                if year==2026:
                    eq('anchor_GDP',y,580.)
                    eq('anchor_nominal',g('nominal_gdp_trn'),600.)
                    eq('anchor_consumption',g('b5_b125_realized'),348.)
                rows.append(dict(scenario=r['scenario'],policy=policy,year=year,gdp=y,desired=demand,capacity=cap,
                    utilization=y/cap,unmet_share=unmet_at_capacity(demand,y,cap),binding='ANCHOR' if year==2026 else
                    ('DEMAND' if demand<cap else 'SUPPLY' if demand>cap else 'TIE'),
                    sales_growth=d('sales_growth'),orders_proxy_growth=d('order_growth'),
                    current_growth_signal=d('current_expansion'),persistent_growth=growth,prior_wear=wear,
                    prior_demand_bound=bound,persistent_unmet_level=level,applied_signal=signal,
                    A_only_wanted=total(pa),B_only_wanted=total(pb),AB_wanted_same_state=total(pab),
                    neutral=neutral,maintenance_uplift=up,weakness=weakness,weakness_deduction=cut,expansion=exp,
                    wanted=want,authorized=authorized,ordinary_frame=frame,funding_cap=v('ordinary_funding_cap'),
                    operating_proxy=v('preceding_operating_proxy'),frame_gap=frame_gap,desired_gap=desire_gap,
                    funding_gap=funding_gap,delivery_gap=delivery_gap,offset_delivery=excess_delivery,
                    offset_transfer=recovery,ordinary_delivered=delivered,transfer=transfer,wear=cw,
                    ordinary_shortfall=gap,total_formation=v('formation'),total_shortfall=max(0.,cw-v('formation')),
                    capital_close=v('capital_close'),capital_GDP=v('capital_close')/y,
                    capital_per_effective_worker=v('capital_close')*1e12/v('labor'),
                    labor_index=v('labor_index'),capital_open=v('capital_open'),tech=v('technology'),
                    labor_contribution_factor=v('labor_index')**.65,
                    capital_contribution_factor=((v('capital_open')-v('damage'))/
                        (580.*case["k"]))**.35))
                history.append((cw,demand<cap,unmet_at_capacity(demand,y,cap)))
                prior_growth.append(d('current_expansion'))
                prior_weak.append(d('current_weakness'))
        return rows
    for phase in PHASES:
        static.extend(investment_rows(sets['fixed',phase],False))
    write(a.out/'Static_AB_D.csv',static)
    if not (a.on/'native'/WORD/'Validation.json').exists():
        return
    engine_receipt={r['path']:r for r in read(a.engine/'Manifest.csv')}['Analyze.py']
    analyzer_bytes=(a.engine/'Analyze.py').read_bytes()
    assert hashlib.sha256(analyzer_bytes).hexdigest()==engine_receipt['sha256']
    analyzer=analyzer_bytes.decode()
    old='            check("wanted",a("ordinary_wanted"),a("ordinary_finance")*rate)'
    new='''            expected=a("ordinary_finance")*rate
            if opt("b129_signal") is not None:
                expected=(a("ordinary_finance")*q["neutral"]+a("b129_uplift")
                          -a("b129_deduction")+a("b129_expansion"))
            check("wanted",a("ordinary_wanted"),expected)'''
    assert analyzer.count(old)==1
    scope=dict(vars(engine),__name__='B129_analyzer')
    exec(compile(analyzer.replace(old,new),'fixed analyzer with updated wanted decomposition','exec'),scope)
    for mode,work in [('ON',a.on),('OFF',a.off)]:
        native=work/'native'/WORD
        scope['run'](work,a.cache,work/'checked')
        checks=read(work/'checked/Checks.csv')
        assert sum(int(r['failed']) for r in checks)==0
        verified[mode]=sum(int(r['n']) for r in checks)
        write(a.out/f'{mode}_Inherited_Checks.csv',checks)
        for name in (*PHASES,'Fiscal_BASE.csv','VAT_Trace.csv','Schedule.json','Dependencies.json','Validation.json'):
            src=native/name
            shutil.copyfile(src,a.out/f'{mode}_Native_{name}')
            if mode=='OFF' and name!='Validation.json' or name in ('Schedule.json','Dependencies.json'):
                assert src.read_bytes()==fixed('ON_Native_'+name).read_bytes(),name
            if mode=='ON' and name in PHASES:
                sets['on',name]=table(src)
        shutil.copyfile(work/'Patches.json',a.out/f'{mode}_Patches.json')
        shutil.copyfile(work/'staged'/WORD/'Execution.log',a.out/f'{mode}_Native.log')
    off_patches=json.loads((a.off/'Patches.json').read_text())
    on_patches=json.loads((a.on/'Patches.json').read_text())
    extra=patches(True,True,Path(__file__).with_name('Maintenance.py').read_text())
    assert len(on_patches)==len(off_patches)+len(extra)
    assert [patch for patch in on_patches if tuple(patch) not in extra]==off_patches
    fixed_vat={(r['scenario'],r['year']):r for r in read(fixed('ON_Native_VAT_Trace.csv'))}
    for r in read(a.out/'ON_Native_VAT_Trace.csv'):
        prior=fixed_vat[r['scenario'],r['year']]
        for f in ('standard_rate','food_rate','medical_coverage','education_coverage','residential_rent_coverage'):
            eq('VAT_law',float(r[f]),float(prior[f]))
    for phase in PHASES:
        dynamic.extend(investment_rows(sets['on',phase],True))
    write(a.out/'Investment_Formation.csv',dynamic)
    base={(r['policy'],r['year']):r for r in static if r['scenario']=='BASE'}
    new={(r['policy'],r['year']):r for r in dynamic if r['scenario']=='BASE'}
    fields=('utilization','wanted','authorized','ordinary_delivered','wear','total_formation','total_shortfall',
            'capital_close','capital_GDP','capital_per_effective_worker','labor_index','expansion','maintenance_uplift')
    for k,r in new.items():
        row=dict(policy=k[0],year=k[1],binding_on=r['binding'],binding_B128=base[k]['binding'])
        a1,b1=sets['on',PHASES[0]][k],sets['fixed',PHASES[0]][k]
        for f in fields+MACRO+('consumption','household_resources'):
            if f in fields:
                x,y=r[f],base[k][f]
            elif f=='consumption':
                x,y=float(a1['b5_b125_realized']),float(b1['b5_b125_realized'])
            elif f=='household_resources':
                x,y=(float(z['household_resource_nominal_trn'])/float(z['implicit_gdp_deflator']) for z in (a1,b1))
            else:
                x,y=float(a1[f]),float(b1[f])
            row.update({f+'_on':x,f+'_B128':y,f+'_delta':x-y})
        comparisons.append(row)
    write(a.out/'Comparison.csv',comparisons)
    summary=[]
    for pcy in POLICIES:
        for label,data in [('B128',base),('ON',new)]:
            rows=[data[pcy,y] for y in range(2026,2056)]
            summary.append(dict(policy=pcy,version=label,
                first_demand=next((r['year'] for r in rows if r['binding']=='DEMAND'),None),
                demand_years=sum(r['binding']=='DEMAND' for r in rows),
                transitions=';'.join(f"{r['year']}:{r['binding']}" for q,r in zip(rows,rows[1:]) if r['binding']!=q['binding']),
                first_maintenance=next((r['year'] for r in rows if r['maintenance_uplift']>0),None),
                first_expansion=next((r['year'] for r in rows if r['expansion']>0),None),
                maintenance_years=sum(r['maintenance_uplift']>1e-9 for r in rows),expansion_years=sum(r['expansion']>1e-9 for r in rows),
                shortfall_years=sum(r['total_shortfall']>1e-9 for r in rows),
                shortfall_sum=math.fsum(r['total_shortfall'] for r in rows),gdp_sum=math.fsum(r['gdp'] for r in rows),
                min_util=min(r['utilization'] for r in rows),**{f+'_2055':rows[-1][f] for f in ('gdp','desired','capacity',*fields)}))
    write(a.out/'Period_Summary.csv',summary)
    write(a.out/'Checks.csv',[dict(check=k,count=n,max_abs=maxima[k]) for k,n in stats.items()])
    (a.out/'Verification.json').write_text(json.dumps(dict(inherited=verified,focused=sum(stats.values()),
        ON_target=90,OFF_representative_N3=30,OFF_required_BASE_SQ_F=60,VAT_OFF_each=90,
        OFF_exact=['Annual_BASE','Annual_VAT_OFF','Fiscal_BASE','VAT_Trace','Schedule','Dependencies'],failures=0),indent=2)+'\n')


if __name__=='__main__':
    main()
