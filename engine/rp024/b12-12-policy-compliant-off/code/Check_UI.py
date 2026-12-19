"""Exercise the delivered standalone HTML in offline Chromium at 390 CSS px."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from playwright.sync_api import sync_playwright


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--chromium',required=True)
    a=p.parse_args()
    with (a.out/'Annual.csv').open() as stream:
        reference={(r['condition']+'_'+r['path'],r['risk_case'],r['policy'],int(r['year'])):r
                   for r in csv.DictReader(stream)}
    failures=[]
    requests=[]
    views=cells=0
    with TemporaryDirectory() as d,sync_playwright() as pw:
        html=Path(d)/'Comparison_Standalone.html'
        html.write_bytes((a.out/html.name).read_bytes())
        browser=pw.chromium.launch(executable_path=a.chromium,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        page.context.set_offline(True)
        page.on('request',lambda r:requests.append(r.url))
        page.on('pageerror',lambda e:failures.append(str(e)))
        page.on('console',lambda m:failures.append(m.text) if m.type=='error' else None)
        page.goto(html.as_uri())
        page.locator('#annual tbody tr').first.wait_for()
        assert page.input_value('#version')=='B1212'
        page.uncheck('#own')
        page.uncheck('#common')
        routes=page.eval_on_selector_all('#route option','els=>els.map(x=>x.value)')
        risks=page.eval_on_selector_all('#risk option','els=>els.map(x=>x.value)')
        metrics=page.eval_on_selector_all('#metric option','els=>els.map(x=>x.value)')
        assert len(routes)==3 and len(risks)==4 and len(metrics)==28
        for route in routes:
            page.select_option('#route',route)
            for risk in risks:
                page.select_option('#risk',risk)
                for metric in metrics:
                    page.select_option('#metric',metric)
                    rows=page.eval_on_selector_all('#annual tbody tr',"""elements=>elements.map(row=>
                        [...row.querySelectorAll('td')].map(cell=>cell.dataset.value??null))""")
                    assert len(rows)==30 and all(len(row)==3 for row in rows)
                    for year,row in enumerate(rows,2026):
                        for policy,value in zip(('SQ','F','N3'),row):
                            expected=reference[route,risk,policy,year].get(metric)
                            assert ((value is None and expected in (None,'','N/A')) or
                                    (value is not None and math.isclose(float(value),float(expected),rel_tol=1e-12))),(
                                    route,risk,policy,year,metric,value,expected)
                            cells+=1
                    assert page.evaluate('innerWidth===390 && document.documentElement.scrollWidth===390')
                    views+=1
        page.select_option('#route','A_NEGATIVE_M05')
        page.select_option('#risk','COMPOUND')
        page.select_option('#metric','real_gdp_trn')
        chart=lambda:page.eval_on_selector('#chart','c=>c.toDataURL()')
        absolute=chart()
        page.select_option('#basis','own')
        individual=chart()
        page.check('#cumulative')
        cumulative=chart()
        assert len({absolute,individual,cumulative})==3
        total=math.fsum(float(reference['A_NEGATIVE_M05','COMPOUND','N3',y]['real_gdp_trn'])-
                    float(reference['A_NEGATIVE_M05','BACKGROUND','N3',y]['real_gdp_trn']) for y in range(2026,2056))
        assert math.isclose(float(page.locator('#annual tbody tr').last.locator('td').last.get_attribute('data-value')),total,abs_tol=1e-8)
        for basis in ('b115','uniform','b10','b9','sq'):
            page.select_option('#basis',basis)
            assert page.locator('#annual tbody tr').count()==30
        exported=list(csv.DictReader(io.StringIO(unquote(page.get_attribute('#csv','href').split(',',1)[1]))))
        assert len(exported)==90
        for row in exported:
            key='A_NEGATIVE_M05','COMPOUND',row['policy'],int(row['year'])
            assert float(row['real_gdp_trn'])==float(reference[key]['real_gdp_trn'])
        versions=page.eval_on_selector_all('#version option','els=>els.map(x=>x.value)')
        for version in versions:
            page.select_option('#version',version)
            page.select_option('#basis','level')
            assert page.evaluate('innerWidth===390 && document.documentElement.scrollWidth===390')
        page.select_option('#version','B1212_FINITE')
        assert '未計算' in page.inner_text('#status')
        assert not failures,failures
        assert requests==[html.as_uri()],requests
        ver=browser.version
        browser.close()
    (a.out/'UI_Verification.json').write_text(json.dumps(dict(browser=ver,viewport=390,offline=True,views=views,
        csv_numeric_cells=cells,export_rows=len(exported),versions=versions,external_requests=0,errors=0,
        tested_axes=['version','route','risk','metric','basis','cumulative','CSV export']),ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    main()
