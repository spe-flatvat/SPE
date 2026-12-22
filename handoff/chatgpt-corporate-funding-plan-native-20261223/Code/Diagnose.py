"""Join preserved native accepted rows and controller outputs for M1/M7."""
from pathlib import Path
import sys
import pandas as pd

ANNUAL = ("year","real_gdp","gdp_nominal","I_firm","capital_close","D_nfc_deposit_open",
          "D_nfc_operating_cash_raw","D_nfc_cash_gap","D_nfc_deposit_draw","D_nfc_cash_before_credit",
          "D_legacy_credit_room","D_external_sale_cash","D_principal","D_nfc_gov_purchase",
          "D_nfc_investment_budget","F_repl_wanted","F_exp_wanted","F_Yexp_real","F_IF","F_room","F_floor")
CREDIT = ("year","binding","demand_nfc","approved_nfc","executed_nfc","principal_nfc","arrears_nfc_close",
          "screening_base_nfc","cap_borrower_nfc","cap_capital","cap_liquidity")
TIMING = ("year","opening_nfc_deposit","closing_nfc_deposit","row_old_export_cash_received_by_nfc",
          "row_old_all_cash_disbursed","row_current_export_cash","row_current_export_invoice")
FUNDING = ("year","issue","coupon_paid","principal_paid","nfc_cash_credit","in_kind")


def read(root, name, columns):
    return pd.read_csv(root/(name+".csv"),usecols=list(columns),float_precision="round_trip").set_index("year")


def main(row, off, out):
    frames = []
    for case in ("RF_BOTH","RF_KIND","RF_BOTH_5","RF_BOTH_30","EF_BOTH"):
        folder=(off if case=="EF_BOTH" else row)/case
        model=read(folder,"Kernel_ON_Annual",ANNUAL)
        data=model.join(read(folder,"Credit_Annual",CREDIT)).join(read(folder,"Intraperiod_Accepted",TIMING))
        if case!="EF_BOTH":
            data=data.join(read(folder,"ROW_Funding",FUNDING))
        data["prior_closing_deposit"] = data.closing_nfc_deposit.shift()
        data["opening_minus_prior_close"] = data.D_nfc_deposit_open-data.prior_closing_deposit
        data["row_old_cash_coupon_and_redemption"] = data.row_old_all_cash_disbursed
        if case!="EF_BOTH":
            data["row_old_cash_coupon_and_redemption"] += data.coupon_paid.fillna(0.)+data.principal_paid.fillna(0.)
        assert data.loc[2028:2055,"opening_minus_prior_close"].abs().le(1e-8).all()
        frames.append(data.reset_index().assign(case=case))
    pd.concat(frames,ignore_index=True).to_csv(out/"Fixed_M1_M7_Trace.csv",index=False)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
