"""Extract comparison-only rows from the four verified browser receipts."""
import csv
import hashlib
import json
from pathlib import Path
import sys

ENGINE='2aa1e96575d3ddc7dc542f056c4dfae9fd1df028'


def csv_rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def generate(sq, kit):
    cases={}
    for tag in ('K_BG_SQ','K_BG_F','K_BG_N3','K_TW_SQ'):
        root=sq if tag=='K_BG_SQ' else kit
        directory='browser' if tag=='K_BG_SQ' else f'results/{tag}/browser'
        manifest={r['path']:r for r in csv_rows(root/'Manifest.csv')}
        raw=[]
        for name in ('Kernel_ON_Annual.csv','Volume_Measure_Annual.csv'):
            relative=f'{directory}/{name}'
            path=root/relative
            data=path.read_bytes()
            assert len(data)==int(manifest[relative]['bytes'])
            assert hashlib.sha256(data).hexdigest()==manifest[relative]['sha256']
            raw.append(csv_rows(path))
        annual, volume=raw
        assert [int(r['year']) for r in annual]==list(range(2026,2056))
        volumes={r['year']:r for r in volume}
        cases[tag]={'source':'a962adaa63acd607fbfbded6cfc452240796da2d' if tag=='K_BG_SQ'
                              else 'bc26025c94cb5f920be7035ea8039e733aac231f',
                    'rows':[dict(year=int(r['year']),
                                  real=volumes.get(r['year'],{}).get('real_gdp_constant_price',r['real_gdp']),
                                  nominal=volumes.get(r['year'],{}).get('gdp_nominal',r['gdp_nominal']),
                                  disposable=r['HH_disposable'],debt=r['gg_debt']) for r in annual]}
    return dict(engine=ENGINE,cases=cases)


if __name__=='__main__':
    print(json.dumps(generate(*(Path(p) for p in sys.argv[1:])),separators=(',',':')))
