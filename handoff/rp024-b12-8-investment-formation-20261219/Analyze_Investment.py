"""Trace investment formation and verify the one-field structural change."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
from collections import defaultdict

from Investment_Signal import realized_expansion
from Run_Investment import TOL

JOB='B113_reallocation__C_NEGATIVE_M05'
TAG=JOB+'__BACKGROUND.csv'
MACRO=('desired_real_trn','supply_potential_real_trn','real_gdp_trn','household_real_resources',
       'consumption_real_trn','nominal_gdp_trn','implicit_gdp_deflator','tax_revenue_trn','gg_pb',
       'central_uncovered_need','central_debt')
INVEST=('ordinary_finance','ordinary_wanted','ordinary_authorized','ordinary_funding_cap',
        'formation','depreciation','capital_close','allocation_transfer')
POLICIES=('SQ','F','N3')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('engine','cache','b126','on','off','out'):
        parser.add_argument('--'+n,required=True,type=Path)
    a=parser.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    from Analyze import read,write,run
    from Allocation import allocate
    a.out.mkdir(exist_ok=True)
    manifest={row['path']:row for row in read(a.b126/'Manifest.csv')}
    def fixed(name):
        p=a.b126/name
        data=p.read_bytes()
        assert len(data)==int(manifest[name]['bytes'])
        assert hashlib.sha256(data).hexdigest()==manifest[name]['sha256']
        return p
    totals=defaultdict(lambda:[0,0.])
    def eq(check,x,y,kind='level'):
        error=abs(x-y)
        assert math.isfinite(error) and error<=TOL[kind],(check,x,y,error)
        n,high=totals[check]
        totals[check]=[n+1,max(error,high)]
    for label,args,out in (
        ('zero',(0.,0.,1.),0.),('weak_orders',(.05,-.01,1.),0.),
        ('slack',(.03,.04,.90),0.),('persistent_demand',(.07,.08,.99),.06),
        ('orders_bound',(.09,.03,1.),.03),('sales_bound',(.03,.09,1.),.03)):
        eq('pattern_'+label,realized_expansion(*args),out,'index')
    eq('pattern_two_year_cap',min(.10,2*min(realized_expansion(.08,.09,1.),
                                          realized_expansion(.07,.12,1.))),.10,'index')
    eq('pattern_one_year_only',min(realized_expansion(.08,.09,1.),realized_expansion(0.,.09,1.)),0.,'index')
    mode_data={}
    inherited={}
    phases=('Annual_BASE.csv','Annual_VAT_OFF.csv')
    key=lambda r:(r['policy'],int(r['year']))
    for mode,work in [('ON',a.on),('OFF',a.off)]:
        root=work/'native'/JOB
        run(work,a.cache,work/'checked')
        checks=read(work/'checked/Checks.csv')
        assert sum(int(r['failed']) for r in checks)==0
        inherited[mode]=sum(int(r['n']) for r in checks)
        write(a.out/f'{mode}_Inherited_Checks.csv',checks)
        for name in (*phases,'Fiscal_BASE.csv','Validation.json','VAT_Trace.csv','Dependencies.json','Schedule.json'):
            src=root/name
            if name in ('Dependencies.json','Schedule.json'):
                assert src.read_bytes()==fixed('ON_Native_'+name).read_bytes()
            shutil.copyfile(src,a.out/f'{mode}_Native_{name}')
        shutil.copyfile(work/'staged'/JOB/'Execution.log',a.out/f'{mode}_Native.log')
        shutil.copyfile(work/'Patches.json',a.out/f'{mode}_Patches.json')
        mode_data[mode]={filename:{key(r):r for r in read(root/filename)} for filename in phases}
        assert all(len(table)==90 for table in mode_data[mode].values())
    off_exact={}
    base={}
    for filename in (*phases,'Fiscal_BASE.csv','VAT_Trace.csv'):
        expected=fixed('ON_Native_'+filename)
        observed=a.out/f'OFF_Native_{filename}'
        assert expected.read_bytes()==observed.read_bytes(), filename
        off_exact[filename]=len(observed.read_bytes())
        if filename in phases:
            base[filename]={key(r):r for r in read(expected)}
    off_patches=json.loads((a.off/'Patches.json').read_text())
    on_patches=json.loads((a.on/'Patches.json').read_text())
    assert len(on_patches)==len(off_patches)+2
    assert [p for p in on_patches if p in off_patches]==off_patches
    new=[p for p in on_patches if p not in off_patches]
    assert len(new)==2 and new[1][0].startswith('        expansion=max') and 'realized_expansion' in new[1][1]
    vat_fixed={(r['scenario'],r['year']):r for r in read(fixed('ON_Native_VAT_Trace.csv'))}
    for r in read(a.out/'ON_Native_VAT_Trace.csv'):
        ref=vat_fixed[r['scenario'],r['year']]
        for field in ('standard_rate','food_rate','medical_coverage','education_coverage','residential_rent_coverage'):
            eq('F_VAT_law',float(r[field]),float(ref[field]),'index')
    cases=json.loads((a.on/'Cases.json').read_text())
    cap_rate=cases['B113_reallocation']['cap']
    annual={key(r):r for r in read(a.on/'checked/Annual'/TAG)}
    comparison=[]
    decisions=[]
    for filename in phases:
        for p in POLICIES:
            sig_hist=[0.,0.]
            weak_hist=[0.,0.]
            last_sales=last_orders=580.
            for y in range(2026,2056):
                k=p,y
                r=mode_data['ON'][filename][k]
                old=base[filename][k]
                assert r['resolution_converged']=='True' and r.get('b5_b125_earned_core')
                v=lambda n:float(r[n])
                iv=lambda n:v('b5_b10_'+n)
                d=lambda n:v('b5_b102_'+n)
                sold=v('real_gdp_trn')
                orders=v('desired_real_trn')
                cap=v('supply_potential_real_trn')
                utilization=sold/cap
                sg=sold/last_sales-1.
                og=orders/last_orders-1.
                legacy=max(0.,min(og,utilization),1.-sold/orders)
                weak=min(max(0.,1.-utilization),max(0.,-og,-sg))
                signal=realized_expansion(sg,og,utilization)
                previous=min(sig_hist[-2:])
                weakness=min(weak_hist[-2:])
                eq('native_utilization',d('utilization'),utilization,'index')
                eq('native_sales_growth',d('sales_growth'),sg,'index')
                eq('native_orders_growth',d('order_growth'),og,'index')
                eq('signal_formula',d('current_expansion'),signal,'index')
                eq('signal_two_past_years',iv('prevailing_expansion'),previous,'index')
                eq('weak_formula_unchanged',d('current_weakness'),weak,'index')
                eq('weak_two_past_years',iv('prevailing_weakness'),weakness,'index')
                assert signal==0. or weak==0.
                assert previous==0. or weakness==0.
                expansion_rate=min(.10,2.*previous)
                funding=iv('ordinary_finance')
                neutral=.90*funding
                reduction=funding*min(.35,2.*weakness)
                expansion=expansion_rate*funding
                wanted=neutral-reduction+expansion
                authorized=iv('ordinary_authorized')
                eq('wanted_components',iv('ordinary_wanted'),wanted)
                eq('authorized',authorized,min(iv('ordinary_funding_cap'),wanted))
                eq('funding_envelope',funding,0. if y==2026 else cap_rate*last_sales)
                eq('unchanged_skill_rule',iv('skill_factor'),1.-min(.005,.1*weakness),'index')
                eq('zero_technology',iv('technology'),1.,'index')
                eq('GDP_minimum',sold,min(cap,orders))
                eq('capital_rollforward',iv('capital_close'),iv('capital_open')-iv('depreciation')-
                   iv('damage')+iv('formation')+iv('repair'))
                eq('allocation_rule',iv('allocation_transfer'),allocate(sold,iv('delivery_ratio'),iv('available_orders'),
                   iv('ordinary_identifiable_orders'),iv('depreciation'),iv('consumption_increment'),
                   iv('allocation_protected_work'))[0])
                eq('cash_transfer_once',v('b5_b125_realized'),v('consumption_real_trn')-iv('allocation_transfer'))
                eq('price_identity',v('nominal_gdp_trn'),sold*v('implicit_gdp_deflator'))
                if y==2026:
                    for label,x,target in [('GDP',sold,580.),('nominal',v('nominal_gdp_trn'),600.),('consumption',v('b5_b125_realized'),348.)]:
                        eq('anchor_'+label,x,target)
                decisions.append(dict(phase=r['scenario'],policy=p,year=y,signal_window_start=y-2 if y>2027 else None,
                    signal_window_end=y-1 if y>2026 else None,sales_growth=sg,order_proxy_growth=og,
                    utilization=utilization,current_signal=signal,old_signal_at_same_state=legacy,
                    new_persistent_signal=previous,weakness=weakness,expansion_rate=expansion_rate,
                    neutral_wanted=neutral,weakness_deduction=reduction,expansion_wanted=expansion,
                    wanted=wanted,authorized=authorized,funding_envelope=funding,funding_cap=iv('ordinary_funding_cap'),
                    operating_proxy=d('operating_proxy'),previous_operating_proxy=iv('preceding_operating_proxy'),
                    price_funding_cap_before=iv('before_price_funding_cap'),unfunded=max(0.,wanted-authorized),
                    ordinary_delivery_before_transfer=iv('ordinary_preallocation_delivered'),
                    allocation_transfer=iv('allocation_transfer'),delivery_ratio=iv('delivery_ratio'),
                    ordinary_delivery_including_transfer=iv('ordinary_preallocation_delivered')+iv('allocation_transfer'),
                    maintenance_need=iv('depreciation'),total_formation=iv('formation'),total_replacement=iv('replacement'),
                    total_expansion=iv('expansion'),total_formation_gap=max(0.,iv('depreciation')-iv('formation')),
                    ordinary_maintenance_gap=max(0.,iv('depreciation')-iv('ordinary_preallocation_delivered')-iv('allocation_transfer')),
                    capital_close=iv('capital_close'),capital_open=iv('capital_open'),repair=iv('repair'),
                    displaced=iv('displaced'),skill_factor=iv('skill_factor'),wage_bill=v('b5_wage_bill')))
                if filename=='Annual_BASE.csv':
                    line=dict(policy=p,year=y,binding_ON=annual[k]['binding'],
                              binding_B126='ANCHOR' if y==2026 else ('DEMAND' if float(old['desired_real_trn'])<float(old['supply_potential_real_trn'])-1e-7 else 'SUPPLY'),
                              utilization_ON=utilization,
                              utilization_B126=float(old['real_gdp_trn'])/float(old['supply_potential_real_trn']))
                    for field in MACRO+INVEST+('skill_factor','prevailing_expansion','prevailing_weakness','ordinary_preallocation_delivered'):
                        name='b5_b10_'+field if field not in MACRO else field
                        if field=='household_real_resources':
                            x=v('household_resource_nominal_trn')/v('implicit_gdp_deflator')
                            z=float(old['household_resource_nominal_trn'])/float(old['implicit_gdp_deflator'])
                        elif field=='consumption_real_trn':
                            x=v('b5_b125_realized')
                            z=float(old['b5_b125_realized'])
                        else:
                            x,z=v(name),float(old[name])
                        line.update({field+'_ON':x,field+'_B126':z,field+'_delta':x-z})
                    comparison.append(line)
                last_sales,last_orders=sold,orders
                sig_hist.append(signal)
                weak_hist.append(weak)
    summary=[]
    for p in POLICIES:
        rows=[r for r in comparison if r['policy']==p]
        for mode in ('B126','ON'):
            name=lambda k:k+'_'+mode
            first=next((r['year'] for r in rows if r[name('binding')]=='DEMAND'),None)
            summary.append(dict(policy=p,mode=mode,first_demand=first,
                demand_years=sum(r[name('binding')]=='DEMAND' for r in rows),
                transitions=';'.join(f"{r['year']}:{r[name('binding')]}" for q,r in zip(rows,rows[1:]) if r[name('binding')]!=q[name('binding')]),
                minimum_utilization=min(r[name('utilization')] for r in rows),
                formation_wear_ratio=math.fsum(r[name('formation')] for r in rows)/math.fsum(r[name('depreciation')] for r in rows),
                **{f+'_2055':rows[-1][name(f)] for f in (*MACRO,*INVEST)},
                **{f+'_sum':math.fsum(r[name(f)] for r in rows) for f in ('real_gdp_trn','formation','depreciation','consumption_real_trn')}))
    for name,rows in [('Investment_Decisions',decisions),('Comparison',comparison),('Period_Summary',summary),
                      ('Checks',[dict(check=k,count=n,max_abs=z) for k,(n,z) in totals.items()])]:
        write(a.out/(name+'.csv'),rows)
    status=dict(target_ON=90,representative_OFF_N3=30,OFF_required_BASE_SQ_F=60,
                ON_VAT_OFF=90,OFF_VAT_OFF=90,byte_identical_OFF=off_exact,
                inherited_checks=inherited,focused_checks=sum(n for n,z in totals.values()),failures=0,tolerances=TOL)
    (a.out/'Verification.json').write_text(json.dumps(status,indent=2)+'\n')
    print(json.dumps(status))


if __name__=='__main__':
    main()
