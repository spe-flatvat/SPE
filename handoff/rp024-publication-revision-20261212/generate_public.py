#!/usr/bin/env python3
"""Generate the 15 public HTML documents from the Markdown originals.
Requires Pandoc; run from any working directory. No remote dependencies.
Report.md and any custody metadata are not public documents.
"""
from pathlib import Path
import subprocess, re, html, posixpath
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parent
SOURCES = [ROOT / 'README.md'] + sorted(p for d in ('policies','docs','proposals') for p in (ROOT/d).rglob('*.md'))
assert len(SOURCES) == 15
CSS = """*{box-sizing:border-box}
html{color-scheme:light;scroll-behavior:smooth}
body{margin:0;background:#f3f5f7;color:#18232d;font:16px/1.85 system-ui,-apple-system,BlinkMacSystemFont,'Noto Sans JP',sans-serif;overflow-wrap:anywhere}
header{background:#17364e;color:#fff;padding:16px max(18px,calc((100vw - 900px)/2));font-size:.95rem}
header a{color:#fff} nav{display:flex;flex-wrap:wrap;gap:8px 18px}
main{max-width:950px;margin:24px auto;padding:clamp(16px,4vw,44px);background:white;border:1px solid #d9e1e7;border-radius:12px}
h1,h2,h3,h4{line-height:1.5;color:#17364e}h1{font-size:clamp(1.6rem,4vw,2.4rem);margin-top:0}
h2{font-size:1.35rem;border-bottom:1px solid #d9e1e7;padding-bottom:8px;margin-top:2.2rem}h3{font-size:1.12rem;margin-top:1.7rem}
a{color:#075a8b;text-underline-offset:3px}a:focus-visible,.table-scroll:focus-visible{outline:3px solid #e59b18;outline-offset:2px}
li{margin:.35em 0}p{margin:1em 0}
.table-scroll{max-width:100%;overflow-x:auto;margin:1.2rem 0;border:1px solid #d9e1e7;border-radius:4px}
table{border-collapse:collapse;width:100%;min-width:480px;font-size:.92rem;line-height:1.55;margin:0}
table.wide{min-width:760px}th,td{padding:10px;vertical-align:top;border:1px solid #d9e1e7;text-align:left;overflow-wrap:normal;word-break:normal}
th{background:#e8eff5;color:#17364e}tbody tr:nth-child(even){background:#f8fafb}
img{max-width:100%;height:auto;display:block;border-radius:8px}figure{margin:0}
footer{max-width:950px;margin:0 auto;padding:0 18px 24px;font-size:.88rem;color:#485769}
@media(max-width:600px){main{margin:0;border:0;border-radius:0;padding:18px 14px}table{font-size:.92rem}th,td{padding:8px}header{padding:14px}footer{padding-top:16px}}
@media print{header,footer{display:none}body{background:white}main{margin:0;border:0;padding:0;max-width:none}a{color:inherit}h2,h3{break-after:avoid}tr{break-inside:avoid}.table-scroll{overflow:visible;border:0}table,table.wide{min-width:0;width:100%;font-size:9pt}th,td{padding:4px;overflow-wrap:anywhere}}"""
def target(p):
    return ROOT/'public'/('index.html' if p.name=='README.md' else str(p.relative_to(ROOT).with_suffix('.html')))
def convert(src):
    return subprocess.check_output(['pandoc','--from=gfm','--to=html5','--wrap=none'],input=src.read_bytes()).decode()

def rewrite_links(fragment,src,dest):
    def link(m):
        attr,value=m.group(1),html.unescape(m.group(2))
        if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:|^//|^#',value): return m.group(0)
        path,sep,anchor=value.partition('#')
        original=(src.parent/path).resolve()
        if original.suffix=='.md':
            assert original in SOURCES, (src,value)
            new=target(original)
        elif original.is_file() and ROOT/'public' in original.parents:
            new=original
        else:
            raise ValueError(f'{src}: local path {value!r} cannot be mapped')
        return f'{attr}="{html.escape(posixpath.relpath(new,dest.parent)+sep+anchor,quote=True)}"'
    return re.sub(r'(href|src)="([^"]+)"',link,fragment)

def wrap_tables(fragment):
    def transform(m):
        table=m.group()
        columns=len(re.findall(r'<th(?:\s|>)',table.split('</thead>',1)[0]))
        if columns>=4: table=table.replace('<table>','<table class="wide">',1)
        return '<div class="table-scroll" role="region" aria-label="表（横にスクロールできます）" tabindex="0">'+table+'</div>'
    return re.sub(r'<table>.*?</table>',transform,fragment,flags=re.S)

def generate(src):
    dest=target(src)
    part=wrap_tables(rewrite_links(convert(src),src,dest))
    title=src.read_text().splitlines()[0].removeprefix('# ')
    if '**' in part:
        raise ValueError(f'Unconverted Markdown bold delimiter in {src}')
    home=posixpath.relpath(ROOT/'public/index.html',dest.parent)
    compare=posixpath.relpath(ROOT/'public/docs/PolicyComparison.html',dest.parent)
    sq=posixpath.relpath(ROOT/'public/policies/StatusQuo.html',dest.parent)
    doc=f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | SPE</title>
<style>{CSS}</style>
</head>
<body>
<header><nav aria-label="共通ナビゲーション"><a href="{home}">SPE トップ</a><a href="{compare}">施策比較</a><a href="{sq}">共通経済条件（SQ）</a></nav></header>
<main>
{part}</main>
<footer>SUZUME PolicyCraft Engine</footer>
</body>
</html>
"""
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(doc,encoding='utf-8')
    return dest

if __name__=='__main__':
    for src in SOURCES:
        print(generate(src).relative_to(ROOT))
