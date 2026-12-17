"""Extract selected published index observations from the JIP 2026 workbook."""
import csv
import sys
from pathlib import Path
from openpyxl import load_workbook

source=Path(sys.argv[1])
book=load_workbook(source,read_only=True,data_only=True)
period=(1994,1995,2000,2005,2008,2009,2012,2015,2019,2020,2021,2022)
values={}
for sheet,key in (("K","capital_services"),("K_T","real_stock"),("KC","capital_quality")):
    rows=iter(book[sheet].values)
    next(rows)
    years=next(rows)
    row=next(r for r in rows if r[:2]==(202,"市場経済"))
    for year in period:
        values.setdefault(year,{})[key]=row[years.index(year)]
book.close()
assert all(len(obs)==3 and all(isinstance(x,(int,float)) for x in obs.values()) for obs in values.values())
dest=Path(__file__).with_name("JIP_Extract.csv")
with dest.open("w",encoding="utf-8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(("year","scope","capital_services","real_stock","capital_quality"))
    writer.writerows((year,"market_economy_202",*obs.values()) for year,obs in values.items())
