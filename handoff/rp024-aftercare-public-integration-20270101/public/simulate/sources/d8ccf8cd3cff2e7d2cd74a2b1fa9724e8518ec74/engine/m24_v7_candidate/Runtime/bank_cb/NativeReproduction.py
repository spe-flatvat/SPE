"""Accepted-year integration of the FIN-capacity and insurer subledgers."""
import os
from math import fsum, isclose

import fin_reproduction as rules

ENABLED = os.getenv("SPE_FIN_REPRODUCTION","")=="ON"
TOL = 1e-8


def eq(actual,expected,label):
    if not isclose(actual,expected,abs_tol=TOL,rel_tol=0.):
        raise ValueError((label,actual,expected))


class Audit:
    def __init__(self):
        self.book=rules.ReproductionLedger(enabled=True)
        self.rows=[]
        self.cash_rows=[]

    def accept(self,year,credit,insurance,settlement,credit_params):
        p=credit_params
        k=credit
        fr=rules.free_liquidity_screen(k["proxy_at_screen"]+k.get("bank_bonds_liquid_at_screen",0.),
                                       k["proxy_encumbered"],p["liq_min"],k["deposits_at_screen"])
        new=rules.loan_creation(k["deposits_created"],p["liq_min"],p["leak"])
        repay=rules.loan_repayment(k["principal_repaid"],p["liq_min"])
        reserve=rules.reserve_roll(k["reserves_open_proxy"],k["bank_cash_flow"],k["reserve_leak_memo"])
        deposits=rules.deposit_roll(k["deposits_open"],k["deposits_created"],k["deposits_destroyed"],k["legacy_deposit_net"])
        eq(fr,k["signed_liquidity_at_screen"],"bank screen")
        eq(reserve,k["reserves_close"],"reserve roll")
        eq(deposits,k["deposits_close"],"deposit roll")
        eq(k["equity_open"]+k["retention_for_equity"]+k["net_interest_new"]-k["provision"],k["equity_close"],"capital roll")
        c,policy=rules.custody_roll(insurance["custody_open"],insurance["coupon_paid"],insurance["ins_actual"])
        eq(c,insurance["custody_close"],"private policy custody")
        if k["facility_draw"] != 0:
            raise ValueError("facility funding prohibited")
        source=settlement["Bank_Reserve_Entries"]
        eq(fsum(row[4] for row in source if row[1]!="DIAGNOSTIC"),k["bank_cash_flow"],"bank cash bridge")
        entries=[]
        earned, paid_out=[],[]
        for _,payer,payee,item,accrued,paid in settlement["ledger"]:
            if payer==payee or "FIN" not in (payer,payee):
                continue
            entries.extend([(payee,paid,"DR"),(payer,paid,"CR")])
            if "interest" in item and "property_income" not in item:
                (earned if payee=="FIN" else paid_out).append((accrued,paid))
        opening=dict(reserves=k["reserves_open_proxy"],deposits=k["deposits_open"],
                     equity=k["equity_open"],insurer=insurance["custody_open"])
        closing=dict(reserves=k["reserves_close"],deposits=k["deposits_close"],
                     equity=k["equity_close"],insurer=insurance["custody_close"])
        try:
            self.book.trial(("NATIVE",year),opening,entries,closing)
            if not self.book.commit():
                raise ValueError("missing financial commit")
        except Exception:
            self.book.discard()
            raise
        self.rows.append(dict(year=year,free_liquidity_signed=fr,loan_liquidity_use=-new["d_free_liquidity"],
            repayment_liquidity_release=repay["d_free_liquidity"],repayment_reserve_effect=repay["d_reserves"],
            current_interest_in_fin_accrued=fsum(x[0] for x in earned),
            current_interest_in_fin_cash=fsum(x[1] for x in earned),
            current_interest_out_fin_accrued=fsum(x[0] for x in paid_out),
            current_interest_out_fin_cash=fsum(x[1] for x in paid_out),
            disaggregated_bank_profit=None,additional_incremental_interest_posted=0.,
            reserve_roll_residual=k["reserves_close"]-reserve,deposit_roll_residual=k["deposits_close"]-deposits,
            insurer_policy_status=policy, insurer_premium_cash=None,insurer_benefit_cash=None,
            insurer_maturity_cash=None,approved_hh=k["approved_hh"],approved_nfc=k["approved_nfc"],
            executed_hh=k["executed_hh"],executed_nfc=k["executed_nfc"],demand_hh=k["demand_hh"],demand_nfc=k["demand_nfc"],
            reserves_open=k["reserves_open_proxy"],reserves_close=k["reserves_close"],
            deposits_open=k["deposits_open"],deposits_close=k["deposits_close"],
            bank_cash_flow=k["bank_cash_flow"],equity_open=k["equity_open"],equity_close=k["equity_close"],
            retention=k["retention_for_equity"],provision=k["provision"],principal=k["principal_repaid"],
            legacy_deposit_net=k["legacy_deposit_net"], bonds_close=k["bonds_close"],dividends_cash=k["dividends_paid"],
            insurer_custody_open=insurance["custody_open"],insurer_custody_close=insurance["custody_close"],
            insurer_coupon=insurance["coupon_paid"],insurer_purchase=insurance["ins_actual"],
            net_interest_new=k["net_interest_new"],commits=1))
