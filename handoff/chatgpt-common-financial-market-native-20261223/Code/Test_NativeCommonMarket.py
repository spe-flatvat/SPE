import copy
import os
import unittest
from unittest.mock import patch

from NativeGov import clear
from NativeCommonMarket import targets


class NativeMarketTests(unittest.TestCase):
    def setUp(self):
        self.plan = dict(offer=20., net_need=25., hh_actual=3., nfc_actual=2., fin_actual=4., ins_actual=1.)

    def test_finite_supply_and_bank_quote(self):
        self.assertEqual(targets(self.plan, 50., 15., 6., 13., 4.), (10., 6., 4.))
        self.assertEqual(targets(self.plan, 2., 4., 1., 3., 0.), (2., 1., 0.))

    def test_native_commit_ledger_has_only_one_issue(self):
        with patch.dict(os.environ, {"SPE_COMMON_FINANCIAL_MARKET":"ON"}):
            fin, hh, nfc, trace, entries = clear(self.plan, 5., 4., 3., 2., 2.)
        self.assertEqual((fin,hh,nfc),(5.,3.,2.))
        self.assertEqual(trace["settled"],10.)
        self.assertEqual(trace["common_issue_unplaced"],10.)
        self.assertEqual(trace["unraised"],15.)
        self.assertEqual(sum(x[3] for x in entries if x[:3]==("GOV","BOND","L")),10.)
        self.assertEqual(sum(x[3] for x in entries if x[:3]==("FIN","DEP","L")),4.)

    def test_discarded_trial_has_no_effect(self):
        snapshot=copy.deepcopy(self.plan)
        with patch.dict(os.environ, {"SPE_COMMON_FINANCIAL_MARKET":"ON"}):
            chosen=clear(self.plan, 5., 4., 3., 2., 2.)
            clear(self.plan, 0., 0., 0., 0., 0.)
            self.assertEqual(clear(self.plan, 5., 4., 3., 2., 2.),chosen)
        self.assertEqual(self.plan,snapshot)

    def test_no_purchase_from_unapproved_bank_or_unfunded_household(self):
        self.assertEqual(targets(self.plan, 0., 100., 0., 100., 0.), (0.,0.,0.))


if __name__=="__main__":
    unittest.main()
