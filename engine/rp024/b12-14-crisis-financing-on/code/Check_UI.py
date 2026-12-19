"""Offline Chromium validation of finite-financing additions at 390 CSS px."""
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
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--chromium',required=True)
    a=p.parse_args()
    source={}
    for mode,f in [('B1214_ON','Annual_ON.csv'),('B1212','Annual_OFF.csv')]:
        with (a.out/f).open() as stream:
            source[mode]={(r['condition']+'_'+r['path'],r['risk_case'],r['policy'],int(r['year'])):r for r in csv.DictReader(stream)}
    views=cells=0
    errors=[]
    requests=[]
    with TemporaryDirectory() as path,sync_playwright() as pw:
        isolated=Path(path)/'Comparison_Standalone.html'
        isolated.write_bytes((a.out/isolated.name).read_bytes())
        browser=pw.chromium.launch(executable_path=a.chromium,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        page.context.set_offline(True)
        page.on('request',lambda r:requests.append(r.url))
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.goto(isolated.as_uri())
        page.locator('#annual tbody tr').first.wait_for()
        assert page.input_value('#version')=='B1214_ON'
        assert page.locator('#metric option').count()==36
        page.uncheck('#own')
        page.uncheck('#common')
        routes=page.eval_on_selector_all('#route option','o=>o.map(x=>x.value)')
        risks=page.eval_on_selector_all('#risk option','o=>o.map(x=>x.value)')
        metrics=['real_gdp_trn','supplemental_issue','supplemental_interest','supplemental_stock',
                 'remaining_total_cap','supplemental_cap','recovery_stalled','funding_limit_work',
                 'physical_limit','ordinary_room_nominal','backlog_real_trn']
        for mode in source:
            page.select_option('#version',mode)
            for route in routes:
                page.select_option('#route',route)
                for risk in risks:
                    page.select_option('#risk',risk)
                    for metric in metrics:
                        page.select_option('#metric',metric)
                        values=page.eval_on_selector_all('#annual tbody tr',"""rows=>rows.map(row=>
                            [...row.querySelectorAll('td')].map(cell=>cell.dataset.value??null))""")
                        assert len(values)==30 and all(len(r)==3 for r in values)
                        for y,row in enumerate(values,2026):
                            for pol,value in zip(('SQ','F','N3'),row):
                                want=source[mode][route,risk,pol,y][metric]
                                assert (value is None and not want) or (
                                    value is not None and math.isclose(float(value),float(want),rel_tol=1e-12)),(
                                    mode,route,risk,y,pol,metric,value,want)
                                cells+=1
                        assert page.evaluate('innerWidth===390 && document.documentElement.scrollWidth===390')
                        views+=1
                    summary=page.inner_text('#recovery-summary')
                    assert all(s in summary for s in ('純損失','損失年のみ','上振れ','復旧停止','需要拘束','累積追加利払い'))
        page.select_option('#version','B1214_ON')
        page.select_option('#route','C_NEGATIVE_M05')
        page.select_option('#risk','COMPOUND')
        page.select_option('#metric','supplemental_issue')
        chart=lambda:page.eval_on_selector('#chart','c=>c.toDataURL()')
        level=chart()
        page.select_option('#basis','b1212')
        page.check('#cumulative')
        assert chart()!=level
        value=float(page.locator('#annual tbody tr').last.locator('td').nth(1).get_attribute('data-value'))
        expected=math.fsum(float(source['B1214_ON']['C_NEGATIVE_M05','COMPOUND','F',y]['supplemental_issue']) for y in range(2026,2056))
        assert math.isclose(value,expected,abs_tol=1e-8)
        export=list(csv.DictReader(io.StringIO(unquote(page.get_attribute('#csv','href').split(',',1)[1]))))
        assert len(export)==90 and all(float(r['supplemental_issue'])==
            float(source['B1214_ON']['C_NEGATIVE_M05','COMPOUND',r['policy'],int(r['year'])]['supplemental_issue']) for r in export)
        assert requests==[isolated.as_uri()] and not errors,(requests,errors)
        ver=browser.version
        browser.close()
    (a.out/'UI_Verification.json').write_text(json.dumps(dict(browser=ver,viewport_css=390,offline=True,
        views=views,table_cells=cells,export_cells=90,errors=0,external_requests=0),indent=2)+'\n')


if __name__=='__main__':
    main()
