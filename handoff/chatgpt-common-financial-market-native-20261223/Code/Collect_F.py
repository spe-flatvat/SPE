"""Preserve the accepted trajectory and label the separate, unaccepted final trial."""
import ast
from pathlib import Path
import shutil
import sys
import pandas as pd

def collect(run,fixed,out):
    cols=["year","real_gdp","gdp_nominal","I_firm","gg_pb","gg_debt"]
    macro=pd.read_csv(run/"Kernel_ON_Annual.csv",usecols=cols,float_precision="round_trip")
    macro.to_csv(out/"CM_F_Accepted.csv",index=False)
    prior=pd.read_csv(fixed/"Annual.csv",float_precision="round_trip",low_memory=False)
    prior=prior[prior.case.eq("HH_RF")].set_index("year")
    common=[name for name in cols[1:] if name in prior]
    aligned=macro.set_index("year")[common]
    (aligned-prior[common].reindex(aligned.index)).to_csv(out/"F_Accepted_Differences.csv")
    for name in ("Government_Market","Credit_Annual","HH_Asset_Annual","ROW_Funding"):
        source=run/(name+".csv")
        if source.exists():
            shutil.copyfile(source,out/("CM_F_"+source.name))
    last=int(macro.year.max())
    if last>=2055:
        return
    iterations=pd.read_csv(run/"Iterations.csv")
    final=iterations[iterations.year.gt(last)].tail(1)
    assert len(final)==1
    final.to_csv(out/"CM_F_Unaccepted_Final_Trial.csv",index=False)
    source=pd.read_csv(fixed/"Unaccepted_Final_Trial.csv").iloc[-1]
    dest=final.iloc[0]
    metrics=["year","iteration","cash_fiscal_delta","gdp_residual","consumption_residual","income_residual",
             "expenditure_residual","household_cash_residual","firm_cash_residual","government_market_residual"]
    def max_mapping(row):
        return max(map(abs,ast.literal_eval(row.residual_vector)))
    compare=[(p,source.get(p),dest.get(p)) for p in metrics]
    compare.append(("max_absolute_mapping_residual",max_mapping(source),max_mapping(dest)))
    pd.DataFrame(compare,columns=["metric","fixed_HH_RF","market_CM_F"]).to_csv(out/"F_Stop_Comparison.csv",index=False)
    names = (
        "real_gdp","household_consumption","household_disposable_income",
        "household_cash","enterprise_cash","household_old_cash",
        "nfc_central_tax","nfc_local_tax","fin_central_tax","fin_local_tax",
        "hh_credit_approval","nfc_credit_approval","hh_principal","nfc_principal",
        "hh_incremental_loan_stock","nfc_incremental_loan_stock","fin_dividend_limit",
        "hh_external_and_gov_securities_cash","nfc_external_receipt","bank_external_claim_capacity",
        "existing_bond_sale","bank_government_bond_approval","hh_government_bond_approval",
        "nfc_government_bond_approval","insurance_government_bond_approval","boj_treasury_receipt",
        "f_medical_vat","personal_tax","domestic_delivery_wedge",
    )
    a,b=(ast.literal_eval(row.residual_vector) for row in (source,dest))
    if len(a)!=len(b) or len(b)!=len(names):
        raise ValueError("unexpected F representative residual vector")
    pd.DataFrame({"index":range(len(names)),"control":names,"fixed_HH_RF":a,"market_CM_F":b}).to_csv(
        out/"F_Residual_Vector.csv",index=False)

if __name__=="__main__":
    collect(*map(Path,sys.argv[1:]))
