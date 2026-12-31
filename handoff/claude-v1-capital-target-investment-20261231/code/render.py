from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, scheme, name in ((390, 'light', 'm'), (1100, 'dark', 'd')):
        pg = b.new_page(viewport={'width': w, 'height': 844}, color_scheme=scheme); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('file:///home/claude/h14/d/Comparison.html'); pg.wait_for_timeout(1500)
        pg.screenshot(path=f'/home/claude/h14/tmp/{name}.png')
        out = []
        for tab in ('SQ', 'F', 'N3', '政策比較'):
            pg.click(f'#tabs button:text-is("{tab}")'); pg.wait_for_timeout(500)
            out.append((tab, pg.evaluate("document.querySelectorAll('svg.plot').length"), pg.evaluate("document.querySelectorAll('tr').length"),
                        pg.evaluate('document.documentElement.scrollWidth-window.innerWidth')))
        pg.click('#tabs button:text-is("N3")'); pg.locator('h2').nth(4).scroll_into_view_if_needed(); pg.screenshot(path=f'/home/claude/h14/tmp/{name}_mid.png')
        print(name, errs, out)
    b.close()
