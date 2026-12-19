"""Read FY2024/FY2025 BOP and FY2024 SNA rows without repeating component totals."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys
import pandas as pd

pdf, stats, out=map(Path,sys.argv[1:])
text=subprocess.check_output(["pdftotext","-f","4","-l","4","-layout",str(pdf),"-"]).decode()
rows=[]
keys=("compensation","investment_total","direct_total","direct_dividend","direct_reinvested",
      "direct_interest","portfolio_total","portfolio_equity","portfolio_bond_interest",
      "other_investment","other_primary","primary_total")
for line in text.split("３．第 二 次 所 得")[0].splitlines():
    if re.match(r"^\s*[\u3000-\u9fff]",line) and len(re.findall(r"[\d,]+",line))==6 and ("(" in line or re.search(r"[\d,]{2,}",line)):
        nums=[int(n.replace(",",""))/10000 for n in re.findall(r"[\d,]+",line)]
        rows.append((nums[0],nums[1],nums[3],nums[4]))
assert len(rows)==len(keys),(len(rows),rows)
s=pd.DataFrame(rows,columns=["fy2025_credit","fy2025_debit","fy2024_credit","fy2024_debit"],index=keys).rename_axis("item")
s.to_csv(out/"BOP_Primary_FY.csv")
f=stats/"2024a4_jp.csv"
table=pd.read_csv(f)
table=table[table.sheet.eq("年度（１）経常")&table.period.eq(2024)&table.cell.isin(("AF9","AF10","AF17","AF18"))]
assert len(table)==4
table.assign(amount_trn=table.value/1000).to_csv(out/"SNA_Primary_FY2024.csv",index=False)
lines=[]
for p,url in ((pdf,"https://www.mof.go.jp/policy/international_policy/reference/balance_of_payments/preliminary/bpfy2025.pdf"),
              (f,"https://www.esri.cao.go.jp/jp/sna/menu.html")):
    raw=p.read_bytes()
    lines.append((p.name,url,len(raw),hashlib.sha256(raw).hexdigest()))
pd.DataFrame(lines,columns=["file","url","bytes","sha256"]).to_csv(out/"Source_Digests.csv",index=False)
