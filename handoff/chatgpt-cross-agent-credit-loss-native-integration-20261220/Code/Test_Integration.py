"""Independent composition tests for claims, issuer scope and provision."""
from collections import defaultdict
from types import SimpleNamespace
import unittest

from credit_loss import credit_capacity, pay_entries, writeoff
from NativeLoss import bond_postings, claims_roll, finance_provision, loan_roll, replacement_provision


class NativeLossTests(unittest.TestCase):
    def test_provision_is_delta_and_never_cash(self):
        first,private,balance=replacement_provision(100.,0.,10.,3.)
        self.assertEqual((first["equity_after"],first["cash_change"],private,balance),(92.,0.,5.,8.))
        again,_,_=replacement_provision(first["equity_after"],balance,10.,3.)
        self.assertEqual(again["equity_after"],92.)
        reverse,_,_=replacement_provision(92.,8.,0.,0.)
        self.assertEqual((reverse["equity_after"],reverse["cash_change"]),(100.,0.))
        self.assertEqual(credit_capacity(2.,3.,.25,.5)["capacity"],6.)

    def test_holder_roll_and_actual_recovery(self):
        def state(amount, assigned_amount):
            return dict(arrears=[dict(payer="ROW",payee="NFC",item="exports",year=2040,out=amount)],
                        external_assignments=[dict(owner="FIN",origin=2040,item="exports",balance=assigned_amount)])
        opening, closing=state(10.,6.),state(7.,3.)
        result=dict(unpaid_lines=[],repayments=[(2041,"ROW","FIN","assigned_external_principal",2040,3.)],
                    loss_assigned_recovery=[("ROW","FIN","exports",2040,3.)])
        rows=claims_roll(2041,opening,closing,result,"D2")
        fin=next(r for r in rows if r[2]=="FIN")
        self.assertEqual((fin[8],fin[12],fin[14]),(6.,3.,3.))
        self.assertAlmostEqual(finance_provision(closing),.9)
        result["repayments"]=[(2041,"ROW","NFC","assigned_external_principal",2040,3.)]
        with self.assertRaises(ValueError):
            claims_roll(2041,opening,closing,result,"D2")

    def test_bond_flow_is_issuer_posting_not_balance_plug(self):
        flow=defaultdict(float,{("GOV","BOND_L"):12.,("HH","BOND"):3.,("NFC","BOND"):2.})
        fake=SimpleNamespace(L=dict(GOV={},SS={},FIN={}),A=dict(HH={},NFC={},FIN={}),
                             _flow=flow,_reval=defaultdict(float))
        bond_postings(fake)
        self.assertEqual(flow["GOV","BOND"],12.)
        self.assertEqual(flow["FIN","BOND"],7.)
        self.assertEqual(flow["SS","BOND"],0.)

    def test_legal_extinction_and_settlement_are_paired(self):
        with self.assertRaises(ValueError):
            writeoff(10.,3.,7.,None,"NFC")
        x=writeoff(10.,3.,7.,"artificial written settlement","NFC")
        self.assertEqual((x["creditor_claim_after"],x["debtor_liability_after"],x["loss_realised"]),(3.,3.,4.))
        movements=pay_entries(2.,"FIN","NFC")
        self.assertEqual(movements[0][-1]+movements[1][-1],0.)
        self.assertEqual(movements[2][-1],movements[3][-1])

    def test_unknown_maturity_and_risk_survive(self):
        model=SimpleNamespace(_open={("HH","LOAN"):(0.,6.),("NFC","LOAN"):(0.,8.)},
                              L={"HH":{"LOAN":6.},"NFC":{"LOAN":8.}},
                              sector_acct={(2026,"HH"):{},(2026,"NFC"):{}})
        rows=loan_roll(2026,model,{},{},{},"D2")
        self.assertEqual([r[4:6] for r in rows],[("UNKNOWN","UNKNOWN")]*2)
        self.assertEqual([r[16] for r in rows],["UNIDENTIFIED"]*2)


if __name__=="__main__":
    unittest.main(verbosity=2)
