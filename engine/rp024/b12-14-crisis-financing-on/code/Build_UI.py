"""Extend the fixed B12-12 offline comparison without external dependencies."""
import argparse
import base64
import csv
import gzip
import json
import re
from pathlib import Path
from Run_Financing import verified

EXTRA={
 'supplemental_interest':['追加分利払い','名目兆円'],
 'supplemental_stock':['累計追加発行','名目兆円'],
 'remaining_total_cap':['累計発行枠残','名目兆円'],
 'supplemental_cap':['当年利用可能な追加枠','名目兆円'],
 'funding_limit_work':['資金上限（施工）','実質施工単位'],
 'physical_limit':['物理上限（施工）','実質施工単位'],
 'ordinary_room_nominal':['通常財政の復旧余地','名目兆円'],
 'recovery_stalled':['復旧停止旗','0/1'],
}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('fixed','out'):
        p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args()
    html=verified(a.fixed,'Comparison_Standalone.html').decode()
    data_pat=r'(<script id="offline-data" type="application/octet-stream">)([^<]+)(</script>)'
    payload=json.loads(gzip.decompress(base64.b64decode(re.search(data_pat,html)[2])))
    field_pat=r'const fields=(\{[^\n]+\});'
    fields=json.loads(re.search(field_pat,html)[1])
    assert len(fields)==28
    all_fields={**fields,**EXTRA}
    for route in payload['series'].values():
        for rows in route.values():
            for row in rows:
                row.extend([None]*len(EXTRA))
    for name,mode in [('Annual_ON.csv','B1214_ON'),('Annual_OFF.csv','B1212')]:
        for route in payload['series'].values():
            route[mode]=[]
        with (a.out/name).open() as f:
            for r in csv.DictReader(f):
                route=r['condition']+'_'+r['path']
                row=[r['condition'],r['path'],r['risk_case'],r['policy'],int(r['year']),r['converged']=='True']
                row.extend(float(r[n]) if r.get(n) not in (None,'','N/A') else None for n in all_fields)
                payload['series'][route][mode].append(row)
        assert all(len(r[mode])==360 for r in payload['series'].values())
    with (a.out/'Loss_and_Recovery_Summary.csv').open() as f:
        additions=list(csv.DictReader(f))
    payload['summaries']=[r for r in payload['summaries'] if r['mode']!='B1212']+additions
    packed=base64.b64encode(gzip.compress(json.dumps(payload,ensure_ascii=False,separators=(',',':'),
                                                     allow_nan=False).encode(),mtime=0)).decode()
    html=re.sub(data_pat,lambda m:m[1]+packed+m[3],html,count=1)
    html=re.sub(field_pat,lambda _:'const fields='+json.dumps(all_fields,ensure_ascii=False,separators=(',',':'))+';',html,count=1)
    html=html.replace('B12-12 政策比較（単体版）','B12-14 有限危機資金調達（単体版）').replace('RP-024 B12-12 ·','RP-024 B12-14 ·')
    html=html.replace('<option value="B1212" selected>B12-12 更新優先・政策準拠</option><option value="B1212_FINITE">B12-12 有限追加発行（未計算）</option>',
        '<option value="B1214_ON" selected>B12-14 有限危機資金調達 ON（診断）</option><option value="B1212">B12-12 政策準拠 OFF（固定対照）</option>',1)
    html=html.replace('<option value="level">絶対水準</option>','<option value="level">絶対水準</option><option value="b1212">政策準拠OFFとの差</option>',1)
    html=html.replace('({b115:"B113_reallocation"', '({b1212:"B1212",b115:"B113_reallocation"',1)
    html=html.replace('B12-12有限追加発行は未計算です。','B12-14は有限追加発行の診断です。ON平時は発行・復旧ゼロの固定OFFから再利用しています。新版一律納入は未計算です。',1)
    anchor='  el("recovery-summary").textContent=matching.map(r=>'
    assert html.count(anchor)==1
    html=html.replace(anchor,anchor+'''
    (r.net_loss!==undefined ?
      r.policy+"　危機GDP 純損失 "+fmt(r.net_loss)+" ／ 損失年のみ "+fmt(r.loss_only)+" ／ 上振れ "+fmt(r.upside)+
      " ／ 共通SQ平時差 "+fmt(r.signed_sq_bg)+
      "\\n　復旧停止 "+(r.stall_onset ? r.stall_onset+"年〜":"なし")+" ／ 需要拘束 "+r.demand_bound_years+"年（平時 "+r.peacetime_demand_bound_years+"年）"+
      "\\n　累積追加発行 "+fmt(r.total_issue)+" ／ 累積追加利払い "+fmt(r.total_interest)+" ／ 2055残工事 "+fmt(r.backlog_real_trn_2055)+
      "\\n　回復年 物理 "+(r.physical_clear_year||"—")+" ／ GDP "+(r.gdp_recovery_year||"—")+
      " ／ 家計 "+(r.household_recovery_year||"—")+" ／ 財政 "+(r.fiscal_recovery_year||"—") :''',1)
    html=html.replace('+(r.fiscal_recovery_year||"—")).join','+(r.fiscal_recovery_year||"—"))).join',1)
    for prior,name,mime in [('Series_Summary.csv','Loss_and_Recovery_Summary.csv','text/csv'),
                            ('Provenance.csv','Source_Receipts.csv','text/csv'),('Report.md','Report.md','text/markdown')]:
        url=f'data:{mime};charset=utf-8;base64,'+base64.b64encode((a.out/name).read_bytes()).decode()
        html,n=re.subn(r'href="data:[^"]+" download="'+re.escape(prior)+'"',lambda _:f'href="{url}" download="{name}"',html,count=1)
        assert n==1
    assert 'B1214_ON" selected' in html and 'b1212:"B1212"' in html
    (a.out/'Comparison_Standalone.html').write_text(html)


if __name__=='__main__':
    main()
