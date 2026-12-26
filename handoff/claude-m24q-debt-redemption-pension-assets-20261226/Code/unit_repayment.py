"""Unit test of the M24q extra redemption (nonzero path never occurs in the 30-year runs).  unit_repayment.py STAGE_DIR LEDGER_CODE_DIR"""
import csv, sys
sys.path[:0] = sys.argv[1:3]
from spe_agents.ledger import Ledger, SECTORS
from NativeDebtRoll import post_redemption
from NativeRebate import Rebate
import os, inspect
out = []
def chk(i, d, ok, v): out.append([i, d, "PASS" if ok else "FAIL", v])
def fresh(gov_cash):
    L = Ledger.__new__(Ledger)
    from collections import defaultdict
    L.year = 2040; L.A = {s: defaultdict(float) for s in SECTORS}; L.L = {s: defaultdict(float) for s in SECTORS}
    L._flow = defaultdict(float); L.sector_acct = defaultdict(lambda: defaultdict(float))
    L.L["GOV"]["BOND"] = 1000.0; L.A["HH"]["BOND"] = 50.0; L.A["NFC"]["BOND"] = 10.0; L.A["GOV"]["DEP"] = gov_cash
    return L
for i, q, cash, want in (("U1", 30.0, 100.0, 30.0), ("U2", 30.0, 12.0, 12.0), ("U3", 30.0, 0.0, 0.0), ("U4", 30.0, -5.0, 0.0), ("U5", 2000.0, 5000.0, 1000.0), ("U6", 0.0, 100.0, 0.0)):
    L = fresh(cash); pay = post_redemption(L, q); paid = sum(pay.values())
    ok = abs(paid - want) < 1e-9 and abs(L.L["GOV"]["BOND"] - (1000.0 - want)) < 1e-9 and abs(L.A["GOV"]["DEP"] - (cash - want)) < 1e-9
    others = L.A["HH"]["BOND"] + L.A["NFC"]["BOND"]
    ok = ok and abs((L.A["HH"]["DEP"] + L.A["NFC"]["DEP"]) - (60.0 - others)) < 1e-9
    if want: ok = ok and abs(pay["HH"] / paid - 0.05) < 1e-9 and abs(pay["FIN"] / paid - 0.94) < 1e-9
    chk(i, f"redeem request {q}, government cash {cash}: paid = min(request, cash, stock), pro rata, no forced payment", ok, f"paid {paid:.6g}")
os.environ.update(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL", SPE_F_REBATE_TEST_POOL="10", SPE_F_REPAY="ON")
for i, cash, reb, rep in (("U7", 20.0, 5.0, 5.0), ("U8", 7.0, 5.0, 2.0), ("U9", 3.0, 3.0, 0.0), ("U10", -1.0, 0.0, 0.0)):
    R = Rebate("F"); paid = R.amount(2040, cash)
    chk(i, f"pool 10, cash {cash}: rebate first (unchanged), repayment from the remainder only", abs(paid - reb) < 1e-9 and abs(R.repay_due - rep) < 1e-9 and paid + R.repay_due <= max(0.0, cash) + 1e-9, f"rebate {paid:.6g}, repayment {R.repay_due:.6g}")
os.environ["SPE_F_REPAY"] = ""; R = Rebate("F"); R.amount(2040, 20.0)
chk("U11", "SPE_F_REPAY unset: no repayment", R.repay_due == 0.0 and "repayment_paid" not in R.rows[-1], "0")
w = csv.writer(sys.stdout, lineterminator="\n"); w.writerow(["id", "check", "status", "value"]); w.writerows(out)
