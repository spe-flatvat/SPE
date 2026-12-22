"""Record the fixed-point demand transition and credit screen around 2041."""
from pathlib import Path
import sys
import pandas as pd

root=Path(sys.argv[1])
fields=["year","real_gdp","capacity","desired_real","I_firm","F_repl_wanted","D_nfc_cash_before_credit",
        "D_legacy_credit_room","D_nfc_investment_budget","D_nfc_operating_cash_raw","D_principal",
        "D_nfc_gov_purchase","D_external_sale_cash","HH_disposable","cash_delivery_household_consumption"]
credit=["year","demand_nfc","approved_nfc","executed_nfc","binding","cap_liquidity","cap_capital",
        "signed_operating_cash","signed_debt_room","bank_nfc_screen_reason"]
def read(name):
    return pd.read_csv(root/(name+".csv"),float_precision="round_trip",low_memory=False).query("2039<=year<=2043")
read("Kernel_ON_Annual")[fields].merge(read("Credit_Annual")[credit],on="year",validate="one_to_one").to_csv(sys.argv[2],index=False)
