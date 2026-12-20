"""Exercise the optional portfolio in the native screening function."""
import unittest

from NativeChoice import portfolio
from fin_credit import P0, Session, initial_state


class BankIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.x = dict(choice_mode="C1", bank_mode="L2A", external_actual=0.,
                      government_purchase=0., sold_actual=0., demand_nfc=6., demand_hh=4.,
                      external_demand=3., government_voluntary=2., bond_coupon=.00698,
                      hh_headroom=0., sale_limit=0., signed_operating_cash=1.,
                      signed_debt_room=5., debt_nfc_at_screen=10., debt_nfc_limit=15.)
        self.p = dict(P0)
        self.limits = dict(NFC=5., HH=4.)

    def choose(self, **changes):
        return portfolio(dict(self.x, **changes), self.p, 25., 10., 1., self.limits)

    def test_row_hurdle_preserves_request_and_other_priorities(self):
        fixed, _, _ = self.choose(bank_mode="")
        off, trace, meta = self.choose()
        row = next(r for r in trace if r["id"] == "ROW")
        self.assertEqual(row["requested"], 3.)
        self.assertEqual(off["ROW"], 0.)
        self.assertEqual(off["NFC"], fixed["NFC"])
        self.assertEqual([r["id"] for r in trace if r["id"] != "ROW"], ["NFC", "HH", "GOV"])
        self.assertAlmostEqual(sum(r["liq_used"] for r in trace) + meta["liquidity_after"], 1.)

    def test_signed_screen_and_scope(self):
        negative, _, meta = self.choose(bank_mode="L1", signed_operating_cash=-2.)
        self.assertEqual(negative["NFC"], 0.)
        self.assertEqual(meta["bank_screen"]["bank_nfc_screen_reason"], "REJECT_REPAYMENT_CAPACITY")
        self.assertGreater(negative["HH"], 0.)
        excess, _, meta = self.choose(bank_mode="L3", debt_nfc_at_screen=16., signed_debt_room=-1.)
        self.assertEqual(excess["NFC"], 0.)
        self.assertEqual(meta["bank_screen"]["bank_nfc_screen_reason"], "REJECT_OVER_LIMIT")
        positive, _, _ = self.choose(bank_mode="L1", signed_operating_cash=.2)
        self.assertAlmostEqual(positive["NFC"], 1.)

    def test_full_ranking_same_for_c1_and_c2(self):
        first, _, a = self.choose(bank_mode="L2B")
        second, _, b = self.choose(bank_mode="L2B", choice_mode="C2")
        self.assertEqual(first, second)
        self.assertEqual(a, b)

    def test_trial_discard_and_commit(self):
        trial = dict(d_loans_hh_exist=0., d_loans_nfc_exist=0., d_bonds_exist=0., d_deposits_exist=0.,
                     cash_net_fin=0., retention_fin=0., div_declared_fin=0., demand_hh=0.,
                     demand_nfc=5., hh_income=10., nfc_base=10., hh_funds=0., nfc_funds=0.)
        opening = initial_state(35., 10., 10., 0., 0., 0.)
        s = Session(self.p, opening)
        s.trial(2027, trial)
        s.discard()
        self.assertEqual(s.s, opening)
        outcome = s.trial(2027, trial)
        s.commit()
        self.assertEqual(s.s["loans_nfc"], 5.)
        self.assertEqual(outcome["deposits_created"], 5.)
        self.assertAlmostEqual(s.s["reserves"], 10.-self.p["leak"]*5.)
        with self.assertRaises(RuntimeError):
            s.trial(2027, trial)


if __name__ == "__main__":
    unittest.main(verbosity=2)
