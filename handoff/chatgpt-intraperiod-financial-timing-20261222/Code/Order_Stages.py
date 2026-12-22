"""Recover the existing output outlook and distinguish it from live orders."""
import sys
from pathlib import Path

import pandas as pd

runs,out=map(Path,sys.argv[1:])
cases=("TIME_SQ","TIME_F","TIME_N3","TIME_BOTH","TIME_BOTH08","TIME_BOTH09")
results=[]
for case in cases:
    path=runs/case
    annual=pd.read_csv(path/"Kernel_ON_Annual.csv",float_precision="round_trip").set_index("year")
    orders=pd.read_csv(path/"Investment_Price_Annual.csv",float_precision="round_trip").set_index("year")
    z=pd.DataFrame(index=annual.index)
    z["previous_output"]=annual.real_gdp.shift()
    z["previous_growth"]=annual.real_gdp.pct_change().shift()
    z["outlook_from_beginning_information"]=z.previous_output*(1+z.previous_growth)
    z["native_expected_output"]=annual.F_Yexp_real
    z["outlook_identity_residual"]=z.native_expected_output-z.outlook_from_beginning_information
    z["expected_operating_cash"]=None
    z["ex_ante_committed_investment"]=None
    for name in ("firm_real_wanted_replacement","firm_real_wanted_expansion","firm_real_financed","firm_real_formation",
                 "firm_nominal_identified_undelivered","firm_invoices_cash","firm_invoices_credit"):
        z[name]=orders[name]
    z["realised_replacement"]=annual.capital_firm_replacement_real
    z["realised_expansion"]=annual.capital_firm_expansion_real
    z["wanted_minus_financed"]=z.firm_real_wanted_replacement+z.firm_real_wanted_expansion-z.firm_real_financed
    z["financed_minus_realised"]=z.firm_real_financed-z.firm_real_formation
    z["realised_scope_residual"]=z.firm_real_formation-z.realised_expansion-z.realised_replacement
    z=z.loc[2039:2043]
    error=z[["outlook_identity_residual","realised_scope_residual"]]
    assert len(z)==5 and error.notna().all().all()
    assert error.abs().max().max()<=1e-8
    results.append(z.reset_index().assign(case=case))
e=pd.concat(results,ignore_index=True)
e.to_csv(out/"Order_Stages.csv",index=False)
print(f"PASS {len(e)} lagged expected-output rows and realised investment splits")
