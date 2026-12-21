from math import isclose
from FBroadening import medical_tax,filing,Allocation
from tax_policy import TaxLedger,input_tax_credit

for year,expected in [(2032,0),(2033,1),(2034,2),(2035,3)]:
    rows=[(year,'SS_MED','NFC','ss_inkind_market_purchases',100,63),
          (year,'SS_MED','ROW','ss_inkind_market_purchases_import_content',63,63),
          (year,'SS_LTC','NFC','ss_inkind_market_purchases',63,63)]
    gross,tax=medical_tax(year,rows)
    assert gross==63 and isclose(tax,expected,abs_tol=1e-12)
assert isclose(input_tax_credit(21,.05),1.)
assert input_tax_credit(21,.05,False)==0
assert filing(.5,1)==-.5
ledger=TaxLedger()
ledger.accrue('a','MED',21,21,0,.05)
try: ledger.accrue('a','MED',21,21,0,.05)
except ValueError: pass
else: raise AssertionError('duplicate tax')
a=Allocation()
zero=a.trial(2036,10,11,0,20,20,True)
assert zero['pool']==0
proposal=a.trial(2036,18,10,2,5,2,True)
assert proposal['pool']==6 and proposal['repayment']==2 and proposal['rebate']==2
assert proposal['deferred']==2
assert proposal['gov_deposit']+proposal['household_deposit']+proposal['bondholder_deposit']==0
a.discard(proposal)
assert a.trial(2036,18,10,2,5,2,True)==proposal
a.commit(proposal)
try: a.commit(proposal)
except ValueError: pass
else: raise AssertionError('duplicate distribution')
print('Medical phases, exclusions, input credit, refund claim, duplicate tax, zero and finite allocation, debt cap and trial/commit/discard PASS')
