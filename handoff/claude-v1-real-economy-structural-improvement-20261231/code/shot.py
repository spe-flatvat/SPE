from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for w,scheme,name in ((390,'light','m'),(1200,'dark','d')):
        pg=b.new_page(viewport={'width':w,'height':900},color_scheme=scheme); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append(m.text))
        pg.goto('file:///home/claude/h6/d/Comparison.html'); pg.wait_for_timeout(500)
        pg.screenshot(path=f'/home/claude/h6/tmp/{name}.png')
        pg.evaluate("window.scrollTo(0,document.querySelector('#main-charts').offsetTop-90)"); pg.wait_for_timeout(200); pg.screenshot(path=f'/home/claude/h6/tmp/{name}2.png')
        print(name,errs,pg.evaluate("document.documentElement.scrollWidth"))
    b.close()
