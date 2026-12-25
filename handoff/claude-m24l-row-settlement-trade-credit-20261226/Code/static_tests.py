"""M24l static tests on SYNTHETIC data (not model results).  static_tests.py STAGE  (from the delivery root)."""
import inspect, math, os, sys
import pandas as pd
sys.path.insert(0, sys.argv[1])
import RowSettlement as rs
from ext_sector import settle_by_priority
out = []
def ok(i, d, b, v=""): out.append([i, d, "PASS" if b else "FAIL", v]); print(out[-1][2], i, d, v)
def refused(env, fn):
    old = dict(os.environ); os.environ.update(env)
    try: fn(); return False
    except ValueError: return True
    finally: os.environ.clear(); os.environ.update(old)
ok("S1", "switches default OFF", rs.credit_years() is None and rs.alloc() == "")
ok("S2", "bad switch values refused", all((refused({"SPE_EXPORT_CREDIT_YEARS": "0"}, rs.credit_years), refused({"SPE_EXPORT_CREDIT_YEARS": "inf"}, rs.credit_years), refused({"SPE_ROW_ALLOC": "ALL"}, rs.alloc))))
ok("T1", "within the credit line the order is delivered in full", rs.credit_limited(150., 0., 1.) == 150.)
ok("T2", "delivery = k*order - opening claims", rs.credit_limited(150., 80., 1.) == 70.)
ok("T3", "claims beyond the line -> no delivery, never negative, claims kept", rs.credit_limited(150., 900., 1.) == 0.)
E = 0.; hist = []
for t in range(60):
    x = rs.credit_limited(150., E, 1.); E += x - (60. if E + x >= 60. else E + x); hist.append(x)
ok("T4", "with constant collections deliveries settle at the collections (no cycle)", all(abs(v - 60.) < 1e-9 for v in hist[5:]), f"last {hist[-1]}")
ok("T5", "opening information only", list(inspect.signature(rs.credit_limited).parameters) == ["order", "open_claims", "k"])
st = dict(arrears=[dict(payer="ROW", payee="NFC", item="exports", out=50.), dict(payer="ROW", payee="CLR", item="x", out=9.)], external_assignments=[dict(item="exports", owner="FIN", balance=20.)])
ok("T6", "exposure = NFC-held export claims (sold claims excluded)", rs.exposure(st) == 30.)
cur = {"trade_export": 80., "primary_income": 40.}; old = [("a", 100.), ("b", 50.)]
c, r, cu, o = rs.current_first(150., 5., 10., cur, "proportional", old, settle_by_priority)
tot = c + r + sum(cu.values()) + sum(v for _, v in o)
ok("A1", "current first: coupon, redemption, current in full, then oldest claim; no more than the pool",
   (c, r) == (5., 10.) and abs(sum(cu.values()) - 120.) < 1e-9 and o == [("a", 15.), ("b", 0.)] and abs(tot - 150.) < 1e-9, f"paid {tot}")
c, r, cu, o = rs.current_first(60., 0., 0., cur, "proportional", old, settle_by_priority)
ok("A2", "pool short of current items: proportional, old claims get nothing", abs(sum(cu.values()) - 60.) < 1e-9 and abs(cu["trade_export"] - 40.) < 1e-9 and sum(v for _, v in o) == 0.)
pd.DataFrame(out, columns=["id", "check", "status", "value"]).to_csv("Results/Static_Tests.csv", index=False)
print("TOTAL", sum(r[2] == "PASS" for r in out), "/", len(out))
