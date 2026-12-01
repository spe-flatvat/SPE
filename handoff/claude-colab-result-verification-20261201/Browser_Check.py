"""Real-Chrome check of spe_comparison_report.html (Playwright, /usr/bin/google-chrome). Usage: python3 -I Browser_Check.py HTML_PATH CUM_CSV KEY_CSV OUT_DIR"""
import asyncio,sys,json,csv,os
from playwright.async_api import async_playwright
HTML,CUM,KEY,OUT=sys.argv[1:5]
C=list(csv.DictReader(open(CUM,encoding='utf-8')));K=list(csv.DictReader(open(KEY,encoding='utf-8')))
f2=lambda s:f'{float(s):.2f}'
async def main():
    res={'states':{}}
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for name,vp in (('desktop',{'width':1280,'height':900}),('mobile',{'width':390,'height':844})):
            pg=await b.new_page(viewport=vp);errs=[];reqs=[]
            pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
            pg.on('request',lambda r:reqs.append(r.url) if not r.url.startswith(('file:','data:')) else None)
            await pg.goto('file://'+HTML);await pg.wait_for_timeout(400)
            opts_c=await pg.eval_on_selector_all('#condSelect option','e=>e.map(x=>x.value)');opts_s=await pg.eval_on_selector_all('#scopeSelect option','e=>e.map(x=>x.value)')
            bad=0;n=0
            for cond in opts_c:
                for sc in opts_s:
                    await pg.select_option('#condSelect',cond);await pg.select_option('#scopeSelect',sc)
                    cr=await pg.eval_on_selector_all('#cumTable tbody tr','e=>e.map(r=>[...r.cells].map(c=>c.textContent))')
                    kr=await pg.eval_on_selector_all('#kyTable tbody tr','e=>e.map(r=>[...r.cells].map(c=>c.textContent))')
                    ec=[[r['condition'],r['scope'],r['policy'],r['years'],f2(r['sum_real_gdp_trn']),f2(r['sum_delta_vs_SQ_real_gdp_trn']),f2(r['sum_pb']),f2(r['sum_delta_vs_SQ_pb']),f2(r['last_conditional_debt'])] for r in C if cond in('ALL',r['condition']) and sc in('ALL',r['scope'])]
                    ek=[[r['condition'],r['scope'],r['year'],r['policy'],f2(r['real_gdp_trn']),f2(r['pb']),f2(r['conditional_debt'])] for r in K if cond in('ALL',r['condition']) and sc in('ALL',r['scope'])]
                    n+=len(ec)+len(ek)
                    # compare as sets (order) with 0.011 tolerance on rounding of 2dp strings
                    def close(a,b):
                        return len(a)==len(b) and all(len(x)==len(y) and all(u==v or (u.replace('.','',1).replace('-','').isdigit() and abs(float(u)-float(v))<=0.0101) for u,v in zip(x,y)) for x,y in zip(sorted(a),sorted(b)))
                    if not(close(cr,ec) and close(kr,ek)): bad+=1
            res['states'][name]={'condition_options':opts_c,'scope_options':opts_s,'rows_checked':n,'bad_states':bad,'combos':len(opts_c)*len(opts_s)}
            res[name]={'errors':errs,'external_requests':reqs,'scrollW':await pg.evaluate('document.documentElement.scrollWidth'),'clientW':await pg.evaluate('document.documentElement.clientWidth')}
            await pg.select_option('#condSelect','ALL');await pg.select_option('#scopeSelect','ALL')
            res[name]['default_rows']=[await pg.eval_on_selector_all('#cumTable tbody tr','e=>e.length'),await pg.eval_on_selector_all('#kyTable tbody tr','e=>e.length')]
            await pg.select_option('#condSelect','C');await pg.select_option('#scopeSelect','GENERAL_GOVERNMENT')
            await pg.screenshot(path=os.path.join(OUT,f'Evidence_Browser_{name}.png'))
            await pg.close()
        await b.close()
    json.dump(res,open(os.path.join(OUT,'Browser_Check_Results.json'),'w'),ensure_ascii=False,indent=1);print(json.dumps(res,ensure_ascii=False,indent=1))
asyncio.run(main())
