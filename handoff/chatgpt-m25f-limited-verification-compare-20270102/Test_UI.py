"""Check the local-file publication through a temporary local HTTP server."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import sys
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
def read(name,prefix):
    return json.loads((root/'ui'/name).read_text().removeprefix(prefix).strip().removesuffix(';'))
formal=read('formal.js','const FORMAL = ')
candidate=read('candidate.js','const CANDIDATE = ')
by=[{(r['risk'],r['growth'],r['policy'],r['year']):r for r in d['rows']} for d in (formal,candidate)]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/ui/'
def expect_value(text, number):
    if number is None:
        assert text=='N/A',text
    else:
        assert abs(float(text.replace(',',''))-number)<=0.000500001,(text,number)
try:
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=sys.argv[1],args=['--no-sandbox','--disable-dev-shm-usage'])
        for width in (390,1280):
            page=browser.new_page(viewport={'width':width,'height':900})
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.on('console',lambda message:errors.append(message.text) if message.type=='error' else None)
            page.goto(url, timeout=12000)
            assert page.locator('#metric1').input_value()=='real_gdp'
            assert page.locator('#metric2').input_value()=='household_income_real'
            for risk in ('NONE_PZ','COMPOUND'):
                page.eval_on_selector("#risk","(e,v)=>{e.value=v;e.dispatchEvent(new Event('change'));}",risk)
                for growth in (0,-.005):
                    page.eval_on_selector("#growth","(e,v)=>{e.value=v;e.dispatchEvent(new Event('change'));}",str(growth))
                    for edition in ('v70','v75','delta'):
                        page.eval_on_selector("#edition","(e,v)=>{e.value=v;e.dispatchEvent(new Event('change'));}",edition)
                        assert page.locator('#annual tbody tr').count()==29
                        assert page.evaluate('document.documentElement.scrollWidth')<=width
                        if width==390:
                            assert page.locator('#annual').evaluate('t=>t.parentElement.scrollWidth > t.parentElement.clientWidth')
                        def value(policy, y, key):
                            f,c=[d.get((risk,growth,policy,y),{}).get(key) for d in by]
                            return f if edition=='v70' else c if edition=='v75' else c-f if f is not None and c is not None else None
                        totals=page.locator('#totals tbody').evaluate("e=>[...e.rows].map(r=>[...r.cells].map(c=>c.textContent))")
                        annual=page.locator('#annual tbody').evaluate("e=>[...e.rows].map(r=>[...r.cells].map(c=>c.textContent))")
                        for p,policy in enumerate(('SQ','F','N3')):
                            for col,key in enumerate(('real_gdp','household_income_real','government_debt'),1):
                                expect_value(totals[p][col],value(policy,2055,key))
                            for col,key in enumerate(('real_gdp','household_income_real'),4):
                                a=[value(policy,y,key) for y in range(2027,2056)]
                                baseline=[value('SQ',y,key) for y in range(2027,2056)]
                                if policy=='SQ' and a[-1] is not None:
                                    assert totals[p][col]=='基準'
                                else:
                                    expected=None if None in a+baseline else sum(x-y for x,y in zip(a,baseline))
                                    expect_value(totals[p][col],expected)
                                for i,y in enumerate(range(2027,2056)):
                                    expect_value(annual[i][1+3*(col-4)+p],value(policy,y,key))
                        assert page.evaluate("""() => {
                          for (const id of ["metric1","metric2"]) {
                            const e=document.getElementById(id);
                            const options=[...e.options];
                            if (options.length!==19) return false;
                            for (const {value} of options) {
                              e.value=value;
                              e.dispatchEvent(new Event("change"));
                              if(document.querySelectorAll("#annual tbody tr").length!==29) return false;
                            }
                          }
                          return true;
                        }""")
                        for href in page.locator('#sources a').evaluate_all('a=>a.map(x=>x.getAttribute("href"))'):
                            assert href.startswith('https://github.com/spe-flatvat/SPE/blob/') or href=='../Verification.md'
                        page.eval_on_selector("#metric1","e=>{e.value='real_gdp';e.dispatchEvent(new Event('change'));}")
                        page.eval_on_selector("#metric2","e=>{e.value='household_income_real';e.dispatchEvent(new Event('change'));}")
            assert not errors,errors
            print(f'PASS Chromium {width}px: conditions, 19 selectors, 29 years, annual and 2055 values, cumulative differences, horizontal scroll, links, console')
            page.close()
        browser.close()
finally:
    server.shutdown()
