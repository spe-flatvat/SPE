import asyncio,json
from playwright.async_api import async_playwright
URL='file:///tmp/cg/handoff/common-visual-report-20261129/SPE_F_SQ_N3_Visual_Report_DRAFT_20261129.html'
async def main():
    res={}
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for name,vp in (('desktop',{'width':1280,'height':900}),('mobile',{'width':390,'height':844})):
            pg=await b.new_page(viewport=vp); errs=[]; reqs=[]
            pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
            pg.on('request',lambda r:reqs.append(r.url) if not r.url.startswith(('file:','data:')) else None)
            await pg.goto(URL); await pg.wait_for_timeout(500)
            r={}
            r['hero']=await pg.inner_text('#hero')
            r['figs']=await pg.eval_on_selector_all('#charts figure','e=>e.length')
            r['scrollW']=await pg.evaluate('document.documentElement.scrollWidth'); r['clientW']=await pg.evaluate('document.documentElement.clientWidth')
            # interactions
            await pg.select_option('#condition','D'); await pg.select_option('#scope','LOCAL')
            r['after_select_detail_rows']=await pg.eval_on_selector_all('#detail tbody tr','e=>e.length')
            await pg.click('#prev'); r['yl_after_prev']=await pg.inner_text('#yl')
            await pg.fill('#yr','2031'); await pg.dispatch_event('#yr','input'); r['yl_after_slider']=await pg.inner_text('#yl')
            r['event']=await pg.inner_text('#event')
            svg=pg.locator('#charts svg').first; bb=await svg.bounding_box()
            await pg.mouse.click(bb['x']+bb['width']*0.5,bb['y']+bb['height']*0.5); r['yl_after_chart_click']=await pg.inner_text('#yl')
            await pg.select_option('#condition','C'); await pg.select_option('#scope','GENERAL_GOVERNMENT')
            await pg.fill('#yr','2055'); await pg.dispatch_event('#yr','input')
            r['next_disabled_2055']=await pg.evaluate('document.getElementById("next").disabled')
            await pg.screenshot(path=f'/tmp/cv/shot_{name}.png',full_page=False)
            await pg.screenshot(path=f'/tmp/cv/full_{name}.png',full_page=True)
            r['errors']=errs; r['external_requests']=reqs; res[name]=r; await pg.close()
        await b.close()
    json.dump(res,open('/tmp/cv/browser.json','w'),ensure_ascii=False,indent=1); print(json.dumps(res,ensure_ascii=False,indent=1))
asyncio.run(main())
