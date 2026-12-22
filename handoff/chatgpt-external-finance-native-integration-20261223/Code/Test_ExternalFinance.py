"""Controlled connection checks for the accepted-trial holder journal."""
import unittest
from copy import deepcopy

from ExternalFinance import accepted
from expect import FutureInformation, InfoSet


def state(face, hh):
    return dict(dep={"ROW": 5., "HH": 10., "NFC": 3.},
                arrears=[dict(payer="ROW", payee="NFC", item="exports", year=2039, out=face)],
                external_assignments=[dict(item="exports", origin=2039, owner="HH", balance=hh)])


class AcceptedTests(unittest.TestCase):
    def setUp(self):
        self.opening = state(10., 3.)
        self.closing = state(8., 1.)
        self.closing["arrears"].append(
            dict(payer="ROW", payee="NFC", item="exports", year=2040, out=2.))
        self.closing["external_assignments"].append(
            dict(item="exports", origin=2040, owner="FIN", balance=1.))
        self.result = dict(
            ledger=[(2040, "ROW", "NFC", "exports", 5., 3.)],
            row_recovery_cash=[(2040, "ROW", "HH", "exports", 2039, 2.)],
            external_acquisitions=[dict(claim="2040:ROW:NFC:exports", owner="FIN", acquired=1.)],
        )

    def evaluate(self):
        return accepted(2040, dict(demand_nfc=4., approved_nfc=2.), dict(I_firm=5.),
                        self.result, self.opening, self.closing)

    def test_actual_holder_and_vintage(self):
        annual, lines = self.evaluate()
        indexed = {(r["vintage"], r["holder"]): r for r in lines}
        self.assertEqual(indexed[2039, "HH"]["old_cash"], 2.)
        self.assertEqual(indexed[2040, "FIN"]["closing"], 1.)
        self.assertEqual(annual["current_export_cash"], 3.)
        self.assertEqual(annual["closing_export_claim"], 10.)
        self.assertTrue(all(r["residual"] == 0. for r in lines))

    def test_duplicate_transfer_rejected(self):
        self.result["external_acquisitions"] *= 2
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_outstanding_claim_cannot_be_used_twice(self):
        self.closing["external_assignments"][0]["balance"] = 9.
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_failed_trial_leaves_committed_inputs_unchanged(self):
        opening, closing, result = deepcopy((self.opening, self.closing, self.result))
        self.assertEqual(self.evaluate(), self.evaluate())
        self.assertEqual((self.opening, self.closing, self.result), (opening, closing, result))

    def test_future_cash_is_unavailable_to_screen(self):
        for future in (0., 100.):
            info = InfoSet()
            info.put("cash", future, "SETTLE")
            with self.assertRaises(FutureInformation):
                info.read("cash", "SCREEN")


if __name__ == "__main__":
    unittest.main()
