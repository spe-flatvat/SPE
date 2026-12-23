"""Hand vectors fixed BEFORE first run of opcash.py. usage: python3 -I -B tests_oc.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opcash as O
n = ok = 0
def t(name, got, exp, tol=1e-9):
    global n, ok; n += 1
    good = (got == exp) if (exp is None or isinstance(exp, (bool, str, dict, tuple, list))) else (got is not None and abs(got - exp) <= tol)
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn):
    global n, ok; n += 1
    try: fn()
    except ValueError: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# indirect bridge: accrual income + non-cash - dAR - dInv + dAP
t("i1", O.indirect_bridge(100.0, 20.0, 10.0, 5.0, 8.0), 113.0); t("i2 zero", O.indirect_bridge(0.0, 0.0, 0.0, 0.0, 0.0), 0.0); t("i3 loss", O.indirect_bridge(-30.0, 10.0, 0.0, 0.0, 0.0), -20.0)
t("i4 long cycle", O.indirect_bridge(100.0, 0.0, 50.0, 0.0, 0.0), 50.0); t("i5 short cycle (receivable falls)", O.indirect_bridge(100.0, 0.0, -20.0, 0.0, 0.0), 120.0); t("i6 none", O.indirect_bridge(100.0, None, 0.0, 0.0, 0.0), None)
raises("i7 negative noncash", lambda: O.indirect_bridge(100.0, -1.0, 0.0, 0.0, 0.0))
# direct method
t("d1", O.direct_cash(400.0, 40.0, 280.0, 20.0, 100.0, 30.0, 10.0), 0.0); t("d2 zero sales", O.direct_cash(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), 0.0); t("d3 only costs", O.direct_cash(0.0, 0.0, 10.0, 0.0, 5.0, 0.0, 0.0), -15.0); t("d4 none", O.direct_cash(None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), None)
raises("d5 negative receipt", lambda: O.direct_cash(-1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0))
# a full transaction set: sales 500 (400 cash, 100 credit), old collection 40, purchases 300 (280 paid, 20 unpaid), old payable paid 20,
# wages 100, depreciation 50 (non cash), interest 10, tax 30 paid. pre-tax accrual = 500-300-100-50-10 = 40, after tax 10
T = dict(sales=500.0, credit_sales=100.0, old_collect=40.0, purchases=300.0, credit_purch=20.0, old_pay=20.0, wages=100.0, depreciation=50.0, interest=10.0, tax=30.0)
r = O.build_both(T); t("b1 accrual after tax", r["accrual_income"], 10.0); t("b2 indirect", r["indirect"], 0.0); t("b3 direct", r["direct"], 0.0); t("b4 reconcile", r["difference"], 0.0)
T2 = dict(T, credit_sales=250.0); r = O.build_both(T2); t("b5 more credit sales", r["indirect"], -150.0); t("b6 direct agrees", r["direct"], -150.0); t("b7 diff", r["difference"], 0.0)
T3 = dict(T, depreciation=0.0); r = O.build_both(T3); t("b8 no depreciation: accrual 60, cash unchanged 0", (r["accrual_income"], r["indirect"], r["direct"]), (60.0, 0.0, 0.0))
t("b9 depreciation is not cash", O.build_both(T)["direct"] - O.build_both(T3)["direct"], 0.0)
raises("b10 credit exceeds sales", lambda: O.build_both(dict(T, credit_sales=600.0)))
# claim gap mirrors CashBridge: payer accrued-paid positive, payee negative, old repayments paid negative, collected positive, excluded items skipped
claims = [("X", "Y", "wage", 100.0, 70.0), ("Z", "X", "sales", 50.0, 20.0), ("X", "Y", "capex_purchase_goods", 40.0, 0.0), ("Z", "X", "consumption_incl_vat_x", 10.0, 0.0)]
t("g1 gap", O.claim_gap("X", claims, [], []), 0.0); t("g2 with old", O.claim_gap("X", claims, [("X", "Y", 10.0)], [("Z", "X", 15.0)]), 5.0); t("g3 empty", O.claim_gap("X", [], [], []), 0.0)
t("g4 Z is payer of 30 unpaid", O.claim_gap("Z", claims, [], []), 30.0); t("g5 Z gets", O.claim_gap("Y", claims, [], []), -30.0)
raises("g6 paid above accrued", lambda: O.claim_gap("X", [("X", "Y", "w", 10.0, 11.0)], [], []))
# claim roll
t("r1", O.roll_claims(100.0, 50.0, 10.0, 30.0), 110.0); t("r2 nothing", O.roll_claims(0.0, 0.0, 0.0, 0.0), 0.0); raises("r3 collect old above stock", lambda: O.roll_claims(10.0, 0.0, 0.0, 11.0)); raises("r4 collect new above accrued", lambda: O.roll_claims(10.0, 5.0, 6.0, 0.0))
t("r5 full collection", O.roll_claims(100.0, 50.0, 50.0, 100.0), 0.0)
# expected operating cash at opening (all rates are inputs)
t("e1", O.expected_operating_cash(100.0, 20.0, 200.0, 0.25, 80.0, 0.5, 300.0, 0.8, 200.0, 0.9), 100.0 + 20.0 + 50.0 - 40.0 - 60.0 + 20.0, 1e-9)
t("e2 no credit", O.expected_operating_cash(100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), 100.0); t("e3 none rate", O.expected_operating_cash(100.0, 0.0, 200.0, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), None)
raises("e4 rate above one", lambda: O.expected_operating_cash(100.0, 0.0, 200.0, 1.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)); raises("e5 negative stock", lambda: O.expected_operating_cash(100.0, 0.0, -1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0))
# staged funding: expectation plans, only realised cash is executed
kw = dict(opening=0.0, restricted=0.0, floor=0.0, commitments=10.0, maintenance=30.0, expansion=50.0, legacy_room=0.0, approval=0.0)
s = O.staged_funding(expected=100.0, realised=40.0, **kw)
t("s1 planned budget (own 90)", s["planned"]["investment_budget"], 90.0); t("s2 executed budget", s["executed"]["investment_budget"], 30.0); t("s3 revision", s["revision"], -60.0); t("s4 overcommit", s["overcommit"], 50.0)
s = O.staged_funding(expected=40.0, realised=100.0, **kw); t("s5 under-plan", (s["planned"]["investment_budget"], s["executed"]["investment_budget"], s["overcommit"]), (30.0, 90.0, 0.0))
t("s6 expected not spent when realised zero", O.staged_funding(expected=100.0, realised=0.0, **kw)["executed"]["investment_budget"], 0.0)
t("s7 trial discarded", O.staged_funding(expected=100.0, realised=40.0, **kw) == O.staged_funding(expected=100.0, realised=40.0, **kw), True)
t("s8 credit capped", O.staged_funding(expected=0.0, realised=0.0, **dict(kw, commitments=0.0, approval=500.0))["executed"]["credit_approval"], 500.0)
t("s9 credit only up to request", O.staged_funding(expected=0.0, realised=0.0, **dict(kw, commitments=0.0, approval=500.0))["executed"]["investment_budget"], 80.0)
raises("s10 negative realised?", lambda: O.staged_funding(expected=float("nan"), realised=1.0, **kw))
# settle year
a = O.settle_year(100.0, 50.0, [("c", 60.0), ("w", 40.0)], "PRO_RATA"); t("y1 ample", (a["paid"], a["arrears"], a["closing"]), (100.0, 0.0, 50.0))
a = O.settle_year(10.0, 20.0, [("c", 60.0), ("w", 40.0)], "PRO_RATA"); t("y2 shortfall paid", a["paid"], 30.0); t("y3 shortfall arrears", a["arrears"], 70.0); t("y4 closing", a["closing"], 0.0); t("y5 pro-rata c", a["by_id"]["c"], 18.0); t("y6 pro-rata w", a["by_id"]["w"], 12.0)
a = O.settle_year(10.0, 20.0, [("c", 20.0), ("w", 40.0)], "ORDER"); t("y7 order c first", (a["by_id"]["c"], a["by_id"]["w"]), (20.0, 10.0)); t("y8 conserve", a["opening"] + a["receipts"] - a["paid"] - a["closing"], 0.0)
a = O.settle_year(0.0, 0.0, [("c", 5.0)], "PRO_RATA"); t("y9 zero cash", (a["paid"], a["arrears"]), (0.0, 5.0)); raises("y10 bad mode", lambda: O.settle_year(1.0, 1.0, [("c", 1.0)], "X")); raises("y11 negative cash", lambda: O.settle_year(-1.0, 1.0, [("c", 1.0)], "ORDER"))
t("y12 no obligations", O.settle_year(5.0, 5.0, [], "ORDER")["closing"], 10.0)
# future-information blocking: expectation from opening data does not change when the current-year realised values change
e1 = O.expected_operating_cash(100.0, 20.0, 200.0, 0.25, 80.0, 0.5, 300.0, 0.8, 200.0, 0.9)
t("f1 independent of realised", O.staged_funding(expected=e1, realised=5.0, **kw)["planned"]["investment_budget"], O.staged_funding(expected=e1, realised=500.0, **kw)["planned"]["investment_budget"])
# OFF compatibility: staged executed equals workingcap.fund_chain with realised cash
import workingcap as W
t("c1 OFF same as fund_chain", O.staged_funding(expected=9.0, realised=40.0, **kw)["executed"] == W.fund_chain(operating_cash=40.0, **kw), True)
# decomposition identity
d = O.split_change(177.5, 13.0, 140.5, 66.6, 658.4, 537.1); t("x1 total", d["total"], 164.5); t("x2 IF+gap", d["d_if"] + d["d_gap"], 164.5, 1e-9); t("x3 level+ratio", d["if_level"] + d["if_ratio"], d["d_if"], 1e-9)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
