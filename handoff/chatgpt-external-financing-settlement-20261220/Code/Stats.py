"""Extract fixed opening national IIP and independent BOJ/sector reference layers."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys

import pandas as pd
import xlrd

d, stats, dest=map(Path,sys.argv[1:])
pdf=d/"MOF_IIP_2025.pdf"
raw=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"]).decode()
pattern=r"^\s*{}\s+([\d,]+)\s+([\d,]+)\s*$"
items={
 "direct_investment":"直接投資","portfolio":"証券投資","derivatives":"金融派生商品",
 "other_total":"その他投資","other_equity":"持分","currency_deposits":"現・預金",
 "loans_assets":"貸付","loans_liabilities":"借入","insurance_pension":"保険・年金準備金",
 "trade_advances":"貿易信用・前払","other_assets":"その他資産","other_liabilities":"その他負債",
 "reserves":"外貨準備","sdr_liabilities":r"特別引出権（ＳＤＲ\)","total_assets":"資産計","total_liabilities":"負債計",
 "net":"純資産残高",
}
order=["direct_investment","portfolio","derivatives","other_equity","currency_deposits",
       "loans","insurance_pension","trade_advances","other_accounts"]
readings={}
for k,v in items.items():
    m=re.findall(pattern.format(v),raw,re.MULTILINE)
    if not m:
        raise ValueError(k)
    readings[k]=[(int(x.replace(",",""))/1000,int(y.replace(",",""))/1000) for x,y in m]
def position(k,side):
    if k=="loans": return readings[f"loans_{side}"][0]
    if k=="other_accounts": return readings[f"other_{side}"][0]
    return readings[k][int(side=="liabilities")]
rows=[]
for side in ("assets","liabilities"):
    for k in order:
        march,dec=position(k,side)
        rows.append((side,k,dec,march,0.))
    rest="reserves" if side=="assets" else "sdr_liabilities"
    march,dec=readings[rest][0]
    rows.append((side,rest,dec,march,0.))
    march,dec=readings[f"total_{side}"][0]
    rows.append((side,"published_total",dec,march,0.))
pd.DataFrame(rows,columns=["side","instrument","2025_end_trn","2026_Q1_preliminary_trn","facility_limit_trn"]).to_csv(dest/"Opening_IIP.csv",index=False)
w=xlrd.open_workbook(str(d/"MOF_IIP_2025_currency.xls"))
s=w.sheet_by_index(0)
out=[]
for i in range(12,21):
    for side,cols in (("assets",(2,3,4)),("liabilities",(8,9,10))):
        for c,sector in zip(cols,("deposit_takers_ex_cb","other_financial","others")):
            currency={12:"JPY",13:"USD",14:"EUR",15:"other",16:"total",17:"JPY",18:"USD",19:"EUR",20:"other"}[i]
            out.append((side,sector,"short" if i>=16 else "all",currency,
                        xlrd.cellname(i,c),s.cell_value(i,c)/10000))
pd.DataFrame(out,columns=["side","sector","maturity","currency","cell","value_trn"]).to_csv(dest/"Currency_Sector_Maturity.csv",index=False)

t=pd.read_csv(stats/"sjlong.csv")
z=t[((t.sheet==41)&(t.cell.isin(["G21","H21","N21","H26","N26"])))|
    ((t.sheet==37)&(t.cell.isin(["J5","J6","J7","J12","J13","J14","J15","J21"])))]
z[["sheet","cell","period","period_basis","unit","sector","item","value"]].to_csv(dest/"BOJ_Residency_Cells.csv",index=False)
rows=[]
for p,u in (
 (pdf,"https://www.mof.go.jp/policy/international_policy/reference/iip/202606a.pdf"),
 (d/"MOF_IIP_2025_changes.pdf","https://www.mof.go.jp/policy/international_policy/reference/iip/data/2025_g1.pdf"),
 (d/"MOF_IIP_2025_currency.xls","https://www.mof.go.jp/policy/international_policy/reference/iip/data/dpc2025.xls"),
 (stats/"sjlong.csv","https://www.boj.or.jp/statistics/sj/index.htm"),
):
    b=p.read_bytes()
    rows.append((p.name,u,len(b),hashlib.sha256(b).hexdigest()))
pd.DataFrame(rows,columns=["file","url","bytes","sha256"]).to_csv(dest/"Source_Digests.csv",index=False)
