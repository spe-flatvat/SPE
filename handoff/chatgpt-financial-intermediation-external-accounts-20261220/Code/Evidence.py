"""Reconstruct source evidence from already acquired, fixed original tables."""
import hashlib
from pathlib import Path
import sys

import pandas as pd

stats, out = map(Path,sys.argv[1:])
rows=[]
for table,cells in (("2024i2_jp",["AF11","AF27","AF35","AF36","AF14","AF31"]),
                    ("2024i3_jp",["AF9","AF11","AF29","AF31","AF40","AF41"]),
                    ("2024i5_jp",["AF9","AF35","AF36","AF41","AF45","AF47"]),
                    ("2024i4_jp",["AF27","AF30","AF34","AF35"])):
    p=stats/(table+".csv")
    d=pd.read_csv(p)
    raw=p.read_bytes()
    for cell in cells:
        x=d[d.cell.eq(cell)&d.sheet.eq("年度（１）")&d.period_basis.eq("FY")]
        assert len(x)==1
        r=x.iloc[0]
        rows.append(dict(filename=p.name,sheet=r.sheet,cell=cell,period=r.period,basis=r.period_basis,
                         unit=r.unit,item=r.item,value=r.value,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
pd.DataFrame(rows).to_csv(out,index=False)
