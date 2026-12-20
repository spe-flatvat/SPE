"""Independent cash allocation and bilateral stock cases."""
import fce
from NativeROW import engine_step,servicing
from ext_sector import authorized_setoff, CurrencyBook, bop_identity, FlowRegister, Session

def run(mode):
    old=dict(year=2026,payer="ROW",payee="NFC",item="exports",out=3.,amount=3.)
    claims={2027:[("HH","ROW","consumption_incl_vat_import_content",10.),
                  ("ROW","NFC","exports",8.),("ROW","HH","property_income_from_abroad",8.)]}
    cls=type("NativeTest",(fce.Engine,),{"step":engine_step(mode)})
    engine=cls(claims,{2027:{}},{"HH":10.,"NFC":0.,"ROW":0.},fce.Opts(repay=True),arrears0=[old])
    engine.step(2027)
    assert abs(engine.dep["ROW"])<1e-9
    assert len(engine.repay_lines)==1 and abs(engine.repay_lines[0][-1]-3.)<1e-9
    result=dict(unpaid_lines=engine.lines,repayments=engine.repay_lines)
    lines=servicing(2027,dict(arrears=[old]),dict(arrears=engine.arrears),result)
    assert max(abs(q[-1]) for q in lines)<1e-9
    return [x[-1] for x in engine.ledger if x[1]=="ROW"]

for mode,expected in (("PROPORTIONAL",[3.5,3.5]),("TRADE",[7.,0.]),("INCOME",[0.,7.])):
    assert max(abs(a-b) for a,b in zip(run(mode),expected))<1e-9
assert authorized_setoff(10.,9.,True,True,False)==0.
assert bop_identity(3.,2.,4.)=={"eo":-1.}
try: CurrencyBook().exchange("ROW","JPY",1.,"FIN","UNIDENTIFIED",1.,contract=True,path=True)
except PermissionError: pass
else: raise AssertionError("unknown currency exchanged")
reg=FlowRegister()
reg.register("2027:distribution","noncash",1.)
try: reg.register("2027:distribution","cash",1.)
except RuntimeError: pass
else: raise AssertionError("reinvestment posted twice")
s=Session()
s.trial(2027,{})
s.discard()
assert not s.committed
print("PASS finite circular payment, ROW old priority, three allocations, bilingual counterpart roll, unsupported offset/FX, BOP signs, no duplication, discard")

old=dict(year=2026,payer="ROW",payee="NFC",item="exports",out=10.,amount=10.)
claims={2027:[("HH","ROW","consumption_incl_vat_import_content",10.),
              ("NFC","HH","wage",10.)]}
cls=type("AssignedBeforeClear",(fce.Engine,),{"step":engine_step("PROPORTIONAL")})
engine=cls(claims,{2027:{}},{"HH":10.,"NFC":0.,"ROW":0.},
           fce.Opts(repay=True,row_assignments=[dict(origin=2026,item="exports",owner="FIN",balance=10.)]),
           arrears0=[old])
engine.step(2027)
assert engine.dep["NFC"]==0. and engine.dep["FIN"]==10.
assert engine.repay_lines==[(2027,"ROW","NFC","exports",2026,10.)]
assert sum(x[-1] for x in engine.ledger if x[1]=="NFC")==0.
print("PASS assigned recovery is unavailable to the original seller in the circular solve")
