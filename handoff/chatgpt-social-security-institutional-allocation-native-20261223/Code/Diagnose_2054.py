"""Compare nonaccepted solve states at the same iteration budget."""
import ast
from pathlib import Path
import sys

import pandas as pd

fixed,out=map(Path,sys.argv[1:])
old=pd.read_csv(fixed/"Unaccepted_Iterations.csv",float_precision="round_trip")
new=pd.read_csv(out/"Unaccepted.csv",float_precision="round_trip")
names={"RRBOTH":"SRBOTH","RR08":"SR08","RR09":"SR09","RREPEAT":"SREPEAT"}
columns=["case","year","iteration","branch","cash_fiscal_delta","price_identity_residual",
         "gdp_residual","consumption_residual","income_residual","household_cash_residual",
         "firm_cash_residual","credit_controls_residual","external_controls_residual",
         "government_market_residual","cash_delivery_wedge_residual","nfc_room","residual_vector"]
before=old.loc[old.year.eq(2054)&old.case.isin(names),columns].copy()
before["case"]=before.case.map(names)
after=new.loc[new.year.eq(2054)&new.case.isin(names.values()),columns].copy()
for frame in (before,after):
    frame["max_residual"]=frame.residual_vector.map(lambda value:max(map(abs,ast.literal_eval(value))))
paired=before.merge(after,on=["case","year"],suffixes=("_fixed","_S1"),how="outer")
paired.to_csv(out/"Separate_2054_Diagnosis.csv",index=False)
