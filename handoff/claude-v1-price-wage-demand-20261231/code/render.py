from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for w,scheme,name in ((390,'light','m'),(1100,'dark','d')):
        pg=b.new_page(viewport={'width':w,'height':844},color_scheme=scheme); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
        pg.goto('file:///home/claude/h9/d/Comparison.html'); pg.wait_for_timeout(800)
        pg.screenshot(path=f'/home/claude/h9/tmp/{name}.png')
        over=pg.evaluate('document.documentElement.scrollWidth-window.innerWidth')
        for tab in ('F','N3'):
            pg.click(f'#tabs button:text("{tab}")'); pg.wait_for_timeout(300)
        counts=pg.evaluate("Object.fromEntries(['end','end-kap','end-dec','end-wage','end-anch','end-sens','end-cred','shock','resp'].map(i=>[i,document.getElementById(i).querySelectorAll('tr').length]))")
        charts=pg.evaluate("document.querySelectorAll('svg.plot').length")
        pg.locator('#end-kap').scroll_into_view_if_needed(); pg.screenshot(path=f'/home/claude/h9/tmp/{name}_kap.png')
        print(name,'errors',errs,'overflow_px',over,'rows',counts,'charts',charts)
    b.close()
