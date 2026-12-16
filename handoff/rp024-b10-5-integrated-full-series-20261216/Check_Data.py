"""Check every displayed data cell and external dependency without a browser."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess

from UI import FIELDS, ROUTES, numeric, rows


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources=[]
        self.inline=[]
        self.in_script=False

    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=="script":
            self.in_script="src" not in attrs
            if not self.in_script:
                self.sources.append(attrs["src"])

    def handle_endtag(self,tag):
        if tag=="script":
            self.in_script=False

    def handle_data(self,data):
        if self.in_script:
            self.inline.append(data)


parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args()
out=args.output
page=Page()
html=(out/"Comparison.html").read_text()
page.feed(html)
assert set(page.sources)=={f"Data_{p}.js" for p in ROUTES}
assert not re.search(r'https?://|@import|fetch\s*\(',html)
for code in page.inline:
    subprocess.run(["node","--check","-"],input=code,text=True,check=True)
checks=0
rep=rows(out/"Representative.csv")
for route in ROUTES:
    path=out/f"Data_{route}.js"
    subprocess.run(["node","--check",str(path)],check=True)
    source=path.read_text().strip()
    assert source.startswith("SPE[") and source.endswith(";")
    materialized=json.loads(source.split("=",1)[1][:-1])
    expected={}
    for mode,data in materialized.items():
        refs=(rows(out/f"Annual_{route}_{mode}.csv") if mode in ("OFF","ON","B9") else
              [r for r in rep if r["mode"]==mode and r["condition"]+"_"+r["path"]==route])
        assert len(data)==len(refs)
        for actual,r in zip(data,refs,strict=True):
            keys=[r["condition"],r["path"],r["risk_case"],r["policy"],int(r["year"]),r.get("converged")=="True"]
            values=[numeric(r.get(n)) for n in FIELDS]
            assert actual==keys+values,(route,mode,keys)
            checks+=len(FIELDS)
        expected[mode]=len(data)
    assert all(expected[m]==360 for m in ("OFF","ON","B9"))
interaction=json.loads(subprocess.check_output(
    ["node",str(Path(__file__).with_name("Check_Interaction.js")),str(out)]))
(out/"UI_Data_Validation.json").write_text(json.dumps(dict(display_data_cells=checks,**interaction,
    javascript_syntax="PASS",local_data_files=len(page.sources),external_asset_references=0,
    mobile_browser_390px="NOT_RUN"),indent=2)+"\n")
