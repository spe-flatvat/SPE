"""Predeclared contract and shared-clearing boundary checks."""
from copy import deepcopy
import os
import unittest
from unittest.mock import patch

from NativeROW import engine_step
from NativeROWFunding import Bond, available_claims, finish, prepare, service_legs
from RowCashTrace import observed_settler


def state(cash=20., row=10., claim=30., bonds=()):
    return dict(dep={"ROW": row, "HH": cash, "NFC": 3.},
                arrears=[dict(year=2038,payer="ROW",payee="NFC",item="exports",out=claim,amount=claim)],
                row_funding_bonds=bonds)


class FundingTests(unittest.TestCase):
    def order(self, mode, opening, financing=None, floor=0.):
        with patch.dict(os.environ, {"SPE_ROW_FUNDING": mode, "SPE_ROW_FUNDING_WISH": "15"}):
            return prepare(2039, opening, opening, financing or {"HH": 0.}, floor)

    def test_reserved_funds_removed_from_competing_payment_capacity(self):
        opening = state()
        trial, order = self.order("CASH", opening, {"HH": -4.}, 5.)
        self.assertEqual(order.reserve,11.)
        self.assertEqual(trial["dep"]["HH"],9.)
        self.assertEqual(opening["dep"]["HH"],20.)

    def test_existing_uses_and_future_financing(self):
        opening = state(cash=2.)
        _, order = self.order("CASH", opening, {"HH": 100.})
        self.assertEqual(order.reserve,2.)
        _, order = self.order("CASH", opening, {"HH": -2.})
        self.assertEqual(order.reserve,0.)

    def test_no_match_and_bank_unidentified(self):
        for mode, reason in (("NO_AGREEMENT","PRICE_NOT_AGREED"),("BANK_UNIDENTIFIED","UNIDENTIFIED")):
            opening = state()
            trial, order = self.order(mode, opening)
            self.assertEqual(order.reason,reason)
            self.assertEqual(order.reserve+order.agreement,0.)
            self.assertEqual(opening,trial)

    def test_financial_transactions_and_trial_discard(self):
        for mode, cash in (("CASH",15.),("IN_KIND",0.)):
            opening = state()
            trial, order = self.order(mode, opening)
            closing = deepcopy(trial)
            result = {"annual": {}}
            finance = {"ROW": 0.,"NFC": 0.,"HH": 0.}
            opening_copy = deepcopy(opening)
            finish(2039,order,opening,closing,result,finance)
            self.assertEqual(opening,opening_copy)
            self.assertEqual(closing["dep"]["HH"],20.-cash)
            self.assertEqual(closing["dep"]["NFC"],3.+cash)
            self.assertEqual(closing["dep"]["ROW"],10.)
            self.assertEqual(closing["arrears"][0]["out"],15.)
            self.assertEqual(closing["row_funding_bonds"][0].face,15.)
            self.assertEqual(sum(finance.values()),0.)
            self.assertEqual(result["row_funding"]["nfc_cash_credit"],cash)
            self.assertAlmostEqual(service_legs(2040,closing["row_funding_bonds"])["__ROW_OLD:BOND:coupon:0"][3],.45)

    def test_preexisting_assigned_face_excluded_and_unused_reservation_refunded(self):
        opening = state()
        trial, order = self.order("CASH", opening)
        closing = deepcopy(trial)
        closing["arrears"][0]["out"] = 12.
        closing["external_assignments"] = [dict(origin=2038,item="exports",owner="FIN",balance=9.)]
        result = {"annual": {}}
        finish(2039,order,opening,closing,result,{"ROW":0.,"NFC":0.,"HH":0.})
        self.assertEqual(result["row_funding"]["issue"],3.)
        self.assertEqual(result["row_funding"]["refund"],12.)
        self.assertEqual(available_claims(closing,2040)[0][1],0.)

    def test_contract_and_invoice_share_same_row_fce_capacity(self):
        from fce import Engine
        from fce_api import settle_year
        opening = state(row=4., bonds=(Bond(2034,"HH",10.,2.),))
        step = engine_step("PROPORTIONAL", observe=True)
        engine = type("TestEngine",(Engine,),{"step": step})
        settle = observed_settler(settle_year,engine)
        financing = {"ROW":0.,"HH":0.,"NFC":0.}
        closing, result = settle(opening,2039,[],financing,
            {"row_fin":False,"ss_scheme":False,"row_funding_service":service_legs(2039,opening["row_funding_bonds"])})
        self.assertAlmostEqual(result["row_bond_service"]["__ROW_OLD:BOND:coupon:0"],2.3)
        self.assertAlmostEqual(result["row_bond_service"]["__ROW_OLD:BOND:principal:0"],1.7)
        self.assertEqual(result["row_recovery_cash"],[])
        self.assertEqual(result["annual"]["bop_ca_financed"],0.)
        _, order = self.order("NO_AGREEMENT",opening)
        finish(2039,order,opening,closing,result,financing)
        self.assertAlmostEqual(closing["row_funding_bonds"][0].face,8.3)
        self.assertAlmostEqual(result["row_funding"]["principal_overdue"],8.3)

    def test_current_invoice_does_not_raise_opening_request(self):
        opening = state(claim=0.)
        opening["arrears"][0]["year"] = 2039
        opening["arrears"][0]["out"] = 1000.
        _, order = self.order("CASH",opening)
        self.assertEqual(order.request,0.)


if __name__ == "__main__":
    unittest.main()
