import pandas as pd, sys
a=pd.read_csv(sys.argv[1]+'/Kernel_ON_Annual.csv').set_index('year'); b=pd.read_csv(sys.argv[2]+'/Kernel_ON_Annual.csv').set_index('year')
ys=[int(x) for x in sys.argv[3].split(',')]
for k in ["HH_consumption","C_npish","HH_housing_inv","I_firm","I_gg","I_npish","G_cash","G_noncash_cfc","X","M","unid_demand","BASE_statistical_residual","gdp_expenditure_side","cfc_model_nominal","os_nfc","os_fin","HH_disposable","HH_saving","NL_HH","NL_NFC","NL_GOV","NL_SS","NL_FIN","NL_ROW","NL_UNID","NL_NPISH","DEP_HH","DEP_NFC","DEP_UNID","nominal_tax","real_gdp","desired_real","capacity","PW_C_after"]:
    f=lambda d: [round(float(d.loc[y,k]),1) if k in d and pd.notna(d.loc[y,k]) else None for y in ys]
    if k in a or k in b: print(k,f(a),f(b))
