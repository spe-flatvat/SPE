"""Real-browser check of the public candidate (file://). Usage: python3 -I Browser_Check.py INDEX_HTML OUTDIR"""
import sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright
idx=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]); out.mkdir(exist_ok=True)
log={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    for name,w,h in(("desktop",1280,900),("mobile320",320,640)):
        pg=b.new_page(viewport={"width":w,"height":h}); errs=[]
        pg.on("console",lambda m,errs=errs: errs.append((m.type,m.text)) if m.type in("error","warning") else None)
        pg.on("pageerror",lambda e,errs=errs: errs.append(("pageerror",str(e))))
        reqs=[]; pg.on("request",lambda r,reqs=reqs: reqs.append(r.url))
        pg.goto(idx.as_uri()); pg.wait_for_timeout(800)
        log[name]=dict(console=errs,external_requests=[u for u in reqs if not u.startswith("file:")],
            scrollWidth=pg.evaluate("document.documentElement.scrollWidth"),clientWidth=pg.evaluate("document.documentElement.clientWidth"),
            title=pg.title(),selects=pg.evaluate("[...document.querySelectorAll('select')].map(s=>[s.id,[...s.options].map(o=>o.value+':'+o.text)])"),
            body_text=pg.evaluate("document.body.innerText")[:3000])
        pg.screenshot(path=str(out/f"{name}_initial.png"),full_page=True)
        if name=="desktop":
            res={}
            pg.select_option("#route","A|NEGATIVE_M05"); pg.select_option("#risk","COMPOUND"); pg.wait_for_timeout(300)
            res["status_A_COMPOUND"]=pg.inner_text("#status")
            pg.select_option("#metric","gg_pb"); pg.wait_for_timeout(200)
            res["table_A_COMPOUND_gg_pb"]=pg.inner_text("#annual")[:1500]
            pg.screenshot(path=str(out/"desktop_A_COMPOUND_unconverged.png"),full_page=True)
            pg.select_option("#route","C|NEGATIVE_M05"); pg.select_option("#risk","BACKGROUND"); pg.select_option("#metric","real_gdp_trn"); pg.wait_for_timeout(200)
            res["status_C_BACKGROUND"]=pg.inner_text("#status"); res["table_C_BG_gdp"]=pg.inner_text("#annual")
            pg.screenshot(path=str(out/"desktop_C_BACKGROUND_gdp.png"),full_page=True)
            log["interaction"]=res
        else:
            pg.select_option("#route","A|NEGATIVE_M05"); pg.select_option("#risk","NANKAI"); pg.wait_for_timeout(300)
            log["mobile_status_A_NANKAI"]=pg.inner_text("#status")
            log["mobile_scroll_after"]=[pg.evaluate("document.documentElement.scrollWidth"),pg.evaluate("document.documentElement.clientWidth")]
            pg.screenshot(path=str(out/"mobile320_A_NANKAI.png"),full_page=True)
        pg.close()
    b.close()
Path(out/"browser_check.json").write_text(json.dumps(log,ensure_ascii=False,indent=1))
for n in("desktop","mobile320"):
    L=log[n]; print(n,"console",L["console"],"ext",L["external_requests"],"scroll",L["scrollWidth"],"/",L["clientWidth"])
print(log["interaction"]["status_A_COMPOUND"]); print(log["mobile_status_A_NANKAI"],log["mobile_scroll_after"])
