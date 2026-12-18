"""Verify the instrumented reference against B11-5, then extract exact nominal cash."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

from Run_Consumption import TOL


def n3(rows):
    result=sorted((r for r in rows if r['policy']=='N3'),key=lambda r:int(r['year']))
    assert [int(r['year']) for r in result]==list(range(2026,2056))
    assert all((r['condition'],r['path'],r['risk_case'])==('C','NEGATIVE_M05','BACKGROUND') for r in result)
    return result


def cash(r):
    return float(r['b5_cash_adjustment'])+float(r['b5_wage_resource_adjustment'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('engine','b123','base','cache','work','out'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    sys.path[:0]=[str(a.engine.resolve()),str(a.b123.resolve())]
    from Run_Expansion import MODE,TAG,read
    from Analyze_Expansion import verified
    from Analyze import run,write
    from Fetch import fetch
    b103='handoff/rp024-b10-3-price-nominal-real-dynamics-20261216/'
    config=json.loads(fetch(a.cache.resolve(),'2d4a70abcfcff916b1980c7176d4e1358d06f061',b103+'Settings.json').read_text())
    shares=config['sna_2024_billion_yen']
    household_share=shares['household_actual']/sum(shares.values())
    checked=a.work/'checked'
    run(a.work,a.cache,checked)
    checks=read(checked/'Checks.csv')
    assert sum(int(r['failed']) for r in checks)==0
    write(a.out/'Reference_Native_Checks.csv',checks)
    count=0
    max_error=0.
    for group,name in [('Annual','C_NEGATIVE_M05__'+MODE+'__BACKGROUND.csv'),
                        ('Investment',TAG),('Allocation',TAG),('Fiscal',TAG)]:
        fixed=[r for r in read(verified(a.base,group+'/'+name)) if r['policy']=='N3']
        replay=[r for r in read(checked/group/TAG) if r['policy']=='N3']
        key=lambda r:(r['year'],r.get('scope'))
        expected={key(r):r for r in fixed}
        assert len(fixed)==len(replay)==(120 if group=='Fiscal' else 30)
        assert set(expected)=={key(r) for r in replay}
        for r in replay:
            old=expected[key(r)]
            for field in r.keys() & old.keys():
                if not r[field] or not old[field]:
                    continue
                try:
                    x,y=float(r[field]),float(old[field])
                except ValueError:
                    assert r[field]==old[field],(group,key(r),field,r[field],old[field])
                    continue
                if not (math.isfinite(x) and math.isfinite(y)):
                    assert r[field]==old[field]
                    continue
                error=abs(x-y)
                is_index=any(k in field for k in ('index','ratio','deflator','rate','pct','factor','technology'))
                assert error<=TOL['indexes' if is_index else 'levels'],(group,key(r),field,x,y)
                count+=1
                max_error=max(max_error,error)
    native=a.work/'native'/f'{MODE}__C_NEGATIVE_M05'
    data=n3(read(native/'Annual_BASE.csv'))
    output=[]
    for r in data:
        v=lambda k:float(r[k])
        assert r['b5_b124_active']=='False'
        assert v('b5_b124_cash_natural')==v('b5_b124_cash_applied')==cash(r)
        d=v('b5_b124_deflator')
        pension,household=v('b5_pension_real_delta'),v('b5_household_contribution_real_delta')
        assert household==v('b5_real_contribution_delta')*household_share
        anchor=sum((.454874699,1.739274699,83.016974096))
        d0=600./580.
        assert v('b5_real_contribution_delta')==(v('b5_gross_common_contribution')/(d/d0)-anchor)/d0
        assert (pension-household)*d==v('b5_cash_adjustment')
        gross=.6*580.*v('b5_real_wage_index')*v('b5_effective_labor_index')*d
        gross*=v('b5_b7_wage_reset_factor')
        assert gross==v('b5_wage_bill_before_gap')
        wage=v('b5_wage_bill_before_gap')-.6*v('supply_potential_real_trn')*d
        assert wage==v('b5_wage_resource_adjustment')
        output.append(dict(year=r['year'],fixed_cash_nominal=cash(r),deflator=d,
                           wage_resource_adjustment=wage,wage_reset=v('b5_b7_wage_reset_factor'),
                           pension_real=pension,household_contribution_real=household,
                           contribution_real_delta=v('b5_real_contribution_delta'),
                           wage_bill_before_gap=v('b5_wage_bill_before_gap')))
    write(a.out/'Fixed_Cash.csv',output)
    write(a.out/'Reference_Annual.csv',data)
    write(a.out/'Reference_Fiscal.csv',n3_fiscal(read(native/'Fiscal_BASE.csv')))
    (a.out/'Reference_Verification.json').write_text(json.dumps(
        dict(compared_numeric_cells=count,max_absolute_error=max_error,exact_cash_years=len(output),
             native_checks=sum(int(r['n']) for r in checks),household_share=household_share),indent=2)+'\n')


def n3_fiscal(rows):
    return [r for r in rows if r['policy']=='N3']


if __name__=='__main__':
    main()
