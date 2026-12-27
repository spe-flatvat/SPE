"""Compare full emitted CSVs and the same-case, same-engine standards."""
import csv
from decimal import Decimal
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, records, fields=None):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fields or list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def identity(path):
    if not path.is_file():
        return '', ''
    with path.open('rb') as stream:
        return path.stat().st_size,hashlib.file_digest(stream,'sha256').hexdigest()


def analyze(root,kit):
    loader=importlib.util.spec_from_file_location('prior_compare',kit/'Compare.py')
    compare=importlib.util.module_from_spec(loader)
    loader.loader.exec_module(compare)
    standards=json.loads((root/'Standards.json').read_text())
    summaries=[]
    for experiment in json.loads((root/'Experiments.json').read_text()):
        tag=experiment['name']
        target=root/'results'/tag
        if not (target/'Measurement.json').exists():
            continue
        native=target/'native'
        browser=target/'browser'
        measurement=json.loads((target/'Measurement.json').read_text())
        assert measurement['caseId']==experiment['base'] and measurement['engine']==standards['engine']
        assert measurement['overrides']==experiment['overrides'] and measurement['altered']
        base=json.loads((kit/'specs'/f"{experiment['base']}.json").read_text())
        base['env'].update(experiment['overrides'])
        assert measurement['launch']==base
        files=sorted({p.name for location in (native,browser) for p in location.glob('*.csv')})
        receipts,columns=[],[]
        with (target/'Cell_Differences.csv').open('w',newline='') as stream:
            writer=csv.writer(stream)
            writer.writerow(['file','data_row','column','classification','native','browser','browser_minus_native'])
            for name in files:
                a,b=native/name,browser/name
                a_id,b_id=identity(a),identity(b)
                ra=rb=''
                if a.is_file() and b.is_file():
                    ra,rb,comparison=compare.compare_csv(a,b,writer)
                    for col,values in comparison.items():
                        columns.append(dict(zip(
                            ['file','column','native_has_column','browser_has_column','missing_cells','text_mismatch',
                             'numeric_text_differences','numeric_equal','max_abs','max_rel','max_abs_row','native_value','browser_value'],
                            [name,col,*values],strict=True)))
                receipts.append(dict(file=name,native_bytes=a_id[0],native_sha256=a_id[1],
                                     browser_bytes=b_id[0],browser_sha256=b_id[1],native_rows=ra,browser_rows=rb,
                                     exact=a_id==b_id))
        write(target/'File_Comparison.csv',receipts)
        write(target/'Column_Differences.csv',columns)
        vector_delta=Decimal(0)
        vectors=[]
        categories=0
        for row in rows(target/'Cell_Differences.csv'):
            if row['classification']!='text':
                continue
            if row['column']!='residual_vector':
                categories+=1
                continue
            left,right=[json.loads(row[k],parse_float=Decimal,parse_constant=Decimal) for k in ('native','browser')]
            assert len(left)==len(right)
            for i,(a,b) in enumerate(zip(left,right),1):
                if a==b:continue
                vector_delta=max(vector_delta,abs(b-a))
                vectors.append(dict(file=row['file'],data_row=row['data_row'],index=i,native=a,browser=b,delta=b-a))
        write(target/'Residual_Vector_Differences.csv',vectors,['file','data_row','index','native','browser','delta'])
        a_history=rows(native/'Iterations.csv')
        b_history=rows(browser/'Iterations.csv')
        def shape(values):
            return [(r['year'],r['iteration'],r['branch']) for r in values]
        reference={r['year']:r for r in standards['cases'][experiment['base']]['rows']}
        b_rows=measurement['result']['rows']
        assert [r['year'] for r in b_rows]==list(range(2026,2056))
        deltas=[]
        for r in b_rows:
            y=r['year']
            for name in ('real','nominal','disposable','debt'):
                before,after=reference[y][name],r[name]
                if not before or not after:continue
                deltas.append(dict(year=y,metric=name,standard=before,experiment=after,
                                   delta=Decimal(after)-Decimal(before)))
        write(target/'Standard_Differences.csv',deltas)
        request_bytes=sum(r.get('responseBodySize',0) for r in measurement['requests'])
        assert measurement['result']['complete'] and measurement['result']['returncode']==0
        summaries.append(dict(experiment=tag,base=experiment['base'],years=len(b_rows),
             trial_rows_native=len(a_history),trial_rows_browser=len(b_history),trial_keys_match=shape(a_history)==shape(b_history),
             raw_files=len(files),exact_files=sum(v['exact'] for v in receipts),
             file_missing=sum(not v['native_sha256'] or not v['browser_sha256'] for v in receipts),
             row_count_diff=sum(v['native_rows']!=v['browser_rows'] for v in receipts),
             columns=len(columns),column_missing=sum(not v['native_has_column'] or not v['browser_has_column'] for v in columns),
             positional_missing_cells=sum(v['missing_cells'] for v in columns),positional_text_differences_excluding_residual_vectors=categories,
             max_positional_abs=max(vector_delta,*(v['max_abs'] for v in columns)),
             standard_2055_real=reference[2055]['real'],experiment_2055_real=b_rows[-1]['real'],
             delta_2055_real=Decimal(b_rows[-1]['real'])-Decimal(reference[2055]['real']),
             browser_computation_seconds=measurement['phases']['computation_ms']/1000,
             browser_total_seconds=measurement['page_total_ms']/1000,
             transferred_body_bytes=request_bytes,wasm_heap_bytes=measurement['memory']['after_computation'],
             page_js_heap_bytes=measurement['page_heap']['usedSize']))
    if summaries:
        write(root/'Verification.csv',summaries)


if __name__=='__main__':
    analyze(*(Path(x).resolve() for x in sys.argv[1:]))
