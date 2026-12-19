"""Extend the fixed offline B11-5 page with integrated B12-12 data."""
import argparse
from base64 import b64encode,b64decode
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('fixed','out'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    path=a.fixed/'Comparison_Standalone.html'
    manifest={r['path']:r for r in csv.DictReader((a.fixed/'Manifest.csv').open())}
    raw=path.read_bytes()
    assert len(raw)==int(manifest[path.name]['bytes']) and hashlib.sha256(raw).hexdigest()==manifest[path.name]['sha256']
    html=raw.decode()
    data_pat=r'(<script id="offline-data" type="application/octet-stream">)([^<]+)(</script>)'
    data=json.loads(gzip.decompress(b64decode(re.search(data_pat,html)[2])))
    fields=json.loads(re.search(r'const fields=(\{[^\n]+\});',html)[1])
    assert len(fields)==28
    with (a.out/'Annual.csv').open() as f:
        for r in csv.DictReader(f):
            route=r['condition']+'_'+r['path']
            data[route].setdefault('B1212',[]).append([r['condition'],r['path'],r['risk_case'],r['policy'],
                int(r['year']),r['converged']=='True',*[float(r[n]) if r.get(n) not in ('',None,'N/A') else None for n in fields]])
    assert all(len(route['B1212'])==360 for route in data.values())
    html=html.replace('<select id="version">','<select id="version"><option value="B1212" selected>B12-12 更新優先・政策準拠</option><option value="B1212_FINITE">B12-12 有限追加発行（未計算）</option>',1)
    html=html.replace('<option value="level">絶対水準</option>','<option value="level">絶対水準</option><option value="b115">B11-5 更新優先との差</option>',1)
    html=html.replace('({uniform:"B113_uniform",b10:"B10",b9:"B9"})','({b115:"B113_reallocation",uniform:"B113_uniform",b10:"B10",b9:"B9"})')
    html=html.replace('RP-024 B11-5 ·','RP-024 B12-12 ·').replace('B11-5 納入方式比較（単体版）','B12-12 政策比較（単体版）')
    html=html.replace('<section><h2>計算の範囲</h2>','<section><h2>計算の範囲</h2><p>B12-12は更新優先・政策準拠36系列です。B11-5更新優先が直接対照です。B11-5一律納入とB9・B10は固定参考で、B10有限追加発行は固定診断です。B12-12有限追加発行は未計算です。</p>',1)
    with (a.out/'Series_Summary.csv').open() as f:
        additions=list(csv.DictReader(f))
    sm_pat=r'const summaries=(\[[^\n]+\]);'
    original_summary=json.loads(re.search(sm_pat,html)[1])
    html=re.sub(sm_pat,'const summaries=offline.summaries;',html,count=1)
    html=html.replace('const SPE=await new Response(', 'const offline=await new Response(',1)
    endpoint='.pipeThrough(new DecompressionStream("gzip"))).json();'
    assert html.count(endpoint)==1
    html=html.replace(endpoint,endpoint+'\nconst SPE=offline.series;',1)
    payload=json.dumps(dict(series=data,summaries=original_summary+additions),ensure_ascii=False,
                       separators=(',',':'),allow_nan=False).encode()
    packed=b64encode(gzip.compress(payload,mtime=0)).decode()
    html=re.sub(data_pat,lambda m:m[1]+packed+m[3],html,count=1)
    for name,mime in [('Series_Summary.csv','text/csv'),('Provenance.csv','text/csv'),('Report.md','text/markdown')]:
        url=f'data:{mime};charset=utf-8;base64,'+b64encode((a.out/name).read_bytes()).decode()
        pattern=r'href="data:[^"]+" download="'+re.escape(name)+'"'
        html,n=re.subn(pattern,lambda _:f'href="{url}" download="{name}"',html,count=1)
        assert n==1
    (a.out/'Comparison_Standalone.html').write_text(html)


if __name__=='__main__':
    main()
