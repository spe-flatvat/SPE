"""Hand vectors fixed BEFORE first run. usage: python3 -I -B tests_intl.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intl as I, expect as E
n = ok = 0
def t(name, got, exp, tol=1e-12):
    global n, ok; n += 1
    if exp is None or isinstance(exp, (bool, str, list, dict, tuple)): good = got == exp
    else: good = got is not None and abs(got - exp) <= tol
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn, exc=ValueError):
    global n, ok; n += 1
    try: fn()
    except exc: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# FXBook
b = I.FXBook(); b.credit("JPbank", "USD", 100.0); b.credit("FXbank", "JPY", 15000.0)
b.transfer("JPbank", "ROWco", "USD", 40.0); t("f1 src", b.bal("JPbank", "USD"), 60.0); t("f2 dst", b.bal("ROWco", "USD"), 40.0); t("f3 total", b.total("USD"), 100.0)
raises("f4 overdraft", lambda: b.transfer("JPbank", "ROWco", "USD", 61.0)); raises("f5 neg", lambda: b.transfer("JPbank", "ROWco", "USD", -1.0)); raises("f6 neg credit", lambda: b.credit("x", "USD", -1.0))
t("f7 unchanged after reject", b.bal("JPbank", "USD"), 60.0)
# fx_exchange: JPbank gives 50 USD, rate 150 JPY per USD, FXbank gives 7500 JPY
b2 = I.FXBook(); b2.credit("A", "USD", 50.0); b2.credit("B", "JPY", 8000.0)
t("x1 amt", I.fx_exchange(b2, "A", "B", "USD", "JPY", 50.0, 150.0, True), 7500.0); t("x2 A jpy", b2.bal("A", "JPY"), 7500.0); t("x3 B usd", b2.bal("B", "USD"), 50.0); t("x4 B jpy", b2.bal("B", "JPY"), 500.0); t("x5 totals usd", b2.total("USD"), 50.0); t("x6 totals jpy", b2.total("JPY"), 8000.0)
b3 = I.FXBook(); b3.credit("A", "USD", 50.0); b3.credit("B", "JPY", 8000.0)
raises("x7 unconfirmed", lambda: I.fx_exchange(b3, "A", "B", "USD", "JPY", 50.0, 150.0, False)); raises("x8 same ccy", lambda: I.fx_exchange(b3, "A", "B", "USD", "USD", 1.0, 1.0, True))
raises("x9 insufficient counterpart", lambda: I.fx_exchange(b3, "A", "B", "USD", "JPY", 50.0, 200.0, True)); raises("x10 bad rate", lambda: I.fx_exchange(b3, "A", "B", "USD", "JPY", 1.0, 0.0, True))
t("x11 no change on reject", b3.bal("A", "USD"), 50.0)
t("v1 reval", I.revaluation(50.0, 150.0, 140.0), -500.0); t("v2 reval zero", I.revaluation(50.0, 150.0, 150.0), 0.0)
# waterfall: old [60,40], current [50], funds 70
o, c, l = I.waterfall(70.0, [60.0, 40.0], [50.0], "WORK_E1"); t("w1 old", o, [42.0, 28.0]); t("w1 cur", c, [0.0]); t("w1 left", l, 0.0)
o, c, l = I.waterfall(130.0, [60.0, 40.0], [50.0], "WORK_E1"); t("w2 old", o, [60.0, 40.0]); t("w2 cur", c, [30.0]); t("w2 left", l, 0.0, 1e-12)
o, c, l = I.waterfall(70.0, [60.0, 40.0], [50.0], "CURRENT_FIRST"); t("w3 cur", c, [50.0]); t("w3 old", [round(x, 10) for x in o], [12.0, 8.0])
o, c, l = I.waterfall(75.0, [60.0, 40.0], [50.0], "PRORATA_ALL"); t("w4 old", [round(x, 10) for x in o], [30.0, 20.0]); t("w4 cur", [round(x, 10) for x in c], [25.0])
o, c, l = I.waterfall(500.0, [60.0], [50.0], "WORK_E1"); t("w5 left", l, 390.0); t("w5 paid", sum(o) + sum(c), 110.0)
o, c, l = I.waterfall(0.0, [60.0], [50.0], "WORK_E1"); t("w6 zero", sum(o) + sum(c), 0.0)
for m in ("WORK_E1", "CURRENT_FIRST", "PRORATA_ALL"):
    for f in (0.0, 10.0, 70.0, 130.0, 300.0):
        o, c, l = I.waterfall(f, [60.0, 40.0], [50.0], m); t(f"wc {m} {f}", sum(o) + sum(c) + l, f, 1e-12); t(f"wcap {m} {f}", all(x <= y + 1e-12 for x, y in zip(o, [60.0, 40.0])) and c[0] <= 50.0 + 1e-12, True)
raises("w7 bad mode", lambda: I.waterfall(1.0, [1.0], [1.0], "X")); raises("w8 neg funds", lambda: I.waterfall(-1.0, [1.0], [1.0], "WORK_E1")); raises("w9 neg claim", lambda: I.waterfall(1.0, [-1.0], [1.0], "WORK_E1"))
# ClaimBook
cb = I.ClaimBook(); cb.add("c1", "NFC", 100.0); raises("c0 dup", lambda: cb.add("c1", "NFC", 5.0))
bc, sc = cb.purchase("c1", "FIN", 60.0, 80.0, 10.0); t("c1 buyer cash", bc, 20.0); t("c2 seller cash", sc, 70.0); t("c3 holder", cb.c["c1"]["holder"], "FIN"); t("c4 orig", cb.c["c1"]["orig"], "NFC")
raises("c5 second purchase", lambda: cb.purchase("c1", "BANK2", 10.0, 50.0, 0.0))
h, a = cb.recover("c1", 2041, 30.0); t("c6 holder gets", h, "FIN"); t("c7 amt", a, 30.0); t("c8 out", cb.c["c1"]["out"], 70.0)
raises("c9 duplicate recovery", lambda: cb.recover("c1", 2041, 1.0)); raises("c10 above outstanding", lambda: cb.recover("c1", 2042, 71.0)); h, a = cb.recover("c1", 2042, 70.0); t("c11 closed", cb.c["c1"]["out"], 0.0)
cb2 = I.ClaimBook(); cb2.add("d", "NFC", 50.0)
raises("p1 price above out", lambda: cb2.purchase("d", "FIN", 51.0, 100.0, 0.0)); raises("p2 buyer lacks cash", lambda: cb2.purchase("d", "FIN", 40.0, 30.0, 0.0)); raises("p3 neg price", lambda: cb2.purchase("d", "FIN", -1.0, 30.0, 0.0))
t("p4 not sold after rejects", cb2.c["d"]["sold"], False); t("p5 holder unchanged", cb2.c["d"]["holder"], "NFC")
h, a = cb2.recover("d", 2041, 10.0); t("p6 orig recovers when unsold", h, "NFC")
# setoff
s = I.setoff(100.0, 30.0, True, True, True, True); t("s1 exec", s["executed"], 30.0); t("s2 claim", s["claim_after"], 70.0); t("s3 pay", s["payable_after"], 0.0); t("s4 cp", s["counterpart_receipts_reduction"], 30.0)
for flags in ((False, True, True, True), (True, False, True, True), (True, True, None, True), (True, True, True, False)):
    s = I.setoff(100.0, 30.0, *flags); t(f"s5 {flags}", s["executed"], 0.0); t(f"s6 ub {flags}", s["upper_bound"], 30.0); t(f"s7 unchanged {flags}", s["claim_after"], 100.0)
s = I.setoff(20.0, 30.0, True, True, True, True); t("s8 min", s["executed"], 20.0); t("s9 payable left", s["payable_after"], 10.0)
# bank_advance: free 2.0, cost 0.2 -> cap 10; face 40, rate 0.5 -> want 20 -> 10
a = I.bank_advance(2.0, 0.2, 40.0, 0.5); t("b1 adv", a["advance"], 10.0); t("b2 dep=loan", a["deposit_liability"] == a["loan_asset"] == 10.0, True); t("b3 used", a["liquidity_used"], 2.0); t("b4 rejected", a["rejected"], 10.0); t("b5 cap", a["capacity"], 10.0)
a = I.bank_advance(-3.0, 0.2, 40.0, 0.5); t("b6 negative free", a["advance"], 0.0); t("b7 used", a["liquidity_used"], 0.0)
a = I.bank_advance(100.0, 0.2, 40.0, 0.5); t("b8 rate bound", a["advance"], 20.0); t("b9 not used up", a["liquidity_used"], 4.0)
raises("b10 cost zero", lambda: I.bank_advance(1.0, 0.0, 1.0, 0.5)); raises("b11 rate>1", lambda: I.bank_advance(1.0, 0.2, 1.0, 1.5)); raises("b12 none", lambda: I.bank_advance(None, 0.2, 1.0, 0.5))
# bop guard and stock roll
t("g1", I.bop_guard(0.0), True); raises("g2 positive", lambda: I.bop_guard(0.5)); raises("g3 none", lambda: I.bop_guard(None))
t("r1", I.stock_roll(417.46, 149.132, 123.235), 443.357, 1e-9); raises("r2 over recover", lambda: I.stock_roll(10.0, 5.0, 16.0)); t("r3 setoff", I.stock_roll(10.0, 5.0, 3.0, 2.0), 10.0); raises("r4 neg setoff", lambda: I.stock_roll(10.0, 5.0, 3.0, -1.0))
# holder split and purchase step (hand vectors fixed before first run)
a, b = I.holder_split_recovery(30.0, 60.0, 40.0); t("h1 a", a, 18.0); t("h2 b", b, 12.0); t("h3 sum", a + b, 30.0)
a, b = I.holder_split_recovery(30.0, 100.0, 0.0); t("h4 all a", a, 30.0); t("h5 b0", b, 0.0)
a, b = I.holder_split_recovery(0.0, 0.0, 0.0); t("h6 empty", a + b, 0.0); raises("h7 above stock", lambda: I.holder_split_recovery(101.0, 60.0, 40.0)); raises("h8 neg", lambda: I.holder_split_recovery(-1.0, 1.0, 1.0))
bt, na, nb = I.purchase_step(50.0, 10.0, 20.0, 100.0); t("u1 bought", bt, 20.0); t("u2 a", na, 30.0); t("u3 b", nb, 30.0); t("u4 stock conserved", na + nb, 60.0)
bt, na, nb = I.purchase_step(50.0, 10.0, 80.0, 15.0); t("u5 cash limit", bt, 15.0); bt, na, nb = I.purchase_step(5.0, 10.0, 80.0, 15.0); t("u6 holding limit", bt, 5.0); t("u7 a empty", na, 0.0)
bt, na, nb = I.purchase_step(50.0, 10.0, 0.0, 15.0); t("u8 cap zero", bt, 0.0); t("u9 unchanged", na, 50.0); raises("u10 neg cap", lambda: I.purchase_step(5.0, 1.0, -1.0, 1.0))
# future-information barrier reuse
S = E.InfoSet(); S.put("open_unpaid", 417.0, "OPENING"); S.put("recovered", 123.0, "SETTLE")
t("i1 open ok", S.read("open_unpaid", "EXPECT"), 417.0); raises("i2 future recovery blocked in SCREEN", lambda: S.read("recovered", "SCREEN"), E.FutureInformation)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
