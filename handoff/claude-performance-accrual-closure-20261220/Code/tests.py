"""Hand vectors fixed BEFORE the first run."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fulfilment import *
from trade_credit import collect_old_debt, RecognitionLedger
R = []
def ok(n, c, got=None, want=None): R.append((n, bool(c), got, want))
def near(a, b, t=1e-12): return abs(a - b) <= t
O = lambda i, a, b, s="IDENTIFIED": dict(id=i, amount=a, backed=b, status=s)
# F1 priority A,B,C with supply 100
r = allocate_supply([O("A", 60, 60), O("B", 50, 30), O("C", 20, 20)], 100)
d = {x["id"]: x for x in r["orders"]}
ok("F1 allocation", (d["A"]["delivered"], d["B"]["delivered"], d["B"]["unbacked"], d["C"]["delivered"], d["C"]["supply_short"], r["supply_unused"]) == (60, 30, 20, 10, 10, 0), (d["A"], d["B"], d["C"]), "A60 B30/unb20 C10/short10")
# F2 freed supply reaches later backed order
r = allocate_supply([O("A", 60, 60), O("B", 50, 0), O("C", 60, 60)], 100); d = {x["id"]: x for x in r["orders"]}
ok("F2 reallocation to backed", (d["B"]["delivered"], d["B"]["unbacked"], d["C"]["delivered"], d["C"]["supply_short"]) == (0, 50, 40, 20), d, "B0/unb50 C40/short20")
# F3 demand shortfall: GDP is not forced to capacity
r = allocate_supply([O("A", 30, 30)], 100); ok("F3 shortfall", (r["delivered_total"], r["supply_unused"]) == (30, 70), r, (30, 70))
ok("F3b gdp equals deliveries not capacity", near(gdp_from_deliveries(30, 0, 0, 0, 100), 30), gdp_from_deliveries(30, 0, 0, 0, 100), 30)
# F4 unidentified terms
r = allocate_supply([O("U", 40, 25, "UNIDENTIFIED")], 100); x = r["orders"][0]
ok("F4 unidentified separated", (x["delivered"], x["unidentified"], x["unbacked"], x["supply_short"]) == (25, 15, 0, 0), x, (25, 15, 0, 0))
# F5 expenditure GDP with imports, capacity check
ok("F5 gdp 85", near(gdp_from_deliveries(70, 20, 10, 15, 100), 85), gdp_from_deliveries(70, 20, 10, 15, 100), 85)
try: gdp_from_deliveries(70, 20, 10, 15, 80); ok("F5b over capacity rejected", False)
except ValueError: ok("F5b over capacity rejected", True)
# F6 tax by source: accrual vs cash
t = tax_by_source([("VAT", 100, .1, True), ("CORP", 50, .3, True), ("INCOME_TRANSFER_LINKED", 40, .2, False)], 0.8, {"VAT": 5, "CORP": 12, "INCOME_TRANSFER_LINKED": 8})
a = {x["name"]: x for x in t}
ok("F6 tax accrual/cash", near(a["VAT"]["accrued"], 8) and near(a["CORP"]["accrued"], 12) and near(a["INCOME_TRANSFER_LINKED"]["accrued"], 8) and near(a["VAT"]["unpaid"], 3) and near(a["CORP"]["unpaid"], 0), a, "8/12/8 unpaid 3/0/0")
# F7 flow classes
ok("F7 transfer is not a purchase", flow_class("government_transfer") == "NON_PURCHASE" and flow_class("wage") == "NON_PURCHASE" and flow_class("capex_purchase") == "PURCHASE" and flow_class("consumption_import_content") == "PURCHASE" and flow_class("old_debt_collection") == "NON_PURCHASE", None)
# F8 old debt neither production nor taxable
c = collect_old_debt(50, 30, 1.0); ok("F8 old debt", c["gdp_contribution"] == 0 and c["income_contribution"] == 0 and not is_taxable_flow("OLD_DEBT_COLLECTION") and is_taxable_flow("PURCHASE"), c)
# F9 capital formation
ok("F9 capital", near(capital_close(1000, 120, 1.2, 40), 1060), capital_close(1000, 120, 1.2, 40), 1060)
# F10 counter-posting
J = journal(order=100, cash=60, credit=25, undelivered=15, buyer="B", seller="S")
dr = sum(e[2] for e in J if e[1] == "DR"); cr = sum(e[2] for e in J if e[1] == "CR")
ok("F10 journal balanced, undelivered unposted", near(dr, 170) and near(cr, 170) and not any("undeliv" in e[0] for e in J), (dr, cr), (170, 170))
# F11 trial/commit/discard
s = Session(10.0); s.trial(); s.state = 15.0; s.discard(); a = s.state
s.trial(); s.state = 15.0; tok = s.commit(); b = s.state
try: s.commit_token(tok); dup = False
except ValueError: dup = True
ok("F11 session", a == 10.0 and b == 15.0 and dup, (a, b, dup), (10, 15, True))
# F12 double counting
L = RecognitionLedger(); L.recognize("X", 5); ok("F12 double count", not L.recognize("X", 5)["accepted"], None)
# F13 conservation property
x = 777; bad = 0
for _ in range(2000):
    orders = []
    for k in range(5):
        x = (1103515245 * x + 12345) % (2 ** 31); a_ = x % 100
        x = (1103515245 * x + 12345) % (2 ** 31); b_ = x % 120
        x = (1103515245 * x + 12345) % (2 ** 31); st = "UNIDENTIFIED" if x % 3 == 0 else "IDENTIFIED"
        orders.append(O(f"o{k}", a_, b_, st))
    x = (1103515245 * x + 12345) % (2 ** 31); sup = x % 300
    r = allocate_supply(orders, sup)
    if not (r["delivered_total"] <= sup + 1e-9 and all(near(o["delivered"] + o["supply_short"] + o["unbacked"] + o["unidentified"], o["amount"], 1e-9) and min(o["delivered"], o["supply_short"], o["unbacked"], o["unidentified"]) >= 0 for o in r["orders"]) and near(r["delivered_total"] + r["supply_unused"], sup, 1e-9)): bad += 1
ok("F13 conservation over 2000 inputs", bad == 0, bad, 0)
# F14 legacy vs identified-only wedge
v = wedge_views([dict(undelivered=4, unidentified_deferral=0), dict(undelivered=6, unidentified_deferral=6)])
ok("F14 wedge views", (v["legacy"], v["identified_only"], v["unidentified"]) == (10, 4, 6), v, (10, 4, 6))
# F15 negative input rejected
try: allocate_supply([O("A", -1, 0)], 10); ok("F15 negative rejected", False)
except ValueError: ok("F15 negative rejected", True)
n = sum(x[1] for x in R)
w = csv.writer(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="")); w.writerow(["test", "pass", "got", "want"]); w.writerows(R)
for x in R: print("PASS" if x[1] else "FAIL", x[0], "" if x[1] else (x[2], x[3]))
print(f"{n}/{len(R)}"); sys.exit(0 if n == len(R) else 1)
