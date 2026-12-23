import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"Code"))
from NativeHHAsset import accept, quote


class AssetTrial(unittest.TestCase):
    def setUp(self):
        self.ledger = SimpleNamespace(year=2027, sector_acct={
            (2027, "HH"): {"fin:loan_repay": 5., "fin:loan_draw": 12.}})
        self.opening = {"dep": {"HH": 100.}}
        self.closing = {"dep": {"HH": 97.}}
        self.result = {"ledger": [
            (2027, "NFC", "HH", "wage", 80., 30.),
            (2027, "HH", "NFC", "consumption_incl_vat", 25., 25.),
            (2027, "HH", "FIN", "direct_loan_interest", 3., 2.),
            (2027, "HH", "GOV", "income_tax", 9., 9.),
        ], "repayments": [(2027, "HH", "GOV", "old_tax", 2026, 4.)]}
        self.row = {"HH_floor": 30., "HH_disposable": 80., "HH_consumption": 40.,
                    "HH_asset_scheduled_principal": 7.}
        self.plan = {"hh_actual": 0., "offer": 8.}

    def test_confirmed_cash_and_claim_reserves(self):
        d = quote(self.ledger, self.opening, self.closing, self.result, self.row, self.plan)
        self.assertEqual(d["cash_receipts"], 30.)
        self.assertEqual(d["principal_paid"], 5.)
        self.assertEqual(d["principal_due_identified"], 7.)
        self.assertEqual(d["investable"], 52.)
        self.assertIsNone(d["foreign_supply"])
        self.assertEqual(d["foreign_executed"], 0.)
        self.assertGreater(d["foreign_demand"], 0.)
        self.assertNotIn("hh_asset", self.result)

    def test_commit_rejects_overdraw_or_counterparty_mismatch(self):
        d = quote(self.ledger, self.opening, self.closing, self.result, self.row, self.plan)
        t = SimpleNamespace(cash_result={})
        self.assertEqual(accept(d, {"hh_deposit_transfer": 0.}, None, t, 2027)["bond_executed"], 0.)
        with self.assertRaisesRegex(ValueError, "settlement mismatch"):
            accept(d, {"hh_deposit_transfer": .5}, None, t, 2027)
        with self.assertRaisesRegex(ValueError, "exceeds confirmed funding"):
            accept(dict(d, bond_executed=1.), None, None, t, 2027)
        with self.assertRaisesRegex(ValueError, "deposit carry"):
            accept(d, None, dict(d, year=2026), t, 2027)


if __name__ == "__main__":
    unittest.main()
