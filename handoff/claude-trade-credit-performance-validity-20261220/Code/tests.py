"""Hand vectors fixed BEFORE the first run (see Logs/tests_first_run.log for the first execution)."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trade_credit import *
R = []
def ok(name, cond, got=None, want=None): R.append((name, bool(cond), got, want))
def near(a, b, t=1e-12): return abs(a - b) <= t
P = lambda **k: Terms(**{**dict(status="CONTRACT", seller_consents=True, risk_ok=True, credit_limit=0.0, open_credit=0.0, sector_class="PRIVATE"), **k})
# V1 credit zero: order 100, cash 80, supply 100, limit 0 -> cash 80 credit 0 undelivered 20
r = settle_order(100, 80, 100, P()); ok("V1 zero credit", (r["cash"], r["credit"], r["undelivered"]) == (80, 0, 20) and r["reason"] == "NO_CREDIT_LIMIT", r, (80, 0, 20))
# V2 finite limit 25: cash 60 -> credit 25 undelivered 15
r = settle_order(100, 60, 100, P(credit_limit=25)); ok("V2 finite limit", (r["cash"], r["credit"], r["undelivered"]) == (60, 25, 15) and r["reason"] == "LIMIT_REACHED", r, (60, 25, 15))
# V3 limit exhausted (open 25 of 25)
r = settle_order(100, 60, 100, P(credit_limit=25, open_credit=25)); ok("V3 exhausted", (r["credit"], r["undelivered"]) == (0, 40) and r["reason"] == "LIMIT_EXHAUSTED", r, (0, 40))
# V4 partial remaining room 15
r = settle_order(100, 60, 100, P(credit_limit=25, open_credit=10)); ok("V4 partial room", (r["credit"], r["undelivered"]) == (15, 25), r, (15, 25))
# V5 seller refuses
r = settle_order(100, 60, 100, P(credit_limit=25, seller_consents=False)); ok("V5 seller refuses", (r["credit"], r["undelivered"]) == (0, 40) and r["reason"] == "SELLER_REFUSES", r, (0, 40))
# V6 supply short: deliverable 70; cash 60; credit min(10, 25)=10; undelivered 30
r = settle_order(100, 60, 70, P(credit_limit=25)); ok("V6 supply short", (r["cash"], r["credit"], r["undelivered"], r["supply_short"]) == (60, 10, 30, 30), r, (60, 10, 30, 30))
# V7 old-debt collection never produces income/GDP
c = collect_old_debt(50, 30, 1.0); ok("V7a old debt full rate", (c["recovered"], c["remaining"], c["gdp_contribution"], c["income_contribution"]) == (30, 20, 0, 0), c, (30, 20, 0, 0))
c = collect_old_debt(50, 30, 0.4); ok("V7b old debt rate 0.4 caps at 20", (c["recovered"], c["remaining"]) == (20, 30), c, (20, 30))
# V8 double counting
L = RecognitionLedger(); a = L.recognize("INV1", 80); b = L.recognize("INV1", 80)
ok("V8 double count rejected", a["accepted"] and not b["accepted"] and L.total == 80, (a, b, L.total), (True, False, 80))
# V9 public sector, unidentified terms: no private credit applied; flagged
r = settle_order(100, 60, 100, P(status="UNIDENTIFIED", sector_class="PUBLIC", credit_limit=25)); ok("V9 public unidentified", (r["credit"], r["undelivered"], r["unidentified_deferral"]) == (0, 40, 40) and r["reason"] == "TERMS_UNIDENTIFIED", r, (0, 40, 40))
# V10 risk condition fails
r = settle_order(100, 60, 100, P(credit_limit=25, risk_ok=False)); ok("V10 risk fails", (r["credit"], r["reason"]) == (0, "RISK_REJECTED"), r, (0, "RISK_REJECTED"))
# V11 credit roll: open 10 + new 15 - repaid 10 = 15
ok("V11 credit roll", near(roll_credit(10, 15, 10), 15), roll_credit(10, 15, 10), 15)
# V12 cash above order: no over-purchase, excess returned not turned into deposits
r = settle_order(50, 80, 100, P()); ok("V12 cash exceeds order", (r["cash"], r["credit"], r["undelivered"], r["cash_unused"]) == (50, 0, 0, 30), r, (50, 0, 0, 30))
# V13 conservation property over deterministic grid
x = 12345; bad = 0
for _ in range(2000):
    x = (1103515245 * x + 12345) % (2 ** 31); o = x % 200
    x = (1103515245 * x + 12345) % (2 ** 31); c_ = x % 250
    x = (1103515245 * x + 12345) % (2 ** 31); s = x % 220
    x = (1103515245 * x + 12345) % (2 ** 31); lim = x % 60; op = (x // 7) % 60
    r = settle_order(o, c_, s, P(credit_limit=lim, open_credit=op))
    if not (near(r["cash"] + r["credit"] + r["undelivered"], o, 1e-9) and min(r["cash"], r["credit"], r["undelivered"]) >= 0 and r["credit"] <= max(0, lim - op) + 1e-12 and r["cash"] + r["credit"] <= min(o, s) + 1e-12): bad += 1
ok("V13 conservation/limit/supply over 2000 inputs", bad == 0, bad, 0)
# V14 negative input rejected
try: settle_order(-1, 0, 0, P()); ok("V14 negative input rejected", False)
except ValueError: ok("V14 negative input rejected", True)
# V15 finite-credit mode equals cash-only when limit is 0 and legacy delivers everything
m = compare_modes(order=100, cash=80, supply=100, terms=P(credit_limit=0)); ok("V15 modes", (m["legacy"]["delivered"], m["cash_only"]["delivered"], m["finite_credit"]["delivered"]) == (100, 80, 80), m, (100, 80, 80))
n = sum(x[1] for x in R)
w = csv.writer(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="")); w.writerow(["test", "pass", "got", "want"]); w.writerows(R)
for x in R: print("PASS" if x[1] else "FAIL", x[0], "" if x[1] else (x[2], x[3]))
print(f"{n}/{len(R)}"); sys.exit(0 if n == len(R) else 1)
