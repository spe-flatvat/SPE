from math import isclose
from types import SimpleNamespace
from ConvergenceTrace import names, evaluate_same, zero_face

class Cases:
    def __init__(self):
        self.rows = []
    def write(self, **entry):
        self.rows.append(entry)

def evaluate(x,w):
    session._t = "discard"
    credit=dict(binding="synthetic",scheduled_nfc=10.,opening_due_nfc=0.,
                repayment_funds_nfc=4.,principal_nfc=4.,approved_nfc=0.,demand_nfc=1.,
                cap_liquidity=0.,cap_borrower_nfc=1.)
    return dict(errors=[2.-x[0]],losses={"domestic_orders":0.},latent=3.,d=1.,capacity=2.,
                row={"I_firm":1.,"F_repl_wanted":4.,"F_exp_wanted":2.},
                trial=SimpleNamespace(sh_bus=1.),credit_result=credit)

session=SimpleNamespace(_t="original")
assert names(False)[13]=="credit_repay_nfc" and len(names(False))==28
assert names(True)[13]=="credit_repay_nfc" and len(names(True))==29
error,book=evaluate_same(evaluate,[1.,0.],session)
assert error.tolist()==[1.,0.] and session._t=="original"
trace=Cases()
point=zero_face(evaluate,[1.,0.],session,1e-8,trace)
assert isclose(point[0],2.) and point[1]==0.
assert trace.rows[-1]["status"]=="RECHECK_IN_NATIVE" and session._t=="original"
print("PASS residual naming, active-face candidate and transactional trial restore")
