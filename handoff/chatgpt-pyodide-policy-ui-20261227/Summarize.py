"""Verify the three UI-driven experiment receipts and summarize their differences."""
import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path

CASES = {'K_BG_F': ('F','BACKGROUND',164),
         'K_BG_N3': ('N3','BACKGROUND',156),
         'K_TW_SQ': ('SQ','TAIWAN',205)}


def table(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, records):
    if not records:
        return
    with path.open('w',newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def summarize(root):
    checked, measured, vector = [], [], []
    catalog = json.loads((root/'cases.json').read_text())
    for case,(policy,risk,native_seconds) in CASES.items():
        target = root/'results'/case
        receipt = target/'Browser_Measurement.json'
        if not receipt.exists():
            continue
        m=json.loads(receipt.read_text())
        assert m['caseId']==case and m['engine']==catalog['engine']
        assert m['launch']==json.loads((root/'specs'/f'{case}.json').read_text())
        assert m['launch']['env']['SPE_NATIVE_TAX_POLICY']==policy
        volume=[]
        history=[]
        for transport in ('native','browser'):
            raw=target/transport
            annual=table(raw/'Kernel_ON_Annual.csv')
            v=table(raw/'Volume_Measure_Annual.csv')
            trials=table(raw/'Iterations.csv')
            event=table(raw/'Risk_Events.csv')
            assert [int(r['year']) for r in annual]==list(range(2026,2056))
            assert [int(r['year']) for r in v]==list(range(2027,2056))
            assert sorted({int(r['year']) for r in trials})==list(range(2027,2056))
            assert {r['case'] for r in event}=={risk}
            volume.append(v)
            history.append([(r['year'],r['iteration'],r['branch']) for r in trials])
        assert m['result']['complete'] and m['result']['returncode']==0 and 'Committed 30 years' in m['result']['execution']
        assert history[0]==history[1]
        files=table(target/'File_Comparison.csv')
        cols=table(target/'Column_Differences.csv')
        diffs=table(target/'Cell_Differences.csv')
        categoricals=0
        vector_delta=Decimal(0)
        for row in diffs:
            if row['classification']!='text':
                continue
            if row['column']!='residual_vector':
                categoricals+=1
                continue
            x,y=[json.loads(row[k],parse_float=Decimal,parse_constant=Decimal) for k in ('native','browser')]
            assert len(x)==len(y)
            for i,(a,b) in enumerate(zip(x,y),1):
                if a==b:
                    continue
                delta=b-a
                vector_delta=max(vector_delta,abs(delta))
                vector.append(dict(case=case,file=row['file'],data_row=row['data_row'],element=i,
                                   native=a,browser=b,delta=delta))
        amount=max([vector_delta,*[Decimal(row['max_abs']) for row in cols]])
        gdps=[Decimal(r['real_gdp_constant_price']) for r in (volume[0][-1], volume[1][-1])]
        max_gdp=max(abs(Decimal(b['real_gdp_constant_price'])-Decimal(a['real_gdp_constant_price']))
                    for a,b in zip(*volume,strict=True))
        checked.append(dict(case=case,policy=policy,risk=risk,committed_years=30,trial_rows=len(history[0]),
            raw_files=len(files),byte_matches=sum(r['browser_matches_native']=='True' for r in files),
            native_matches_fixed=sum(r['native_matches_fixed']=='True' for r in files),columns=len(cols),
            missing_cells=sum(int(r['missing_cells']) for r in cols),categorical_differences=categoricals,
            max_scalar_or_vector_abs=amount,max_annual_real_GDP_abs=max_gdp,native_2055_real_GDP=gdps[0],browser_2055_real_GDP=gdps[1]))
        sizes={'runtime':0,'inputs':0,'ui':0}
        for r in m['requests']:
            path=r.get('path','')
            if ('/inputs/' in path or '/specs/' in path or
                    path.endswith(('/inputs.json','/cases.json'))):
                category='inputs'
            elif '/runtime/' in path:
                category='runtime'
            else:
                category='ui'
            sizes[category]+=r.get('responseBodySize',0)
        phases=m['phases']
        measured.append(dict(case=case,native_seconds=native_seconds,chrome=m['browser'],
            python_bootstrap_ms=phases['bootstrap_ms'],packages_ms=phases['packages_ms'],
            initial_input_registration_ms=phases['model_upload_ms'],browser_computation_ms=phases['computation_ms'],
            browser_total_ms=m['page_total_ms'],runtime_body_bytes=sizes['runtime'],
            input_body_bytes=sizes['inputs'],ui_body_bytes=sizes['ui'],wasm_heap_bytes=m['memory']['after_computation'],
            page_js_heap_bytes=m['page_heap']['usedSize']))
    write(root/'Verification.csv',checked)
    write(root/'Performance.csv',measured)
    write(root/'Residual_Vector_Differences.csv',vector)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    summarize(parser.parse_args().root)
