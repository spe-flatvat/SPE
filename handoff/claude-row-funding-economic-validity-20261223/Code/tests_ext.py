"""Hand vectors fixed BEFORE first run. usage: python3 -I -B tests_ext.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extacct as X
n = ok = 0
def t(name, got, exp, tol=1e-12):
    global n, ok; n += 1
    if exp is None or isinstance(exp, (bool, str, list, dict, tuple)): good = got == exp
    else: good = got is not None and abs(got - exp) <= tol
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn):
    global n, ok; n += 1
    try: fn()
    except ValueError: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# roll with observed 2025 net IIP: 538.101 + 29.684 + 13.422 + (-19.456) = 561.751 (published 561.75, rounding 0.001)
t("r1", X.stock_flow_roll(538.101, 29.684, 13.422, -19.456), 561.751, 1e-9); t("r2 none", X.stock_flow_roll(None, 1.0, 1.0, 1.0), None); t("r3 zero flows", X.stock_flow_roll(10.0, 0.0, 0.0, 0.0), 10.0)
t("a1 assets", X.stock_flow_roll(1664.274, -53.961, 12.281, 183.04), 1805.634, 1e-9); t("a2 liabs", X.stock_flow_roll(1126.174, -83.645, -1.14, 202.496), 1243.885, 1e-9)
# financial account sign
t("f1", X.financial_account_net(-53.961, -83.645), 29.684, 1e-12); t("f2 none", X.financial_account_net(None, 1.0), None); t("f3 net borrowing", X.financial_account_net(10.0, 30.0), -20.0)
t("d1", X.bop_discrepancy(40.0, 0.0, 29.0), -11.0); t("d2 none", X.bop_discrepancy(40.0, None, 29.0), None); t("d3 zero", X.bop_discrepancy(10.0, 5.0, 15.0), 0.0)
# Books: balanced transactions
b = X.Books(); b.open("INV", "A", "deposit", 100.0); b.open("NFC", "A", "claimROW", 80.0); b.open("NFC", "A", "deposit", 5.0)
X.purchase_existing_funds(b, "t1", "INV", "NFC", "claimROW", 30.0)
t("p1 inv dep", b.bal("INV", "A", "deposit"), 70.0); t("p2 inv claim", b.bal("INV", "A", "claimROW"), 30.0); t("p3 nfc dep", b.bal("NFC", "A", "deposit"), 35.0); t("p4 nfc claim", b.bal("NFC", "A", "claimROW"), 50.0)
t("p5 inv nw", b.networth("INV"), 100.0); t("p6 nfc nw", b.networth("NFC"), 85.0)
raises("p7 dup id", lambda: X.purchase_existing_funds(b, "t1", "INV", "NFC", "claimROW", 1.0)); raises("p8 buyer overdraft", lambda: X.purchase_existing_funds(b, "t2", "INV", "NFC", "claimROW", 71.0))
raises("p9 seller lacks claim", lambda: X.purchase_existing_funds(b, "t3", "INV", "NFC", "claimROW", 51.0))
t("p10 no change after rejects", b.bal("INV", "A", "deposit"), 70.0)
raises("p11 unbalanced legs", lambda: b.post("u1", [("INV", "A", "deposit", -1.0), ("NFC", "A", "deposit", 2.0)]))
raises("p12 sector nw change", lambda: b.post("u2", [("INV", "A", "deposit", -1.0), ("INV", "A", "claimROW", 2.0), ("NFC", "A", "deposit", -1.0)]))
# bank credit purchase: free 4.0, cost 0.2 -> capacity 20
b2 = X.Books(); b2.open("NFC", "A", "claimROW", 50.0); b2.open("NFC", "A", "deposit", 1.0)
used = X.purchase_bank_credit(b2, "c1", "BANK", "NFC", "claimROW", 15.0, 4.0, 0.2)
t("c1 used", used, 3.0); t("c2 bank claim", b2.bal("BANK", "A", "claimROW"), 15.0); t("c3 bank dep liab", b2.bal("BANK", "L", "deposit_NFC"), 15.0); t("c4 nfc dep", b2.bal("NFC", "A", "deposit"), 16.0); t("c5 nfc claim", b2.bal("NFC", "A", "claimROW"), 35.0)
t("c6 bank nw", b2.networth("BANK"), 0.0); t("c7 nfc nw unchanged", b2.networth("NFC"), 51.0)
raises("c8 over capacity", lambda: X.purchase_bank_credit(b2, "c2", "BANK", "NFC", "claimROW", 21.0, 4.0, 0.2)); raises("c9 bad cost", lambda: X.purchase_bank_credit(b2, "c3", "BANK", "NFC", "claimROW", 1.0, 4.0, 0.0)); raises("c10 none free", lambda: X.purchase_bank_credit(b2, "c4", "BANK", "NFC", "claimROW", 1.0, None, 0.2))
raises("c11 negative free no capacity", lambda: X.purchase_bank_credit(b2, "c5", "BANK", "NFC", "claimROW", 1.0, -3.0, 0.2))
t("c12 failed purchases leave books", b2.bal("BANK", "A", "claimROW"), 15.0)
# valuation separate from transactions
b3 = X.Books(); b3.open("INV", "A", "usd_claim", 100.0); b3.open("INV", "L", "equity_like", 100.0)
b3.revalue("v1", "INV", "usd_claim", -10.0); t("v1 bal", b3.bal("INV", "A", "usd_claim"), 90.0); t("v2 nw", b3.networth("INV"), -10.0 + 0.0); raises("v3 dup", lambda: b3.revalue("v1", "INV", "usd_claim", 1.0)); raises("v4 negative", lambda: b3.revalue("v2", "INV", "usd_claim", -91.0)); t("v5 val sum", b3.val["INV"], -10.0)
# split_by_shares
r = X.split_by_shares(29.684, {"banks": 0.4, "other_fin": 0.5, "others": 0.1}); t("s1 sum", sum(r.values()), 29.684, 1e-12); t("s2 banks", r["banks"], 29.684 * 0.4, 1e-12)
raises("s3 shares not 1", lambda: X.split_by_shares(1.0, {"a": 0.5, "b": 0.6})); raises("s4 negative share", lambda: X.split_by_shares(1.0, {"a": 1.5, "b": -0.5})); raises("s5 negative amount", lambda: X.split_by_shares(-1.0, {"a": 1.0}))
sh = X.sector_share({"dt": 60.0, "of": 30.0, "ot": 10.0}); t("h1", sh["dt"], 0.6); t("h2 sum", sum(sh.values()), 1.0); t("h3 zero total", X.sector_share({"a": 0.0}), None)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
