import sys; from pathlib import Path
sys.path.insert(0,'/home/claude/h4/n/handoff/chatgpt-v1-common-circulation-integration-20261229/Code')
import pandas as pd, numpy as np
from Results import enrich
def load(name):
    d=Path(name); a=enrich(d)
    c=pd.read_csv(d/'Credit_Annual.csv').set_index('year')
    for k in ('research_writeoff_nfc',):
        a[k]=c.get(k)
    r=pd.read_csv(d/'ROW_Funding.csv').set_index('year')
    for k in ('fx_converted','fx_face','fx_capacity','fx_wanted','fx_converted_exports'):
        a[k]=r.get(k)
    return a
