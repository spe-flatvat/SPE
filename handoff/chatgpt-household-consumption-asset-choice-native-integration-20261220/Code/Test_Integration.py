import os
import unittest
from unittest.mock import patch

from NativeHousehold import P, consumption, current_cash, primary
from household import bond_sale, assert_unique, buy_entries, Session


class NativeHouseholdTests(unittest.TestCase):
    def test_income_decline_uses_finite_pools(self):
        state = {}
        consumption(state, 100., 0., 0., 0., .8, 0.)
        target, financed, cash, audit = consumption(state, 0., 0., 12., 3., .8, 25.)
        self.assertAlmostEqual(target, 30.)
        self.assertEqual((financed, cash), (9., 9.))
        self.assertAlmostEqual(audit["HH_native_unmet"], 21.)
        self.assertEqual(audit["HH_native_sale_reason"], "NO_BUYER")
        self.assertEqual(audit["HH_native_draw_bond"], 0.)

    def test_maturity_and_sale_constraints(self):
        self.assertEqual(P["unidentified_household_redemption"], 0)
        self.assertEqual(bond_sale(10., 7., 5., 1.)["executed"], 5.)
        self.assertEqual(bond_sale(10., 7., 0., 1.)["executed"], 0.)

    def test_hurdle_and_market_constraints(self):
        good = primary(500., 100., 0., 2., 1.)
        self.assertGreater(good["wish"], 2.)
        self.assertEqual((good["approved"],good["executed"]),(2.,1.))
        self.assertEqual(primary(500.,100.,200.,200.,200.)["wish"],0.)
        with patch.dict(P, {"deposit_model_rate":.01}):
            self.assertEqual(primary(500.,100.,0.,200.,200.)["wish"],0.)

    def test_coupon_keeps_found_legs_only_when_enabled(self):
        from AssetIncome import match_government_coupon
        claims = [("GOV","FIN","gg_interest_paid",10.),
                  ("FIN","CLR","property_income_paid",8.),
                  ("CLR","HH","property_income_received",7.),
                  ("GOV","HH","gg_interest_direct_holder",2.)]
        for mode,expected in (("",1.),("HBOOK",3.)):
            with patch.dict(os.environ, {"SPE_HOUSEHOLD": mode}):
                result,_ = match_government_coupon(claims,{"HH":10.},100.)
                amounts = {(p,q,k):v for p,q,k,v in result}
                self.assertEqual(amounts["GOV","HH","gg_interest_direct_holder"],expected)
                self.assertEqual(amounts["GOV","FIN","gg_interest_paid"],9.)

    def test_settled_income_and_corresponding_purchase_entries(self):
        rows=[(2040,"NFC","HH","wage",20.,7.),(2040,"HH","GOV","income_tax",2.,2.),
              (2040,"HH","NFC","consumption_incl_vat",4.,4.)]
        self.assertEqual(current_cash(rows),5.)
        lines=buy_entries(3.,"HH","GOV")
        self.assertEqual(lines[0][-1]+lines[1][-1],0.)
        self.assertEqual(lines[2][-1],lines[3][-1])
        with self.assertRaises(RuntimeError):
            assert_unique(["purchase","purchase"])
        state=Session(True)
        state.trial(2027,{})
        self.assertTrue(state.commit() is not False)
        state.trial(2027,{})
        with self.assertRaises(RuntimeError):
            state.commit()


if __name__ == "__main__":
    unittest.main(verbosity=2)
