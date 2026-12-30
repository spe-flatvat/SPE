"""Reuse the fixed JOIN audit on each newly executed case."""
import argparse
import ast
from pathlib import Path
import sys
import pandas as pd

parser=argparse.ArgumentParser(description=__doc__)
for name in ("runs","work","market","output"):
    parser.add_argument(name,type=Path)
a=parser.parse_args()
sys.path.insert(0,str(a.work/"Code"))
from Results import check, table

source=a.market/"code/Compare_Market.py"
function, = (node for node in ast.parse(source.read_text()).body
             if isinstance(node,ast.FunctionDef) and node.name=="audit")
scope=dict(check=check,table=table,pd=pd)
exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),"exec"),scope)
rows=[]
for path in sorted(a.runs.glob("X_GROWTH_*")):
    if not (path/"Kernel_ON_Annual.csv").is_file():
        continue
    last=2045 if any(x in path.name for x in ("INCOME20", "ORDER20")) else 2055 if any(x in path.name for x in ("SHORT", "ORDER30")) else 2075
    rows.append(dict(case=path.name,**scope["audit"](path,last)))
pd.DataFrame(rows).to_csv(a.output,index=False)
