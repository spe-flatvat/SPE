"""Small adapter tests for S1 isolation and S3a transaction conservation."""
import csv
from math import fsum,isclose
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0,str(Path(sys.argv[1])))
from NativeAnchorTransfer import AnchorFormation, GOV_IN, GOV_OUT, WAGE, EMP, DEM

source=[
 (*GOV_OUT,100.),(*GOV_IN,15.),(*WAGE,200.),(*EMP,25.),(*DEM,240.),
 ("UNID","SS","imputed_contribution_unclassified_payer",5.),
 ("NFC","GOV","corporate_tax",20.),("FIN","GOV","gg_interest_received",2.)
]
shares={"government_sales_unidentified_payer":.5,
        "government_other_transfer_unidentified_payer":.3}

def cash_net(items):
    return fsum(x[3] for x in items if x[1]=="UNID")-fsum(x[3] for x in items if x[0]=="UNID")

s1=AnchorFormation(0.,0.,.2,14.,shares)
scheduled,tx,trace=s1.prepare(source)
assert cash_net(scheduled)==cash_net(source)
assert trace["non_tax_original"]==15. and isclose(trace["non_tax_residual"],3.8)
assert tx.L.years=={}
tx.discard()
assert tx.L.years=={}

joint=AnchorFormation(33.,25.,.2,14.,shares)
scheduled,tx,trace=joint.prepare(source)
assert isclose(trace["identified_demand"],33.*225./230.+20.)
assert isclose(trace["anchor_demand_residual"]+trace["identified_demand"],240.)
assert isclose(cash_net(scheduled)-cash_net(source),0.)  # includes the offset noncash demand row
assert ('NFC','GOV','corporate_tax',20.) in scheduled
assert ('FIN','GOV','gg_interest_received',2.) in scheduled
joint.accept(tx,trace)
try:
    joint.prepare(source)
except ValueError:
    pass
else:
    raise AssertionError("duplicate anchor should be blocked")
try:
    AnchorFormation(230.,500.,0.,14.,shares).prepare(source)
except ValueError:
    pass
else:
    raise AssertionError("inadequate budget should be rejected")
print("PASS isolated S1 conservation, S3a demand overlap, original tax and interest, discard, duplicate, budget gate")
