"""Compare decision proxies on the fixed paths; never feed them to the model."""
import argparse
import csv
import hashlib
from pathlib import Path
from Decision_Filter import marginal_authorized,adjusted_unmet


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(path,data):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def fixed(root,name):
    receipt=next(r for r in rows(root/'Manifest.csv') if r['path']==name)
    p=root/name
    b=p.read_bytes()
    assert len(b)==int(receipt['bytes']) and hashlib.sha256(b).hexdigest()==receipt['sha256']
    return p


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    result=[]
    summary=[]
    for mode in ('ON','OFF'):
        for policy in ('SQ','F','N3'):
            data=sorted((r for r in rows(fixed(a.base,f'{mode}_Native_Annual_BASE.csv')) if r['policy']==policy),
                        key=lambda r:int(r['year']))
            assert len(data)==30
            histories={k:[0.,0.] for k in ('raw','expansion_only','all_authorized')}
            series=[]
            for r in data:
                v=lambda k:float(r[k])
                k=lambda n:v('b5_b10_'+n)
                order,y,capacity=(v(n) for n in ('desired_real_trn','real_gdp_trn','supply_potential_real_trn'))
                cap,wanted,authorized=(k(n) for n in ('ordinary_funding_cap','ordinary_wanted','ordinary_authorized'))
                extra=marginal_authorized(cap,wanted,k('b129_expansion') if mode=='ON' else 0.)
                assert 0.<=extra<=authorized
                values=dict(raw=0.,expansion_only=extra,all_authorized=authorized)
                persistent={n:min(h[-2:]) for n,h in histories.items()}
                neutral=k('ordinary_finance')*.90+(k('b129_uplift') if mode=='ON' else 0.)
                applied={n:min(max(0.,k('ordinary_finance')-neutral),
                          k('ordinary_finance')*min(.10,2.*max(s,k('prevailing_expansion')))) for n,s in persistent.items()}
                for n in histories:
                    histories[n].append(adjusted_unmet(order,y,capacity,values[n]))
                assert 0.<=persistent['all_authorized']<=persistent['expansion_only']<=persistent['raw']
                if mode=='ON':
                    assert abs(applied['raw']-k('b129_expansion'))<=1e-9
                line=dict(base=mode,policy=policy,year=r['year'],desired=order,output=y,capacity=capacity,
                          ordinary_envelope=k('ordinary_finance'),ordinary_authorized=authorized,expansion_excluded=extra,
                          ordinary_envelope_embedded=k('b11_preexisting_demand_envelope'),unmet=max(0.,order-y))
                for n in histories:
                    wish=neutral-k('ordinary_finance')*min(.35,2.*k('prevailing_weakness'))+applied[n]
                    line.update({f'current_{n}':histories[n][-1],f'persistent_{n}':persistent[n],
                                 f'addition_{n}':applied[n],f'wanted_{n}':wish,
                                 f'frame_binding_{n}':k('ordinary_finance')>0 and abs(wish-k('ordinary_finance'))<=1e-9})
                series.append(line)
            result.extend(series)
            for n in histories:
                summary.append(dict(base=mode,policy=policy,variant=n,
                    positive_signal_years=sum(r[f'persistent_{n}']>0 for r in series),
                    positive_addition_years=sum(r[f'addition_{n}']>0 for r in series),
                    sum_addition=sum(r[f'addition_{n}'] for r in series),
                    frame_binding_years=sum(r[f'frame_binding_{n}'] for r in series)))
    write(a.out/'Static_Filter.csv',result)
    write(a.out/'Static_Summary.csv',summary)


if __name__=='__main__':
    main()
