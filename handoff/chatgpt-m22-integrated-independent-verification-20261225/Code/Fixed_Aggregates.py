"""Audit dimensions, definitions and selected Owner comparison cells from fixed aggregates."""
import math
from pathlib import Path
import sys
import pandas as pd

src,out=map(Path,sys.argv[1:])
a=pd.read_csv(src/"Data/Annual_Comparison.csv",float_precision="round_trip")
dictionary=pd.read_csv(src/"Data/Data_Dictionary.csv")
case=pd.read_csv(src/"Config/Cases.csv")
assert set(a.columns)==set(dictionary.column)
assert set(a.case)==set(case.case)
assert len(a)==1189 and a.case.nunique()==41 and a.hh_primary_income.isna().all()
assert not a.duplicated(["case","year"]).any()
assert all(list(r.year)==list(range(2027,2056)) for _,r in a.groupby("case"))
a=a.set_index(["case","year"])
rows=[]
def envelope(value):
    return .5*10**(math.floor(math.log10(abs(value)))-9) if value else 0.
def result(kind,tag,key,actual,reference,limit):
    gap=abs(actual-reference)
    rows.append(dict(kind=kind,case=tag,metric=key,reconstructed=actual,published=reference,
                     abs_gap=gap,rounding_plus_numeric_envelope=limit,
                     status="PASS" if gap<=limit else "DIFFERENCE"))
summary=pd.read_csv(src/"Data/Run_Summary.csv")
for r in summary.itertuples():
    value=a.at[(r.case,2055),"gdp_real"]
    result("summary",r.case,"real_GDP_2055",value,r.gdp_real_2055,envelope(value)+1e-8)
effects=pd.read_csv(src/"Data/Candidate_Effects.csv")
for r in effects.itertuples():
    for metric,y,field in (("gdp_nominal",2042,"delta_gdp_nominal_2042"),
                           ("gdp_nominal",2055,"delta_gdp_nominal_2055"),
                           ("gdp_real",2055,"delta_gdp_real_2055"),
                           ("row_debtor_close",2055,"delta_row_debtor_close_2055")):
        x,y0=a.at[(r.case,y),metric],a.at[(r.baseline,y),metric]
        result("effect",r.case,field,x-y0,getattr(r,field),envelope(x)+envelope(y0)+1e-8)
pd.DataFrame(rows).to_csv(out,index=False)
