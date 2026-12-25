"""M24m static tests on SYNTHETIC data (not model results).  static_tests.py STAGE  (from the delivery root)."""
import inspect, os, sys
import pandas as pd
sys.path.insert(0, sys.argv[1])
import InvestFunds as iv
out = []
def ok(i, d, b, v=""): out.append([i, d, "PASS" if b else "FAIL", v]); print(out[-1][2], i, d, v)
def env(**k):
    for n in ("SPE_INVEST_EXCLUDE", "SPE_INVEST_MAINT", "SPE_NATIVE_FIN"): os.environ.pop(n, None)
    os.environ.update(k)
def refused(fn):
    try: fn(); return False
    except ValueError: return True
env(); ok("S1", "switches default OFF", iv.excludes() == set() and iv.maint() == "" and not iv.active())
env(SPE_INVEST_EXCLUDE="OTHER"); a = refused(iv.excludes); env(SPE_INVEST_MAINT="HALF"); b = refused(iv.maint); ok("S2", "bad switch values refused", a and b)
env(SPE_INVEST_EXCLUDE="RETAINED"); a = not iv.active(); env(SPE_INVEST_EXCLUDE="RETAINED", SPE_NATIVE_FIN="x"); ok("S3", "active only on the native credit route", a and iv.active())
L = [(2030, "NFC", "HH", "wage", 100., 60.), (2030, "NFC", "ROW", "capex_purchase_import_content", 20., 10.), (2030, "HH", "NFC", "rent", 30., 5.), (2030, "NFC", "NFC", "capex_purchase", 9., 0.)]
ok("T1", "retained = unpaid part of firm bills, investment purchases excluded", iv.retained(L) == 40.)
N = [(2030, "ROW", "NFC", "r", 17.), (2030, "NFC", "ROW", "r", 4.), (2030, "UNID", "NFC", "u", 3.), (2030, "ROW", "CLR", "r", 99.)]
ok("T2", "non-cash net receipts of the firm sector", iv.noncash(N) == 16.)
res = {"ledger": L}; row = {"_noncash": N}
env(); ok("T3", "with no exclusion the cash gap is unchanged", iv.funds_gap(-5., {"ledger": L, "noncash": N}, {}) == -5.)
env(SPE_INVEST_EXCLUDE="RETAINED"); r = {}; g = iv.funds_gap(-5., {"ledger": L, "noncash": N}, r); ok("T4", "retained subtracted once; original gap recorded", g == -45. and r["INV_cash_gap_ledger"] == -5. and r["INV_retained_unpaid"] == 40., f"{g}")
env(SPE_INVEST_EXCLUDE="RETAINED,NONCASH"); g = iv.funds_gap(-5., {"ledger": L, "noncash": N}, {}); ok("T5", "retained and non-cash both subtracted", g == -61., f"{g}")
env(); a = iv.room(7.) == 7.; env(SPE_INVEST_EXCLUDE="LEGACY_ROOM"); ok("T6", "unapproved borrowing room is zero only when excluded", a and iv.room(7.) == 0.)
env(); ok("T7", "no floor: orders within funds, replacement first", iv.orders(100., 10., 105., .2) == (100., 5.) and iv.orders(100., 10., 40., .2) == (40., 0.))
env(SPE_INVEST_MAINT="DOMESTIC"); ok("T8", "floor = (1-import share) x replacement, expansion never protected", iv.orders(100., 10., 0., .2) == (80., 0.) and iv.orders(100., 10., 90., .2) == (90., 0.) and iv.orders(100., 10., 110., .2) == (100., 10.))
env(SPE_INVEST_MAINT="ALL"); ok("T9", "full floor = whole replacement demand", iv.orders(100., 10., 0., .2) == (100., 0.))
ok("T10", "no look-ahead: inputs are the year's own amounts", list(inspect.signature(iv.orders).parameters) == ["replacement", "expansion", "funds", "import_share"])
env(); pd.DataFrame(out, columns=["id", "check", "status", "value"]).to_csv("Results/Static_Tests.csv", index=False)
print("TOTAL", sum(r[2] == "PASS" for r in out), "/", len(out))
