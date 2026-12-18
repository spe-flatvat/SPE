"""Generate fixed-control comparisons and check B12-5's transmission."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

from Run_Common import JOB,TOL
from Common_Income import household_bridge,utilization

TAG=JOB+'__BACKGROUND.csv'
POLICIES=('SQ','F','N3')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('engine','base','cache','on','off','out'):
        p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    from Analyze import read,write,run
    manifest={r['path']:r for r in read(a.base/'Manifest.csv')}
    def fixed(group,name):
        path=f'{group}/{name}'
        data=(a.base/path).read_bytes()
        assert len(data)==int(manifest[path]['bytes'])
        assert hashlib.sha256(data).hexdigest()==manifest[path]['sha256']
        return read(a.base/path)
    record={}
    def eq(check,x,y,t='level'):
        z=abs(x-y)
        assert math.isfinite(z) and z<=TOL[t], (check,x,y,z)
        stat=record.setdefault(check,[0,0.])
        stat[0]+=1
        stat[1]=max(stat[1],z)
    eq('anchor_boundary',household_bridge(2026,580.,580.,.5,600/580,.6)['income_main_delta'],0.)
    eq('full_utilization_boundary',household_bridge(2027,500.,500.,1.,1.,.6)['income_main_delta'],0.)
    eq('lag_boundary',household_bridge(2027,500.,500.,.9,1.,.6)['earned_core'],450.)
    key=lambda r:(r['policy'],int(r['year']))
    versions={}
    for name,work in [('ON',a.on),('OFF',a.off)]:
        staged=work/'native'/JOB
        run(work,a.cache,work/'checked')
        checks=read(work/'checked/Checks.csv')
        assert sum(int(r['failed']) for r in checks)==0
        write(a.out/f'{name}_Fixed_Checks.csv',checks)
        for group in ('Annual','Investment','Allocation','Fiscal'):
            shutil.copyfile(work/'checked'/group/TAG,a.out/f'{name}_{group}.csv')
        for suffix in ('Annual_BASE.csv','Fiscal_BASE.csv','Annual_VAT_OFF.csv','VAT_Trace.csv',
                       'Validation.json','Schedule.json','Dependencies.json','Cash_Sources_BASE.csv','Social_Contributions.csv'):
            shutil.copyfile(staged/suffix,a.out/f'{name}_Native_{suffix}')
        shutil.copyfile(work/'staged'/JOB/'Execution.log',a.out/f'{name}_Native.log')
        shutil.copyfile(work/'Patches.json',a.out/f'{name}_Patches.json')
        versions[name]={key(r):r for r in read(staged/'Annual_BASE.csv')}
        assert len(versions[name])==90
        assert all(r['resolution_converged']=='True' for r in versions[name].values())
    for k in ('Schedule.json','Dependencies.json'):
        assert (a.out/f'ON_Native_{k}').read_bytes()==(a.out/f'OFF_Native_{k}').read_bytes()
    for k in ('Cases.json','Jobs.json'):
        assert (a.on/k).read_bytes()==(a.off/k).read_bytes()
        shutil.copyfile(a.on/k,a.out/k)
    refs={}
    for group in ('Annual','Investment','Allocation','Fiscal'):
        filename='C_NEGATIVE_M05__B113_reallocation__BACKGROUND.csv' if group=='Annual' else TAG
        reference=fixed(group,filename)
        refs[group]=reference
        replay=read(a.out/f'OFF_{group}.csv')
        row_key=lambda r:(*key(r),r.get('scope'))
        indexed={row_key(r):r for r in reference}
        assert len(indexed)==len(reference)==len(replay)
        maximum=0.
        for r in replay:
            old=indexed[row_key(r)]
            for k in old.keys() & r.keys():
                if not old[k] or not r[k]:
                    continue
                try:
                    x,y=float(old[k]),float(r[k])
                except ValueError:
                    assert old[k]==r[k],(group,k,row_key(r))
                    continue
                if math.isfinite(x) and math.isfinite(y):
                    eq('OFF_fixed_'+group,x,y,'index' if any(t in k for t in ('ratio','index','rate','deflator','factor','pct','technology')) else 'level')
                    maximum=max(maximum,abs(x-y))
                else:
                    assert old[k]==r[k]
        assert maximum==0.,(group,maximum)
    comparison=[]
    traces=[]
    fields=('real_gdp_trn','nominal_gdp_trn','desired_real_trn','supply_potential_real_trn','binding',
            'household_real_resources','consumption_real_trn','native_consumption_proxy_before_allocation',
            'allocation_transfer','investment_real_trn','formation','capital_close','depreciation',
            'implicit_gdp_deflator','tax_revenue_trn','social_contributions','gg_pb','central_debt',
            'central_uncovered_need','inflation_pct')
    invest=('ordinary_wanted','ordinary_authorized','ordinary_preallocation_delivered','demand_shift','technology')
    fixed_annual={key(r):r for r in refs['Annual']}
    on_annual={key(r):r for r in read(a.out/'ON_Annual.csv')}
    fixed_invest={key(r):r for r in refs['Investment']}
    on_invest={key(r):r for r in read(a.out/'ON_Investment.csv')}
    vat={(r['scenario'],int(r['year'])):r for r in read(a.out/'ON_Native_VAT_Trace.csv')}
    booked={(r['scenario'],*key(r)):float(r['social_contributions']) for r in read(a.out/'ON_Native_Social_Contributions.csv')}
    off_vat={(r['scenario'],int(r['year'])):r for r in read(a.out/'OFF_Native_VAT_Trace.csv')}
    for k,r in vat.items():
        for field in ('standard_rate','food_rate','education_coverage','medical_coverage','residential_rent_coverage'):
            eq('statutory_VAT_trace',float(r[field]),float(off_vat[k][field]),'index')
    for phase in ('Annual_BASE','Annual_VAT_OFF'):
        on={key(r):r for r in read(a.out/f'ON_Native_{phase}.csv')}
        off={key(r):r for r in read(a.out/f'OFF_Native_{phase}.csv')}
        assert len(on)==len(off)==90
        for policy in POLICIES:
            prior_util=1.
            prior_c=0.
            for year in range(2026,2056):
                k=policy,year
                r,s=on[k],off[k]
                v=lambda name:float(r[name])
                b=lambda name:v('b5_b125_'+name)
                old=lambda name:float(s[name])
                assert not any(name.startswith('b5_b125_') for name in s)
                d=v('implicit_gdp_deflator')
                core=v('b5_b10_legacy_demand_core')
                cap=v('supply_potential_real_trn')
                y=v('real_gdp_trn')
                wage=v('b5_wage_bill')
                gross=v('b5_book_common_contribution')
                eq('lagged_utilization',b('utilization'),prior_util,'index')
                eq('income_core',b('earned_core'),cap*prior_util)
                eq('common_baseline',b('baseline'),.6*core)
                eq('common_main_income',b('income_main_delta'),.6*(cap*prior_util-core)*d)
                eq('old_gap_income_disabled',v('b5_inherited_lagged_income'),0.)
                eq('wage_form',wage,.6*580.*(b('earned_core')/580./v('b5_effective_labor_index'))**.5*
                   v('b5_effective_labor_index')*d*v('b5_b7_wage_reset_factor'))
                eq('insurance_formation',gross,wage*85.211123494/360.)
                eq('insurance_fiscal_export',v('social_contributions'),booked[r['scenario'],*k])
                eq('insurance_shares',gross,sum(v('b5_'+n+'_contribution') for n in ('household','employer','imputed')))
                if policy=='SQ':
                    eq('SQ_fiscal_common_contribution',v('social_contributions'),gross)
                vat_price=float(vat[r['scenario'],year]['household_direct_price_benefit_trn']) if policy=='F' else 0.
                eq('household_resources',v('household_resource_nominal_trn'),
                   b('income_base_nominal')+b('policy_cash')+b('feedback')-vat_price)
                eq('b4_no_duplication',b('b4_cash'),wage-.6*b('earned_core')*d+v('b5_cash_adjustment'))
                eq('partial_adjustment',b('increment'),0. if year==2026 else .4*prior_c+.6*b('target'))
                eq('allocation_increment',v('b5_b10_consumption_increment'),b('increment'))
                eq('preallocation',v('consumption_real_trn'),b('baseline')+b('increment'))
                eq('realized_consumption',b('realized'),v('consumption_real_trn')-v('b5_b10_allocation_consumption_debit'))
                assert 0.<=b('realized')<=y+TOL['level']
                eq('GDP_minimum',y,min(cap,v('desired_real_trn')))
                eq('nominal_GDP',v('nominal_gdp_trn'),y*d)
                eq('technology_path',v('b5_b10_technology'),.995**(year-2026),'index')
                if phase=='Annual_BASE' and r['policy_vat_standard_rate']:
                    eq('VAT_schedule',v('policy_vat_standard_rate'),old('policy_vat_standard_rate'),'index')
                if year==2026:
                    eq('anchor_real',y,580.)
                    eq('anchor_nominal',v('nominal_gdp_trn'),600.)
                    eq('anchor_consumption',b('realized'),348.)
                prior_util=utilization(y,cap)
                prior_c=b('increment')
                traces.append(dict(phase=phase,policy=policy,year=year,old_core=core,capacity=cap,output=y,
                    desired=v('desired_real_trn'),demand_other_residual=v('desired_real_trn')-core-
                    v('b5_b10_demand_shift')-b('increment'),wage_bill=wage,contribution=gross,
                    fiscal_social_contributions=v('social_contributions'),
                    fiscal_policy_contribution_delta=v('social_contributions')-gross,
                    household_contribution=v('b5_household_contribution'),pension_real_delta=v('b5_pension_real_delta'),
                    real_household_resources=v('household_resource_nominal_trn')/d,vat_price_excluded_from_F_resources=vat_price,
                    main_income_target=.8*.72*b('income_main_delta')/d,
                    b4_target=.8*.72*b('b4_cash')/d,
                    policy_and_other_target=b('target')-.8*.72*(b('income_main_delta')+b('b4_cash'))/d,
                    **{n.removeprefix('b5_b125_'):float(value) for n,value in r.items() if n.startswith('b5_b125_')}))
                if phase!='Annual_BASE':
                    continue
                line=dict(policy=policy,year=year)
                for keys,ref,new in ((fields,fixed_annual[k],on_annual[k]),(invest,fixed_invest[k],on_invest[k])):
                    for field in keys:
                        x,z=ref[field],new[field]
                        line[field+'_B115']=x
                        line[field+'_ON']=z
                        line[field+'_difference']=float(z)-float(x) if x and z and field!='binding' else ''
                line.update(wage_bill_ON=wage,wage_bill_B115=old('b5_wage_bill'),
                            wage_bill_difference=wage-old('b5_wage_bill'))
                comparison.append(line)
    write(a.out/'Comparison.csv',comparison)
    write(a.out/'Household_Transmission.csv',traces)
    summary=[]
    for policy in POLICIES:
        rows=[r for r in comparison if r['policy']==policy]
        for version in ('B115','ON'):
            summary.append(dict(policy=policy,version=version,
                first_demand=next((r['year'] for r in rows if r['binding_'+version]=='DEMAND'),None),
                demand_years=sum(r['binding_'+version]=='DEMAND' for r in rows),
                **{n+'_2055':rows[-1][n+'_'+version] for n in (*fields,*invest,'wage_bill') if n!='binding'},
                **{n+'_sum':math.fsum(float(r[n+'_'+version]) for r in rows) for n in
                   ('real_gdp_trn','consumption_real_trn','household_real_resources','formation','tax_revenue_trn','gg_pb')}))
    write(a.out/'Period_Summary.csv',summary)
    write(a.out/'Checks_Income.csv',[dict(check=k,count=n,max_abs=z) for k,(n,z) in record.items()])
    status=dict(on_base=90,off_base=90,on_internal_vat_off=90,off_internal_vat_off=90,
                new_checks=sum(n for n,_ in record.values()),failures=0,tolerances=TOL)
    (a.out/'Verification.json').write_text(json.dumps(status,indent=2)+'\n')
    print(json.dumps(status))


if __name__=='__main__':
    main()
