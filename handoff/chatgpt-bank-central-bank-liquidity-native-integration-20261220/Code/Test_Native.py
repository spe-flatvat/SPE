import unittest

from NativeLiquidity import cash_components, facility, repay
from claude_cb_liquidity import loan_entries, market_sale_entries, payment_entries


class Settlement(unittest.TestCase):
    def test_deposit_created_without_reserves(self):
        entries = loan_entries(8,"BANK","NFC")
        self.assertEqual(sum(a for _,i,s,a in entries if i=="DEP" and s=="L"),8)
        self.assertFalse(any(i=="RES" for _,i,_,_ in entries))

    def test_fin_internal_elimination(self):
        entries=payment_entries(9,"A","B","NFC","HH")
        self.assertEqual(sum(a for _,i,_,a in entries if i=="RES"),0)
        self.assertEqual(sum(a for _,i,s,a in entries if i=="DEP" and s=="L"),0)

    def test_bond_sale_settlement(self):
        customer=market_sale_entries(3,"A","HH")
        bank=market_sale_entries(3,"A","B",False,"B")
        self.assertFalse(any(i=="RES" for _,i,_,_ in customer))
        self.assertEqual(sum(a for _,i,s,a in customer if i=="DEP" and s=="L"),-3)
        self.assertEqual([a for _,i,_,a in bank if i=="RES"],[-3,3])

    def test_eligibility_and_entry_mirror(self):
        lot=dict(id="JGB1",face=100.,haircut=.04,pledged=16.,eligible=True)
        terms=dict(confirmed=True,days=30,rate=.015,award=100.,collateral=[lot])
        funded=facility(90,terms)
        self.assertEqual(funded["approved"],80)
        self.assertEqual(funded["locked"],{"JGB1":80})
        self.assertEqual(facility(90,None)["approved"],0)
        self.assertEqual(len(funded["entries"]),4)
        with self.assertRaises(ValueError):
            facility(90,dict(terms,collateral=[lot, lot]))

    def test_repayment_and_interest(self):
        with self.assertRaises(ValueError):
            repay(8,1,8)
        entries=repay(8,1,9)
        self.assertEqual(sum(a for s,i,_,a in entries if s=="BANK" and i=="RES"),-9)
        self.assertEqual(sum(a for s,i,_,a in entries if s=="BOJ" and i=="RES"),-9)

    def test_distinct_current_and_prior(self):
        current=[(2048,"FIN","HH","dividend",8.,2.),(2048,"GOV","FIN","coupon",10.,7.)]
        old=[(2048,"FIN","HH","dividend",2047,3.),(2048,"ROW","FIN","assigned_claim",2047,4.)]
        flow=cash_components(dict(ledger=current,repayments=old),4.,{"BOJ":(5.,2.)},1.)
        self.assertEqual(sum(flow.values()),1.)
        self.assertEqual(flow["CURRENT","HH","dividend"],-2.)
        self.assertEqual(flow["PRIOR","HH","dividend"],-3.)


if __name__=="__main__":
    unittest.main(verbosity=2)
