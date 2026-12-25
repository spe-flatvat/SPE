"""Unit test of the EXISTING recovery path (patched FCE step) for tax claims, on synthetic data only (not a model result).
test_recovery.py STAGE FCE_CODE_DIR"""
import sys, os
sys.path.insert(0, sys.argv[1]); sys.path.append(sys.argv[2])
for k in ("SPE_PERSONAL_TAX",): os.environ.pop(k, None)
import fce
from NativeROW import engine_step
import TaxSettlement as ts

step = engine_step("PROPORTIONAL")
res = []
def ok(n, b, v=""): res.append(bool(b)); print("PASS" if b else "FAIL", n, v)
def line(y, payee, item, x, payer="NFC"): return dict(year=y, payer=payer, payee=payee, item=item, amount=x, out=x)
def run(cash, arrears, claims=()):
    e = fce.Engine({2040: list(claims)}, {2040: {}}, {"NFC": cash, "GOV": 0.0}, fce.Opts(repay=True), arrears0=arrears)
    before = [dict(x) for x in e.arrears]; step(e, 2040)
    reg = ts.Register("SQ", before); reg.accept(2040, dict(ledger=e.ledger, repayments=e.repay_lines), e.arrears)
    return e, {(r["receiver"], r["item"], r["origin_year"]): r for r in reg.rows}
two = [line(2038, "GOV", "consumption_tax", 4.0), line(2037, "GOV", "consumption_tax", 3.0)]
e, r = run(10.0, two)
ok("U1 free cash: both tax claims recovered, GOV deposit rises by the same amount", abs(e.dep["GOV"] - 7) < 1e-12 and abs(e.dep["NFC"] - 3) < 1e-12, f"GOV {e.dep['GOV']}, NFC {e.dep['NFC']}")
e, r = run(0.0, two); ok("U2 no cash: nothing recovered, claims unchanged", e.dep["GOV"] == 0 and sum(x["out"] for x in e.arrears) == 7)
e, r = run(5.0, two)
ok("U3 partial cash: oldest origin year first", abs(r["GOV", "consumption_tax", 2037]["prior_recovery"] - 3) < 1e-12 and abs(r["GOV", "consumption_tax", 2038]["prior_recovery"] - 2) < 1e-12)
ok("U4 register closes, nothing extinguished", all(abs(x["extinguished"]) < 1e-12 for x in r.values()))
e, r = run(10.0, two); n = e.dep["GOV"]; e.cy[2041] = []; e.fin[2041] = {}; step(e, 2041)
ok("U5 no double recovery in the following year", e.dep["GOV"] == n)
e, r = run(5.0, [line(2037, "GOV", "consumption_tax", 4.0)], [("NFC", "HH", "wage", 5.0)])
ok("U6 current claims are paid before old tax claims (existing order)", r["GOV", "consumption_tax", 2037]["prior_recovery"] == 0 and e.dep["GOV"] == 0)
e, r = run(3.0, [line(2037, "GOV", "consumption_tax", 4.0), line(2037, "CLR", "other_current_transfers_paid", 2.0)])
ok("U7 same origin year: order is by receiver name (CLR before GOV), existing and uncalibrated", abs(r["GOV", "consumption_tax", 2037]["prior_recovery"] - 1) < 1e-12, f"tax recovered {r['GOV', 'consumption_tax', 2037]['prior_recovery']}")
print("TOTAL", sum(res), "/", len(res))
