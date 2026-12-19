"""Prepare disjoint observed holdings and opening-normalized diagnostic yields."""
from pathlib import Path
import re
import subprocess
import sys
import pandas as pd

pdf,bop,stats,out=map(Path,sys.argv[1:])
raw=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"]).decode()
def dec(label):
    m=re.findall(r"^\s*"+re.escape(label)+r"\s+([\d,]+)\s+([\d,]+)\s*$",raw,re.MULTILINE)
    assert len(m)==2,(label,m)
    return [int(end.replace(",",""))/1000 for _,end in m]
stocks={
    "direct_equity":[a+b for a,b in zip(dec("株式資本"),dec("収益の再投資"))],
    "direct_debt":dec("負債性資本"),
    "portfolio_bonds":dec("債券"),
}
t=pd.read_csv(bop).set_index("item")
kinds=("direct_dividend","direct_reinvested","direct_interest","portfolio_equity","portfolio_bond_interest","other_investment")
rows=[]
for idx,(side,sna) in enumerate((("credit",65.5869),("debit",25.9671))):
    col="fy2024_"+side
    denominator=max(sna,t.at["investment_total",col],t.loc[list(kinds),col].sum())
    for item,stock in (("direct_dividend","direct_equity"),("direct_reinvested","direct_equity"),
                       ("direct_interest","direct_debt"),("portfolio_bond_interest","portfolio_bonds")):
        anchor=sna*600/642.4147*t.at[item,col]/denominator
        opening=stocks[stock][idx]
        rows.append((side,item,stock,opening,anchor,anchor/opening))
pd.DataFrame(rows,columns=["side","income_item","instrument","opening_2025_end_trn","anchor_income_trn","diagnostic_yield"]).to_csv(out/"External_Yields.csv",index=False)
f=stats/"sjlong.csv"
x=pd.read_csv(f)
x=x[(x.period=="2026/1Q") & (
    ((x.sheet==35)&x.cell.isin(["N45","N51","N17","N30","N39","N59"])) |
    ((x.sheet==33)&x.cell.isin(["N15","N19","N25","N35","N7"])) |
    ((x.sheet==29)&x.cell.isin(["N48","N53","N64","N68"])))]
x[["sheet","cell","period","unit","sector","item","value","status"]].to_csv(out/"BOJ_Holder_Cells.csv",index=False)
