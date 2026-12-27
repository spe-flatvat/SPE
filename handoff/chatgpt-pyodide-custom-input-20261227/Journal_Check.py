"""Compare ledgers by economic keys and inspect display-only numeric containers."""
import ast
from collections import defaultdict
import csv
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

JOURNALS = {
    'Government_Bond_Entries.csv':('year sector instrument side'.split(), ['delta']),
    'ROW_Capacity_Transactions.csv':('year stage payer payee item vintage source'.split(),
                                      ['accrued','cash','noncash'])
}


def rows(path):
    with path.open(newline='') as file:
        return list(csv.DictReader(file))


def check(root):
    summary={}
    with (root/'Keyed_Journals.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['file','economic_key','column','native_rows','browser_rows','native_sum','browser_sum','browser_minus_native'])
        for filename,(keys,values) in JOURNALS.items():
            maps=[]
            for side in ('native','browser'):
                groups=defaultdict(list)
                for r in rows(root/side/filename):
                    groups[tuple(r[key] for key in keys)].append(tuple(Decimal(r[col] or '0') for col in values))
                maps.append(groups)
            a,b=maps
            max_delta=max_unpaired=Decimal(0)
            for key in sorted(a.keys()|b.keys()):
                left,right=a.get(key,[]),b.get(key,[])
                for i,col in enumerate(values):
                    x=sum((line[i] for line in left),Decimal(0))
                    y=sum((line[i] for line in right),Decimal(0))
                    delta=y-x
                    max_delta=max(max_delta,abs(delta))
                    if not left or not right:
                        max_unpaired=max(max_unpaired,abs(delta))
                    writer.writerow([filename,json.dumps(dict(zip(keys,key,strict=True)),ensure_ascii=False),
                                     col,len(left),len(right),x,y,delta])
            summary[filename]=dict(native_keys=len(a),browser_keys=len(b),only_native=len(a.keys()-b.keys()),
                                   only_browser=len(b.keys()-a.keys()),max_keyed_abs=str(max_delta),
                                   max_unpaired_key_abs=str(max_unpaired))
    return summary


def literal(value):
    return ast.literal_eval(re.sub(r'np\.float64\(([-+0-9.eE]+)\)',r'\1',value))


def leaves(a,b):
    if isinstance(a,dict) and isinstance(b,dict):
        if a.keys()!=b.keys():
            raise ValueError('different keys')
        for key in a:
            yield from leaves(a[key],b[key])
    elif isinstance(a,list) and isinstance(b,list):
        for x,y in zip(a,b,strict=True):
            yield from leaves(x,y)
    else:
        yield a,b


def diagnostics(root):
    columns={('SS_Trial_2040_2054.csv','gdp_nominal'),('Debt_Solver_2041.csv','guess'),
             ('Debt_Solver_2041.csv','target'),('Capacity_Choice.csv','bank_screen'),
             ('Equilibrium_Probe_2041.csv','map_delta')}
    scales=defaultdict(lambda:[0,0,Decimal(0)])
    original=root/'Cell_Differences.csv'
    parts=[original] if original.is_file() else sorted(root.glob('Cell_Differences_*.csv'))
    for r in (row for part in parts for row in rows(part)):
        key=r['file'],r['column']
        if key not in columns or r['classification']!='text':
            continue
        scale=scales[key]
        scale[0]+=1
        for a,b in leaves(literal(r['native']),literal(r['browser'])):
            if type(a) in (int,float) and type(b) in (int,float):
                scale[2]=max(scale[2],abs(Decimal(str(a))-Decimal(str(b))))
            else:
                scale[1]+=a!=b
    with (root/'Serialized_Diagnostics.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['file','column','different_serialized_cells','categorical_leaf_differences','max_numeric_abs'])
        for key,result in sorted(scales.items()):
            writer.writerow([*key,*result])


def split_large(root):
    original=root/'Cell_Differences.csv'
    if not original.exists() or original.stat().st_size < 1800000:
        return
    import io
    count=0
    with original.open(newline='') as stream:
        reader=csv.reader(stream)
        fields=next(reader)
        f=None
        try:
            for r in reader:
                buf=io.StringIO(newline='')
                csv.writer(buf).writerow(r)
                line=buf.getvalue()
                if f is None or f.tell()+len(line.encode())>1800000:
                    if f is not None:f.close()
                    count+=1
                    f=(root/f'Cell_Differences_{count:02}.csv').open('w',newline='')
                    csv.writer(f).writerow(fields)
                f.write(line)
        finally:
            if f is not None:f.close()
    original.unlink()


if __name__=='__main__':
    root=Path(sys.argv[1])
    result=check(root)
    diagnostics(root)
    (root/'Keyed_Journal_Summary.json').write_text(json.dumps(result,indent=2)+'\n')
    split_large(root)
