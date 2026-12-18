"""Check native results, expose demand accounts and compare finite paths."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

from Run_Cycle import TOL

JOB='B113_reallocation__C_NEGATIVE_M05'
TAG=JOB+'__BACKGROUND.csv'
POLICIES=('SQ','F','N3')
MACRO=('real_gdp_trn','nominal_gdp_trn','desired_real_trn','supply_potential_real_trn','consumption_real_trn',
       'household_real_resources','investment_real_trn','formation','capital_close','depreciation','allocation_transfer',
       'implicit_gdp_deflator','tax_revenue_trn','social_contributions','gg_pb','central_debt','central_uncovered_need')
INV=('ordinary_wanted','ordinary_authorized','ordinary_preallocation_delivered','ordinary_funding_cap',
     'prevailing_expansion','prevailing_weakness')
FLOW=('real_gdp_trn','consumption_real_trn','household_real_resources','formation','investment_real_trn','tax_revenue_trn','gg_pb')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('engine','cache','b125','b122','on','off','out'):
        parser.add_argument('--'+n,type=Path,required=True)
    a=parser.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    from Analyze import read,run,write
    from Allocation import allocate
    a.out.mkdir(exist_ok=True)
    count=defaultdict(lambda:[0,0.])
    def eq(name,x,y,kind='level'):
        error=abs(x-y)
        assert math.isfinite(error) and error<=TOL[kind],(name,x,y,error)
        s=count[name]
        s[0]+=1
        s[1]=max(s[1],error)
    def indexed(rows):
        result={(r['policy'],int(r['year'])):r for r in rows}
        assert len(rows)==len(result)==90
        assert set(result)=={(p,y) for p in POLICIES for y in range(2026,2056)}
        return result
    def fixed(root,name):
        entry=next(r for r in read(root/'Manifest.csv') if r['path']==name)
        p=root/name
        b=p.read_bytes()
        assert len(b)==int(entry['bytes']) and hashlib.sha256(b).hexdigest()==entry['sha256']
        return p
    ref122=indexed(read(fixed(a.b122,'Annual.csv')))
    native122=indexed(read(fixed(a.b122,'Native_Annual.csv')))
    ref125=indexed(read(fixed(a.b125,'ON_Annual.csv')))
    demand=[]
    resource=[]
    paths=[]
    support=[]
    mechanical=[]
    snapshots={}
    native_counts={}
    off_exact_cells=0
    for mode,work in [('OFF',a.off),('ON',a.on)]:
        native=work/'native'/JOB
        run(work,a.cache,work/'checked')
        checks=read(work/'checked/Checks.csv')
        assert sum(int(r['failed']) for r in checks)==0
        native_counts[mode]=sum(int(r['n']) for r in checks)
        write(a.out/f'{mode}_Inherited_Checks.csv',checks)
        for suffix in ('Annual_BASE.csv','Fiscal_BASE.csv','Annual_VAT_OFF.csv','VAT_Trace.csv','Social_Contributions.csv',
                       'Dependencies.json','Schedule.json','Validation.json'):
            shutil.copyfile(native/suffix,a.out/f'{mode}_Native_{suffix}')
        shutil.copyfile(work/'staged'/JOB/'Execution.log',a.out/f'{mode}_Native.log')
        shutil.copyfile(work/'Patches.json',a.out/f'{mode}_Patches.json')
        expected_schedule='ON_Native_Schedule.json' if mode=='ON' else 'OFF_Native_Schedule.json'
        assert (native/'Schedule.json').read_bytes()==fixed(a.b125,expected_schedule).read_bytes()
        assert (native/'Dependencies.json').read_bytes()==fixed(a.b125,f'{mode}_Native_Dependencies.json').read_bytes()
        normalized=indexed(read(work/'checked/Annual'/TAG))
        invest=indexed(read(work/'checked/Investment'/TAG))
        raw=indexed(read(native/'Annual_BASE.csv'))
        aux=indexed(read(native/'Annual_VAT_OFF.csv'))
        booked={(r['scenario'],r['policy'],int(r['year'])):float(r['social_contributions'])
                for r in read(native/'Social_Contributions.csv')}
        for k,r in aux.items():
            assert r['resolution_converged']=='True'
            enabled=bool(r.get('b5_b125_earned_core'))
            assert enabled==(mode=='ON')
            if enabled:
                eq('VAT_OFF_zero_tech',float(r['b5_b10_technology']),1.,'index')
                preceding=aux[k[0],k[1]-1] if k[1]>2026 else r
                ratio=float(preceding['real_gdp_trn'])/float(preceding['supply_potential_real_trn'])
                eq('VAT_OFF_income_lag',float(r['b5_b125_utilization']),ratio,'index')
            support.append(dict(mode=mode,policy=k[0],year=k[1],structure_active=enabled,
                                tech=r.get('b5_b10_technology',''),gdp=r['real_gdp_trn']))
        if mode=='OFF':
            for k,r in raw.items():
                old=native122[k]
                for name in r.keys() & old.keys():
                    if r[name]==old[name]:
                        off_exact_cells+=1
                    elif r[name] and old[name]:
                        try:
                            x,y=float(r[name]),float(old[name])
                        except ValueError:
                            raise AssertionError((k,name,r[name],old[name]))
                        eq('OFF_B122_numerical_delta',x,y)
            for k,r in normalized.items():
                for name in MACRO:
                    if r[name] and ref122[k][name]:
                        eq('OFF_B122_macro_projection',float(r[name]),float(ref122[k][name]))
        fixed_vat={(r['scenario'],r['year']):r for r in read(fixed(a.b125,f'{mode}_Native_VAT_Trace.csv'))}
        for r in read(native/'VAT_Trace.csv'):
            base=fixed_vat[r['scenario'],r['year']]
            for field in ('standard_rate','food_rate','medical_coverage','education_coverage','residential_rent_coverage'):
                eq('VAT_statutory',float(r[field]),float(base[field]),'index')
        capital_anchor=580.*float(json.loads((work/'Cases.json').read_text())['B113_reallocation']['k'])
        for p in POLICIES:
            previous_util=1.
            previous_c=0.
            for y in range(2026,2056):
                k=p,y
                r,n,i=raw[k],normalized[k],invest[k]
                assert r['resolution_converged']=='True'
                v=lambda name:float(r[name])
                trace=lambda name:v('b5_b126_'+name)
                ix=lambda name:float(i[name])
                cap=v('supply_potential_real_trn')
                want=v('desired_real_trn')
                gdp=v('real_gdp_trn')
                util=gdp/cap
                c=trace('consumption')
                core=ix('legacy_demand_core')
                shift=ix('demand_shift')
                d=v('implicit_gdp_deflator')
                formation=ix('formation')
                debit=ix('allocation_transfer')
                c_pre=v('consumption_real_trn')
                c_post=float(n['consumption_real_trn'])
                demand_bits={name:trace(name) for name in ('filtered_policy_investment','extra_private_investment',
                      'extra_public_investment','extra_government_purchases','education','service','finite_other','supply_absorption')}
                observed=math.fsum([core,shift,c,*demand_bits.values()])
                residual=want-observed
                eq('desired_arithmetic',math.fsum([observed,residual]),want,'demand')
                if p=='N3':
                    eq('N3_observed_demand_terms',observed,want,'demand')
                eq('GDP_min',gdp,min(cap,want),'demand')
                eq('technology_zero',ix('technology'),1.,'index')
                eq('nominal_GDP',v('nominal_gdp_trn'),gdp*d)
                eq('one_consumption_debit',c_post,c_pre-debit)
                eq('consumption_partial_adjustment',c,0. if y==2026 else .4*previous_c+.6*trace('target'))
                assert 0.<util<=1.+TOL['index'] and c_post>=0.
                assert bool(r.get('b5_b125_earned_core'))==(mode=='ON')
                ecore=v('b5_b125_earned_core') if mode=='ON' else cap
                if mode=='ON':
                    eq('income_prior_util',v('b5_b125_utilization'),previous_util,'index')
                    eq('income_core',ecore,cap*previous_util)
                    eq('old_gap_absent',v('b5_inherited_lagged_income'),0.)
                    eq('common_baseline',v('b5_b125_baseline'),.6*core)
                    eq('income_main',v('b5_b125_income_main_delta'),.6*(ecore-core)*d)
                    eq('common_consumption',c_pre,.6*core+c)
                if y<2055:
                    following=raw[p,y+1]
                    next_capacity=580.*float(following['b5_b10_disruption'])*(
                        (ix('capital_close')-float(following['b5_b10_damage']))/capital_anchor)**.35*(
                        float(following['b5_b10_labor_index'])**.65)
                    eq('capital_to_next_capacity',next_capacity,float(following['supply_potential_real_trn']))
                wage=v('b5_wage_bill')
                b4=trace('natural_b4')
                eq('single_b4',b4,v('b5_wage_bill_before_gap')-.6*ecore*d+v('b5_cash_adjustment'))
                eq('insurance_gross',v('b5_book_common_contribution'),wage*85.211123494/360.)
                eq('insurance_fiscal_export',v('social_contributions'),booked['BASE',p,y])
                if y==2026:
                    for name,x,b in [('real',gdp,580.),('nominal',v('nominal_gdp_trn'),600.),('consumption',c_post,348.)]:
                        eq('anchor_'+name,x,b)
                donor_raw=ix('consumption_increment')
                expected=c-(trace('legacy_table_C') if p=='N3' and mode=='OFF' else 0.)
                eq('donor_definition',donor_raw,expected)
                if p=='N3':
                    def hold_orders(donor):
                        return allocate(gdp,ix('delivery_ratio'),ix('available_orders'),
                                        ix('ordinary_identifiable_orders'),ix('depreciation'),donor,
                                        ix('allocation_protected_work'))[0]
                    eq('donor_fixed_arithmetic',hold_orders(expected),debit)
                    mechanical.append(dict(mode=mode,year=y,C=c,legacy_table_C=trace('legacy_table_C'),
                        donor_old=c-trace('legacy_table_C'),donor_new=c,
                        transfer_old_at_same_state=hold_orders(c-trace('legacy_table_C')),
                        transfer_new_at_same_state=hold_orders(c),actual_transfer=debit))
                baseline=c_pre-c
                demand.append(dict(mode=mode,policy=p,year=y,desired=want,legacy_core=core,
                    baseline_consumption_within_core_proxy=.6*core,old_core_other_unidentified=.4*core,
                    reported_baseline_consumption=baseline,consumption_increment=c,
                    usual_investment_authorization=ix('ordinary_authorized'),
                    embedded_ordinary_envelope=v('b5_b10_b11_preexisting_demand_envelope'),
                    net_usual_shift=shift,**demand_bits,other_unidentified_addon=residual,
                    arithmetic_residual=want-math.fsum([observed,residual])))
                eq('ordinary_shift',shift,ix('ordinary_authorized')-v('b5_b10_b11_preexisting_demand_envelope'))
                resource.append(dict(mode=mode,policy=p,year=y,gdp=gdp,reported_consumption=c_post,
                     native_policy_investment=v('investment_real_trn'),formation=formation,
                     uniform_formation=ix('uniform_formation'),replacement_delivered=v('b5_b10_replacement'),
                     expansion_delivered=v('b5_b10_expansion'),update_transfer=debit,demolition_damage=ix('damage'),
                     repairs=ix('repair'),reconstruction_imports=v('b5_b10_reconstruction_imports'),
                     available_orders=ix('available_orders'),ordinary_delivered_before_transfer=ix('ordinary_preallocation_delivered'),
                     blended_delivery_ratio=ix('delivery_ratio')))
                line=dict(mode=mode,policy=p,year=y,binding=n['binding'],capacity=cap,output=gdp,
                         utilization=util,lagged_utilization=previous_util,earned_core=ecore,wage_bill=wage,
                         insurance_common=v('b5_book_common_contribution'),insurance_household_real_delta=v('b5_household_contribution_real_delta'),
                         natural_b4=b4,policy_cash_nominal=trace('policy_cash'),
                         old_gap_income=v('b5_inherited_lagged_income'),
                         income_main_nominal=v('b5_b125_income_main_delta') if mode=='ON' else 0.,
                         consumption_target=trace('target'),consumption_increment=c,allocation_increment=donor_raw,
                         mobilizable_consumption=ix('allocation_donor'),ordinary_finance=ix('ordinary_finance'),
                         operation_proxy=v('b5_b102_operating_proxy'),price_funding_factor=v('b5_b7_finance_price_factor'),
                         next_capacity=float(raw[p,y+1]['supply_potential_real_trn']) if y<2055 else None,
                         **{name:float(n[name]) if n[name] else None for name in MACRO},
                         **{name:ix(name) for name in INV})
                paths.append(line)
                snapshots[mode,k]=line
                previous_util=util
                previous_c=c
    comparison=[]
    summary=[]
    for p in POLICIES:
        for mode in ('OFF','ON'):
            sequence=[snapshots[mode,(p,y)] for y in range(2026,2056)]
            first=next((r['year'] for r in sequence if r['binding']=='DEMAND'),None)
            transitions=';'.join(f"{r['year']}:{r['binding']}" for s,r in zip(sequence,sequence[1:]) if r['binding']!=s['binding'])
            low=min(sequence,key=lambda r:r['utilization'])
            summary.append(dict(mode=mode,policy=p,first_demand=first,
                demand_years=sum(r['binding']=='DEMAND' for r in sequence),transitions=transitions,
                min_util=low['utilization'],min_util_year=low['year'],
                **{k+'_2055':sequence[-1][k] for k in (*MACRO,'wage_bill','consumption_target','ordinary_authorized')},
                **{k+'_sum':math.fsum(r[k] for r in sequence) for k in FLOW}))
        for y in range(2026,2056):
            k=p,y
            row=dict(policy=p,year=y)
            for name in (*MACRO,'binding'):
                vals=(snapshots['ON',k][name],snapshots['OFF',k][name],ref122[k][name],ref125[k][name])
                row.update({f'{name}_{version}':value for version,value in zip(('ON','OFF','B122','B125_ON'),vals)})
                if name!='binding' and all(v is not None and v!='' for v in vals):
                    row.update({f'{name}_{label}':float(x)-float(z) for label,x,z in (
                        ('ON_minus_OFF',vals[0],vals[1]),('OFF_minus_B122',vals[1],vals[2]),
                        ('ON_minus_B125_ON',vals[0],vals[3]))})
            comparison.append(row)
    differences=[]
    for p in POLICIES:
        rows=[r for r in comparison if r['policy']==p]
        for comparison_type in ('ON_minus_OFF','OFF_minus_B122','ON_minus_B125_ON'):
            differences.append(dict(policy=p,comparison=comparison_type,
                **{field+'_2055':rows[-1].get(field+'_'+comparison_type) for field in MACRO},
                **{field+'_sum':math.fsum(r[field+'_'+comparison_type] for r in rows) for field in FLOW}))
    for name,rows in [('Effects_Summary',differences),('Demand_Account',demand),('Resource_Allocation',resource),('Dynamics',paths),
                      ('VAT_Internal_Scope',support),('N3_Donor_Arithmetic',mechanical),
                      ('Comparison',comparison),('Period_Summary',summary),
                      ('Cycle_Checks',[dict(check=k,count=n,max_abs=e) for k,(n,e) in count.items()])]:
        write(a.out/(name+'.csv'),rows)
    status=dict(target_years=len(paths),internal_years=len(support),inherited_checks=native_counts,
                focused_checks=sum(n for n,e in count.values()),off_exact_shared_native_cells=off_exact_cells,failures=0,tolerances=TOL)
    (a.out/'Verification.json').write_text(json.dumps(status,indent=2)+'\n')
    print(json.dumps(status))


if __name__=='__main__':
    main()
