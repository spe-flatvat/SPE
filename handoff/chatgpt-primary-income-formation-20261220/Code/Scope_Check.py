"""Check that relabeling alone leaves legacy benchmark results within tolerance."""
from pathlib import Path
import sys
import pandas as pd

prior, classify = map(Path,sys.argv[1:])
for name in ("Kernel_ON_Annual","Kernel_ON_Fiscal","Cash_Annual","Balance_Sheets"):
    a,b=(pd.read_csv(p/(name+".csv")) for p in (prior,classify))
    assert len(a)==len(b)
    cols=a.select_dtypes("number").columns.intersection(b.select_dtypes("number").columns)
    delta=(a[cols]-b[cols]).abs().max().max()
    assert delta<1e-8,(name,delta)
    print(name,delta)
