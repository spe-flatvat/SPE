"""Extract official yen amounts and distinguish exact disposition from rounded H9."""
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import re, csv, subprocess

raw=Path("cb/Data/BOJ_FY2025_Financial_Statements.pdf")
src="https://www.boj.or.jp/en/about/account/zai2605a.pdf"
body=subprocess.check_output(["pdftotext","-layout",str(raw),"-"]).decode()
fields=[
 ("current_deposits","Current deposits"),
 ("jgb_assets","Japanese government securities"),
 ("jgb_interest","Interest and discounts on Japanese government securities"),
 ("reserve_interest","Interest on excess reserve balances under the complementary deposit facility"),
 ("pretax_income","Net income before taxes"),
 ("income_tax","Provision for corporate income tax, inhabitants taxes, and enterprise taxes"),
 ("net_income","Net income"),
 ("legal_reserve_transfer","Transfer to legal reserve"),
 ("dividends","Dividends, 5 percent of share face value"),
 ("payment_to_government","Payment to the government"),
]
values={}
with Path("cb/Data/Official_FY2025_Extract.csv").open("w",newline="") as stream:
    writer=csv.writer(stream);writer.writerow(["field","yen","JPY_trillion","source","PDF_bytes","PDF_SHA256"])
    for key,label in fields:
        m=re.search(r"^ *"+re.escape(label)+r" +([0-9,]+)\s*$",body,re.M)
        assert m,label
        v=Decimal(m[1].replace(",",""))
        values[key]=v
        writer.writerow([key,v,v/Decimal(10**12),src,len(raw.read_bytes()),sha256(raw.read_bytes()).hexdigest()])
v=values
assert v["pretax_income"]-v["income_tax"]==v["net_income"]
assert v["net_income"]*Decimal(".05")==v["legal_reserve_transfer"]
assert v["net_income"]-v["legal_reserve_transfer"]-v["dividends"]==v["payment_to_government"]
print("Official PDF exact yen identity PASS with transfer to legal reserve and dividends")
print("Official tax/pretax ratio:", v["income_tax"]/v["pretax_income"])
