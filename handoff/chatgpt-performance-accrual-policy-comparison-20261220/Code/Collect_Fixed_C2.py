"""Retain all 2052 residual vectors and fixed-prefix reproduction evidence."""
import ast
import csv
import itertools
import shutil
import sys
from pathlib import Path

import pandas as pd

from Check_Series import check


run, output = map(Path,sys.argv[1:])
output.mkdir(exist_ok=True)
shutil.copyfile(run/"Kernel_ON_Annual.csv",output/"Kernel_ON_Annual.csv")
check(run,output,"C2_fixed")
fields = ("year", "iteration", "phase", "branch", "wedge", "cash_fiscal_delta",
          "price_identity_residual", "expenditure_residual", "cash_delivery_wedge_residual",
          "wedge_residual", "residual_vector")
with (run/"Iterations.csv").open(newline="") as stream:
    rows = (dict((field,row.get(field,"")) for field in fields) for row in csv.DictReader(stream)
            if row["year"]=="2052")
    for chunk,part in enumerate(iter(lambda:list(itertools.islice(rows,750)),[]),start=1):
        with (output/f"2052_Iterations_{chunk:03}.csv").open("w",newline="") as dest:
            writer=csv.DictWriter(dest,fieldnames=fields,lineterminator="\n")
            writer.writeheader()
            writer.writerows(part)
p=pd.read_csv(run/"Iterations.csv")
p=p.loc[p.year.eq(2052)]
if "phase" in p:
    p=p.loc[p.phase.isna()]
if len(p):
    row=p.iloc[-1]
    residual=max(map(abs,ast.literal_eval(row.residual_vector)))
    print("2052 final fixed-point row",row.branch,"residual",residual,
          "expenditure residual",row.expenditure_residual,"cash/fiscal delta",row.cash_fiscal_delta)
