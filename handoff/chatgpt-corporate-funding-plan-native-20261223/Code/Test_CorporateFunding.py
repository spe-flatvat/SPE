"""Predetermined model-trillion examples for the common funding budget."""
import unittest
from copy import deepcopy

from CorporateFunding import plan


class PlanTests(unittest.TestCase):
    def run_plan(self, **changes):
        base = dict(opening=70., restricted=5., floor=30., commitments=20., operating_cash=10.,
                    maintenance=25., expansion=15., legacy_room=3., approval=7.)
        return plan(**(base | changes))

    def test_credit_gap_and_approved_shortfall(self):
        r = self.run_plan()
        self.assertEqual(r["opening_discretionary"],35.)
        self.assertEqual(r["investment_self_funds"],25.)
        self.assertEqual(r["credit_request"],12.)
        self.assertEqual(r["investment_budget"],35.)

    def test_restricted_and_competing_claims(self):
        r = self.run_plan(restricted=15., commitments=25.)
        self.assertEqual(r["opening_discretionary"],25.)
        self.assertEqual(r["investment_self_funds"],10.)
        self.assertEqual(r["credit_request"],27.)
        self.assertEqual(r["investment_budget"],20.)

    def test_operating_deficit_consumes_discretionary_cash(self):
        r = self.run_plan(operating_cash=-10.)
        self.assertEqual(r["investment_self_funds"],5.)
        self.assertEqual(r["credit_request"],32.)

    def test_prior_uses_shortfall_is_visible(self):
        r = self.run_plan(opening=20., operating_cash=10.)
        self.assertEqual(r["investment_self_funds"],0.)
        self.assertEqual(r["unfunded_prior_uses"],10.)

    def test_no_forced_borrowing_or_investment(self):
        r = self.run_plan(opening=90., approval=100.)
        self.assertEqual(r["credit_request"],0.)
        self.assertEqual(r["investment_budget"],48.)
        self.assertGreater(r["investment_budget"],r["maintenance_demand"]+r["expansion_demand"])

    def test_year_end_cash_enters_only_as_next_open(self):
        prior = self.run_plan()
        for transfer in (0., 15.):
            self.assertEqual(self.run_plan(),prior)
            self.assertEqual(self.run_plan(opening=70.+transfer)["investment_self_funds"],25.+transfer)

    def test_trial_discard_does_not_change_opening(self):
        opening = dict(opening=70., restricted=5.)
        old = deepcopy(opening)
        self.run_plan(**opening, approval=0.)
        chosen = self.run_plan(**opening,approval=7.)
        self.assertEqual(opening,old)
        self.assertEqual(chosen,self.run_plan())


if __name__ == "__main__":
    unittest.main()
