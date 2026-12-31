"""Trace accepted intraperiod information sets without altering the native map."""
from collections import defaultdict
from math import fsum, isclose
import os

from timing import screen_dependence

TOL = 1e-8
WINDOW = range(2027, 2056) if os.getenv("SPE_ROW_CASH_TRACE") == "1" else range(2039, 2044)
ENABLED = os.getenv("SPE_TIMING_TRACE", "") == "1"


def receipt_class(payer, item):
    if item.startswith(("capex_purchase", "investment", "housing_investment")):
        return "INVESTMENT"
    if payer == "ROW" and item == "exports":
        return "EXPORT"
    if item.startswith(("consumption_incl_vat", "patient_charge_within_consumption")):
        return "CONSUMPTION"
    if payer == "GOV" and item.startswith(("gov_supplies", "gov_goods_services")):
        return "GOVERNMENT_SUPPLIES"
    return "UNIDENTIFIED_OR_OTHER"


class Timing:
    def __init__(self):
        self.years = set()
        self.rows = []
        self.sources = []

    def accept(self, year, credit, row, result, opening, closing, repayment_bridge=None):
        if year not in WINDOW:
            return
        if year in self.years:
            raise ValueError("duplicate accepted year")
        totals = defaultdict(list)
        incoming = []
        for seq, (y, payer, payee, item, accrued, paid) in enumerate(result["ledger"],1):
            if y != year or "NFC" not in (payer,payee):
                continue
            if not 0. <= paid <= accrued + TOL:
                raise ValueError("invalid accepted cash invoice")
            group = receipt_class(payer, item) if payee=="NFC" else "NFC_DISBURSEMENT"
            if payee=="NFC":
                totals[group].append(paid)
            incoming.append(dict(year=year,stage="ACCEPTED_CASH_SETTLEMENT",settlement_row=seq,payer=payer,payee=payee,
                                 item=item,source=group,accrued=accrued,paid=paid))
        receipts = {key.lower()+"_nfc_cash": fsum(v) for key,v in totals.items()}
        r = credit
        reserve_open, dep_open = r["reserves_open_proxy"], r["deposits_open"]
        liq, leak = r["liq_min_parameter"],r["leakage_parameter"]
        screen = screen_dependence(reserve_open,dep_open,r["proxy_at_screen"],r["deposits_at_screen"],liq)
        open_free,screen_before_restrictions = screen["free_open"],screen["free_screen"]
        if not isclose(fsum(receipts.values()),fsum(x["paid"] for x in incoming if x["payee"]=="NFC"),rel_tol=0.,abs_tol=TOL):
            raise ValueError("receipt classification not exhaustive")
        due = r["scheduled_nfc"]+r["opening_due_nfc"]
        if r["principal_nfc"]>due+TOL or r["principal_nfc"]>r["repayment_funds_nfc"]+TOL:
            raise ValueError("principal exceeded due or funds")
        if repayment_bridge is not None:
            closing_book, principal_guess, new_and_legacy_draw, *year_end = repayment_bridge
            excluded_close = year_end[0] if year_end else 0.
            add_back_capital = year_end[1] if len(year_end) > 1 else 0.
            reconstructed = max(0., closing_book + principal_guess - new_and_legacy_draw - excluded_close + add_back_capital)
            import os   # M24an (default OFF): the same cash-ledger limit is applied to the reconstruction
            if os.getenv("SPE_NFC_PRINCIPAL"):
                reconstructed = min(reconstructed, max(0., row["credit_paid_nfc"] + result["nfc_settlement_funding"]))
            import NativePayPolicy   # M24aq: the reconstruction follows the same junior-principal rule as the repayment funds
            if "PRINCIPAL_JUNIOR" in NativePayPolicy.orders():
                reconstructed = max(0., reconstructed - NativePayPolicy.unpaid_before_principal(result["ledger"]))
            if not isclose(reconstructed,r["repayment_funds_nfc"],rel_tol=0.,abs_tol=TOL):
                raise ValueError(("R2 funds reconstruction",year,reconstructed,r["repayment_funds_nfc"]))
            repayment = dict(r2_deposit_at_evaluation=closing_book,r2_add_back_principal=principal_guess,
                             r2_excluded_gross_loan_draw=new_and_legacy_draw,r2_reconstructed_funds=reconstructed)
            if len(year_end) > 1:
                repayment["r2_candidate_a_paid_capital_addback"] = add_back_capital
            if year_end:
                repayment["r2_excluded_year_end_row_settlement"] = excluded_close
        else:
            repayment = {}
        self.rows.append(dict(year=year,status="ACCEPTED_AT_YEAR_CLOSE",
            opening_nfc_deposit=opening["dep"]["NFC"],closing_nfc_deposit=closing["dep"]["NFC"],
            opening_reserve_proxy=reserve_open,opening_bank_deposits=dep_open,opening_free_liquidity=open_free,
            opening_capacity_shadow=max(0.,open_free)/(liq+leak),
            screen_same_year_free_liquidity_change=screen["flow_part"],
            contract_installment_nfc=r["scheduled_nfc"],contract_total_due_nfc=due,
            repayment_funds_nfc=r["repayment_funds_nfc"],principal_paid_nfc=r["principal_nfc"],
            prior_overdue_nfc=r["opening_due_nfc"],
            closing_overdue_nfc=r["arrears_nfc_close"],screen_reserve_proxy=r["proxy_at_screen"],
            screen_bank_deposits=r["deposits_at_screen"],screen_encumbrance=r["proxy_encumbered"],
            screen_free_before_restrictions=screen_before_restrictions,
            screen_signed_liquidity=r["signed_liquidity_at_screen"],screen_capacity_nfc=r["cap_liquidity"],
            liquidity_ratio=liq,leakage_parameter=leak,
            screen_reserve_delta=r["proxy_at_screen"]-reserve_open,screen_deposit_delta=r["deposits_at_screen"]-dep_open,
            closing_reserve_proxy=r["reserves_close"],closing_bank_deposits=r["deposits_close"],
            expected_operating_cash=None,ex_ante_sales_forecast=None,ex_ante_investment_plan=None,
            trial_operating_cash_at_accepted_point=row.get("D_nfc_operating_cash_raw"),
            contemporaneous_investment=row.get("I_firm"),credit_requested=r["demand_nfc"],
            credit_approved=r["approved_nfc"],credit_executed=r["executed_nfc"],
            nfc_invoice_receipts=fsum(x["paid"] for x in incoming if x["payee"]=="NFC"),
            nfc_invoice_disbursements=fsum(x["paid"] for x in incoming if x["payer"]=="NFC"),**repayment,**receipts))
        if "row_recovery_cash" in result:
            from RowCashTrace import summary
            self.rows[-1].update(summary(result, opening, closing))
        self.sources.extend(incoming)
        self.years.add(year)
