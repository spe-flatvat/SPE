"""Validate the native experiment and build annual four-way and channel comparisons."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import shutil
import sys

from Extract_Cash import cash,n3
from Run_Consumption import TOL

VERSIONS=('B115','B122','B123','B124')
ANNUAL=('real_gdp_trn','nominal_gdp_trn','consumption_real_trn','household_real_resources',
        'native_consumption_proxy_before_allocation','allocation_transfer','desired_real_trn',
        'supply_potential_real_trn','legacy_demand_core','demand_shift','formation','capital_close',
        'investment_real_trn','implicit_gdp_deflator','inflation_pct','tax_revenue_trn','social_contributions',
        'gg_pb','central_uncovered_need','central_debt','binding')
FLOWS=('real_gdp_trn','nominal_gdp_trn','consumption_real_trn','household_real_resources','formation',
       'investment_real_trn','tax_revenue_trn','social_contributions','gg_pb','central_uncovered_need',
       'desired_real_trn','supply_potential_real_trn','target','filtered_increment','allocation_transfer',
       'base_consumption','unidentified_other_demand','resource_minus_consumption')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('engine','base','b12','b123','cache','work','out'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    sys.path[:0]=[str(a.engine.resolve()), str(a.b123.resolve())]
    from Analyze import write
    from Run_Expansion import MODE,TAG,read
    from Analyze_Expansion import main as prior_analysis,verified
    inherited=a.work/'inherited'
    inherited.mkdir(exist_ok=True)
    sys.argv=[sys.argv[0],*[v for k,path in [('engine',a.engine),('base',a.base),('b12',a.b12),
              ('cache',a.cache),('work',a.work),('out',inherited)] for v in ('--'+k,str(path))]]
    assert not prior_analysis(), 'Inherited production, fiscal, allocation and price checks'
    for name in ('Annual.csv','Investment.csv','Allocation.csv','Fiscal.csv','Native_Annual.csv',
                 'Native_Fiscal.csv','Native_Dependencies.json','Native_Schedule.json','Native_Validation.json',
                 'Checks_Native.csv','Checks_Focused.csv','Cases.json','Jobs.json','Fixed_Expansion.csv',
                 ):
        shutil.copyfile(inherited/name,a.out/name)
    heads=[n3(read(p)) for p in (verified(a.base,'Annual/C_NEGATIVE_M05__'+MODE+'__BACKGROUND.csv'),
                                verified(a.b12,'Annual.csv'),verified(a.b123,'Annual.csv'),
                                inherited/'Annual.csv')]
    raws=[n3(read(p)) for p in (a.out/'Reference_Annual.csv',verified(a.b12,'Native_Annual.csv'),
                               verified(a.b123,'Native_Annual.csv'),inherited/'Native_Annual.csv')]
    fixed=n3([dict(r,policy='N3',condition='C',path='NEGATIVE_M05',risk_case='BACKGROUND')
              for r in read(a.out/'Fixed_Cash.csv')])
    native=a.work/'native'/f'{MODE}__C_NEGATIVE_M05'
    helpers=read(native/'Annual_VAT_OFF.csv')
    assert len(helpers)==90
    base_helpers=[r for r in read(native/'Annual_BASE.csv') if r['policy']!='N3']
    assert len(base_helpers)==60
    assert all(r.get('b5_b124_active','') in ('','False') for r in helpers+base_helpers)
    support=[dict(phase=phase,policy=r['policy'],year=r['year'],active=r.get('b5_b124_active',''),
                  applied_expansion=r.get('b5_b10_b123_applied_expansion',''),real_gdp_trn=r['real_gdp_trn'])
             for phase,rows in [('BASE',base_helpers),('VAT_OFF',helpers)] for r in rows]
    write(a.out/'Internal_Scope.csv',support)
    stats=defaultdict(lambda:[0,0.])
    def check(name,x,y,year,t='levels'):
        err=abs(x-y)
        stats[name][0]+=1
        stats[name][1]=max(err,stats[name][1])
        assert math.isfinite(err) and err<=TOL[t],(name,year,x,y,err)
    rows=[]
    channels=[]
    history=defaultdict(float)
    prev={}
    raw_prev={}
    for i,year in enumerate(range(2026,2056)):
        line={'year':year}
        for j,version in enumerate(VERSIONS):
            r,x=heads[j][i],raws[j][i]
            v=lambda k:float(x[k])
            c=lambda k:float(r[k])
            traced=j in (0,3)
            filtered=v('b5_b10_consumption_increment')
            lam=float(raws[0][i]['b5_b124_lambda'])
            weight=float(raws[0][i]['b5_b124_cash_weight'])
            target=(filtered-(1-lam)*prev[version])/lam if i else 0.
            native_target=v('b5_b124_target') if traced else None
            native_filtered=v('b5_b124_filtered') if traced else None
            if traced:
                check('native_increment_bridge',filtered,native_filtered-v('b5_b124_base_component'),year)
                if i:
                    check('native_partial_adjustment',native_filtered,(1-lam)*raw_prev[version]+lam*native_target,year)
                raw_prev[version]=native_filtered
            d=v('b5_native_core_deflator')
            natural=cash(x)
            applied=v('b5_b124_cash_applied') if traced else natural
            if j==3:
                assert x['b5_b124_active']=='True' and applied==float(fixed[i]['fixed_cash_nominal'])
                assert natural==v('b5_b124_cash_natural')
                assert d==v('b5_b124_deflator')
                check('income_gap_before_intervention',v('b5_b124_gap_income'),v('b5_inherited_lagged_income'),year)
            gap=v('b5_inherited_lagged_income')
            c_before=c('native_consumption_proxy_before_allocation')
            c_after=c('consumption_real_trn')
            debit=c('allocation_transfer')
            base=c_before-filtered
            if i:
                check('partial_adjustment',filtered,(1-lam)*prev[version]+lam*target,year)
                check('consumption_debit',c_after,c_before-debit,year)
            prev[version]=filtered
            b4_term=weight*applied/d
            gap_term=weight*gap/d
            residual=target-b4_term-gap_term
            for label,value in [('b4',b4_term),('gap',gap_term),('other',residual)]:
                k=(version,label)
                if i:
                    history[k]=(1-lam)*history[k]+lam*value
            check('filtered_channel_sum',filtered,sum(history[version,k] for k in ('b4','gap','other')),year)
            demand=c('desired_real_trn')
            supply=c('supply_potential_real_trn')
            check('GDP_binding',c('real_gdp_trn'),min(demand,supply),year)
            check('nominal_real',c('nominal_gdp_trn'),c('real_gdp_trn')*c('implicit_gdp_deflator'),year)
            line.update({k+'_'+version:r[k] if k=='binding' else (c(k) if r[k] else None) for k in ANNUAL})
            values=dict(target=target if i else None,native_target=native_target,native_filtered=native_filtered,
                filtered_increment=filtered,base_consumption=base,
                resources=c('household_real_resources'),resource_minus_consumption=c('household_real_resources')-c_after,
                nominal_b4_natural=natural,nominal_b4_applied=applied,nominal_b4_intervention=applied-natural,
                wage_resource_adjustment=v('b5_wage_resource_adjustment'),wage_bill=v('b5_wage_bill'),
                wage_reset=v('b5_b7_wage_reset_factor'),insurance_household_real=v('b5_household_contribution_real_delta'),
                lagged_gap=v('b5_lagged_gap'),lagged_gap_nominal=gap,
                target_b4=b4_term,target_gap=gap_term,target_other=residual if i else None,
                filtered_b4=history[version,'b4'],filtered_gap=history[version,'gap'],filtered_other=history[version,'other'],
                unidentified_other_demand=demand-c('legacy_demand_core')-c('demand_shift')-filtered,
                demand_minus_supply=demand-supply)
            line.update({k+'_'+version:val for k,val in values.items()})
            channels.append(dict(year=year,version=version,**values,policy_cash_nominal=v('b5_b124_policy_cash') if traced else None,
                native_consumption=c_before,real_consumption=c_after,allocation_debit=debit,
                demand=demand,supply=supply,legacy_demand_core=c('legacy_demand_core'),demand_shift=c('demand_shift')))
        for field in [*ANNUAL,*values]:
            if field=='binding':
                continue
            for newer,older in zip(VERSIONS[1:],VERSIONS):
                x,y=line[field+'_'+newer],line[field+'_'+older]
                line[field+'_'+newer+'_minus_'+older]=x-y if x is not None and y is not None else None
        rows.append(line)
    summary=[]
    for version in VERSIONS:
        summary.append(dict(version=version,
          first_demand_year=next((r['year'] for r in rows if r['binding_'+version]=='DEMAND'),None),
          demand_year_count=sum(r['binding_'+version]=='DEMAND' for r in rows),
          supply_year_count=sum(r['binding_'+version]=='SUPPLY' for r in rows),
          **{k+'_2055':rows[-1][k+'_'+version] for k in (*ANNUAL,*values) if k!='binding'},
          **{k+'_sum':math.fsum(r[k+'_'+version] for r in rows if r[k+'_'+version] is not None) for k in FLOWS}))
    write(a.out/'Comparison.csv',rows)
    write(a.out/'Consumption_Channels.csv',channels)
    write(a.out/'Period_Summary.csv',summary)
    write(a.out/'Checks_Consumption.csv',[dict(check=k,count=n,max_abs=e) for k,(n,e) in stats.items()])
    inherited_status=json.loads((inherited/'Validation.json').read_text())
    inherited_status.update(consumption_checks=sum(n for n,_ in stats.values()),exact_input_years=30,
                            helper_nonintervention_rows=len(support),off_counterfactual_run=False)
    (a.out/'Validation.json').write_text(json.dumps(inherited_status,indent=2)+'\n')
    print(json.dumps(inherited_status))


if __name__=='__main__':
    main()
