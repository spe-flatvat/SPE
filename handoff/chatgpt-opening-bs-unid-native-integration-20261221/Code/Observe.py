"""Read the observed opening candidates from fixed BOJ primary cells."""
import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

source,out=map(Path,sys.argv[1:])
asset=[
 ("HH","DEP","asset","35","J39","2026-03-31","Cash and deposits"),
 ("HH","LOAN","liability","35","J59","2026-03-31","Total financial liabilities used as proxy"),
 ("HH","BOND","asset","35","J45","2026-03-31","Government and FILP bonds"),
 ("HH","FUND","asset","35","J53","2026-03-31","Insurance pension and standardised guarantees"),
 ("NFC","DEP","asset","33","J7","2026-03-31","Cash and deposits"),
 ("NFC","LOAN","liability","33","J25","2026-03-31","Loans"),
 ("NFC","BOND","asset","33","J15","2026-03-31","Government and FILP bonds"),
 ("ROW","DEP","asset","41","H21","2025-12-31","Narrow foreign cash-deposit counterpart"),
 ("GG","DEP","asset","35","J6","2026-03-31","General government cash and deposits unmatched boundary"),
]
workbook=load_workbook(source/"sjlong.xlsx",data_only=True)
with out.open("w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["sector","instrument","side","sheet","cell","observed_date","basis","value_trn","use"])
    for row in asset:
        _,_,_,sheet,cell,_,_=row
        w.writerow([*row,workbook[sheet][cell].value/10000,
                    "COMPARISON_ONLY" if row[0]=="GG" else "VERIFY_EXISTING_MAPPING"])
