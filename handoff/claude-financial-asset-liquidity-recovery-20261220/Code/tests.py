"""Artificial tests and independent hand vectors (Data/Hand_Vectors.json, fixed before running)."""
import json, csv, os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import ext_claims as C, fin_liq as F
HV = json.load(open(os.path.join(ROOT, "Data", "Hand_Vectors.json")))
rows = []
def chk(n, ok, d=""):
    rows.append((n, "PASS" if ok else "FAIL", d)); print(("PASS " if ok else "FAIL ") + n, d)
near = lambda a, b, t=1e-9: abs(a - b) <= t
def raises(f, exc=ValueError):
    try: f()
    except exc: return True
    return False
b = HV["base_fin"]
S0 = dict(equity=b["equity"], reserves=b["reserves"], deposits=b["deposits"], loans_dom=b["loans_dom"], bonds=b["bonds"], ext_claims=0.0, other_liab=b["other_liab"], borrowing=0.0, encumbrance=0.0)
chk("base balance and assets", near(F.balance_gap(S0), 0) and near(F.assets(S0), b["assets"]))
c0 = F.capacity(S0); chk("capacity: capital and liquidity components", near(c0["cap_capital"], b["cap_capital"], 1e-6) and near(c0["cap_liquidity"], b["cap_liquidity"]) and c0["binding"] == "liquidity", f"{c0['cap_capital']:.4f}/{c0['cap_liquidity']}")
v = HV["T8_shared"]; a1 = F.shared_allocate(v["cap"], [("ext", 60), ("dom", 50)]); a2 = F.shared_allocate(v["cap"], [("dom", 50), ("ext", 60)])
chk("shared capacity: order decides, no double use", near(a1["ext"], 60) and near(a1["dom"], 15) and near(a2["dom"], 50) and near(a2["ext"], 25) and sum(a1.values()) <= 75 + 1e-9)
v = HV["T9_purchase40"]; S1 = F.create_deposits(S0, 40, "EXTERNAL_PURCHASE"); c1 = F.capacity(S1)
chk("external purchase: deposit creation, claim, encumbrance, balance", near(F.assets(S1), v["assets"]) and near(S1["deposits"], v["deposits"]) and near(S1["ext_claims"], v["ext_claims"]) and near(S1["encumbrance"], v["encumbrance"]) and near(F.balance_gap(S1), 0) and near(S1["reserves"], 60), "reserves unchanged")
chk("purchase uses shared liquidity 1:1", near(c1["cap_liquidity"], v["cap_liquidity"]) and near(c1["cap_capital"], v["cap_capital"], 1e-6), f"{c1['cap_liquidity']}")
chk("request above shared capacity rejected", raises(lambda: F.create_deposits(S0, 80, "EXTERNAL_PURCHASE")))
chk("reserve draw without counter account is not booked (leak stays a constraint)", S1["reserves"] == S0["reserves"] and raises(lambda: F.create_deposits(S0, 40, "EXTERNAL_PURCHASE", leak_counter=0.0)))
v = HV["T10_recover10"]; S2 = F.receive_recovery(S1, 10); c2 = F.capacity(S2)
chk("recovery from debtor deposit: claim, deposit, release; reserves unchanged", near(S2["ext_claims"], v["ext_claims"]) and near(S2["deposits"], v["deposits"]) and near(F.assets(S2), v["assets"]) and near(S2["encumbrance"], v["encumbrance"]) and near(c2["cap_liquidity"], v["cap_liquidity"]) and near(S2["reserves"], v["reserves"]) and near(F.balance_gap(S2), 0))
chk("recovery beyond claim rejected", raises(lambda: F.receive_recovery(S1, 41)))
v = HV["T11_sell20"]; S3 = F.sell_securities(S1, 20, 100)
chk("securities sale to non-bank with identified buyer", near(S3["bonds"], v["bonds"]) and near(S3["deposits"], v["deposits"]) and near(F.assets(S3), v["assets"]) and near(F.capacity(S3)["cap_liquidity"], v["cap_liquidity"]) and near(F.balance_gap(S3), 0))
chk("sale without buyer capacity rejected", raises(lambda: F.sell_securities(S1, 20, 15)) and raises(lambda: F.sell_securities(S1, 20, None)))
v = HV["T13_fund25"]; S4 = F.fund(S0, 25, 30)
chk("explicit funding: reserves + borrowing, capacity", near(S4["reserves"], v["reserves"]) and near(S4["borrowing"], v["borrowing"]) and near(F.assets(S4), v["assets"]) and near(F.capacity(S4)["cap_liquidity"], v["cap_liquidity"]) and near(F.balance_gap(S4), 0))
chk("funding without identified counterparty rejected (no central-bank top-up)", raises(lambda: F.fund(S0, 25, None)) and raises(lambda: F.fund(S0, 40, 30)) and raises(lambda: F.fund(S0, 5, 0.0)))
v = HV["T5_provision"]; cl = C.new_claim(2027, "exports", "FIN", 10.0); cp, r = C.set_provision(cl, 4)
chk("provision is non-cash: equity down, carrying down, face unchanged", near(r["cash"], 0) and near(r["equity_change"], v["equity_change"]) and near(r["net_carrying"], v["net_carrying"]) and near(cp["face"], 10))
S5 = F.provision_expense(S1, 4)
chk("FIN provision: equity and carrying down, reserves/deposits unchanged, capacity", near(S5["equity"], 96) and near(S5["reserves"], 60) and near(S5["deposits"], 340) and near(F.balance_gap(S5), 0) and near(F.capacity(S5)["cap_capital"], v["cap_capital_after_provision4_on_T9_state"], 1e-6))
w4, wr = C.write_off(cp, 4); w5, wr5 = C.write_off(cp, 5)
chk("write-off uses provision, keeps legal claim memo, debtor liability unchanged", near(w4["face"], v["write_off4"]["balance"]) and near(w4["provision"], 0) and near(wr["legal_memo"], v["write_off4"]["legal_memo"]) and near(wr["extra_equity_hit"], 0) and wr["debtor_liability_change"] == 0 and wr["cash"] == 0)
chk("write-off above provision hits equity by the excess", near(w5["face"], v["write_off5"]["balance"]) and near(wr5["extra_equity_hit"], v["write_off5"]["extra_equity_hit"]))
v = HV["T6_valuation"]; rv = C.revalue(cl, v["factor"])
chk("valuation is separate (no cash/income, face unchanged)", near(rv["carrying"], v["carrying"]) and near(rv["valuation"], v["valuation"]) and rv["cash"] == 0 and rv["income"] == 0 and near(cl["face"], v["face_after"]))
v = HV["T7_interest"]; dv = C.new_claim(2027, "property_income_external_direct_dividend_holder", "FIN", 10.0)
chk("interest only with contract basis; never on dividend receivables", near(C.accrue_interest(cl, 0.02, "contract#1"), v["exports_contract"]) and C.accrue_interest(cl, 0.02, None) == 0 and C.accrue_interest(dv, 0.02, "contract#1") == 0 and C.accrue_interest(cl, None, "x") == 0)
v = HV["T3_due"]; cu = C.new_claim(2027, "exports", "FIN", 10.0); cd = C.new_claim(2027, "exports", "FIN", 10.0, due_year=2030)
chk("due status: unknown, not yet due, due, past due, settled", C.due_status(cu, 2040) == v["unknown"] and C.due_status(cd, 2029) == v["y2029"] and C.due_status(cd, 2030) == v["y2030"] and C.due_status(cd, 2031) == v["y2031"] and C.due_status(C.recover(cd, 99)[0], 2031) == v["settled"])
v = HV["T1_fifo"]; cs = [C.new_claim(2028, "exports", "FIN", 10.0), C.new_claim(2027, "exports", "FIN", 5.0)]
o, rec, rem = C.recover_portfolio(cs, 12); chk("partial recovery FIFO, unspent remainder", [round(x, 9) for x in sorted(rec)] == [5, 7] and near(rem, 0) and near(sum(x["face"] for x in o), 3))
o, rec, rem = C.recover_portfolio(cs, 0); chk("zero debtor funds -> zero recovery (nothing created)", sum(rec) == 0 and near(sum(x["face"] for x in o), 15))
o, rec, rem = C.recover_portfolio(cs, 20); chk("ample funds: full recovery, remainder 5", near(sum(rec), 15) and near(rem, v["funds20"][2]))
cdue = C.new_claim(2027, "exports", "HH", 8.0); ct, tr = C.transfer(cdue, "FIN"); c3, q, un, ent = C.recover(ct, 8)
chk("recovery after transfer is credited to the new holder; national net external change 0", tr["national_net_external_change"] == 0 and ent[1][1] == "FIN" and near(q, 8) and C.summary([ct], 2030)[("FIN", "TRADE_CREDIT", "UNKNOWN_DUE")] == 8.0)
chk("transfer to same holder rejected", raises(lambda: C.transfer(cdue, "HH")))
v = HV["T19_dividend"]; dd = F.pay_dividend(v["own_cash"], v["due"], 1e9)
chk("dividend limited by own settlement cash; unpaid stays payable (actual shortage)", near(dd["paid"], v["paid"]) and near(dd["payable"], v["payable"]))
v = HV["T15_hh"]; h = F.hh_position(v["deposits"], v["floor"], v["ext_claims"], v["debt"], v["share"])
chk("HH: external claims are not cash; headroom only above necessary reserve", near(h["liquid"], v["liquid"]) and near(h["net_worth"], v["net_worth"]) and near(h["cash_equivalent"], v["cash_equivalent"]) and near(h["headroom"], v["headroom"]))
chk("OFF / empty flows keep state identical", F.year_roll(S1) == S1 and F.year_roll(S1, {}) == S1)
ses = F.Session(S0); t = ses.trial(2030, F.create_deposits, 40, "EXTERNAL_PURCHASE"); chk("trial does not change state; discard keeps it", ses.state == S0 and ses.discard(t) is None and ses.state == S0)
ses.commit(t); chk("commit applies once", near(ses.state["ext_claims"], 40) and raises(lambda: ses.commit(ses.trial(2030, F.create_deposits, 1, "EXTERNAL_PURCHASE")), RuntimeError))
random.seed(20261220); ok = True; worst = 0.0
for _ in range(2000):
    s = dict(S0); s["reserves"] = random.uniform(20, 200); s["deposits"] = random.uniform(100, 600); s["equity"] = random.uniform(50, 300)
    s["loans_dom"] = random.uniform(300, 900); s["bonds"] = random.uniform(300, 900); s["other_liab"] = F.assets(s) - s["deposits"] - s["equity"]
    for _k in range(random.randint(1, 6)):
        op = random.choice(["ext", "dom", "rec", "sell", "fund", "prov"]); cap = F.capacity(s)["shared"]
        try:
            if op == "ext": s = F.create_deposits(s, random.uniform(0, 1) * cap, "EXTERNAL_PURCHASE")
            elif op == "dom": s = F.create_deposits(s, random.uniform(0, 1) * cap, "DOMESTIC_LOAN")
            elif op == "rec": s = F.receive_recovery(s, random.uniform(0, 1) * min(s["ext_claims"], s["deposits"]))
            elif op == "sell": s = F.sell_securities(s, random.uniform(0, 1) * min(s["bonds"], s["deposits"]), 1e9)
            elif op == "fund": s = F.fund(s, random.uniform(0, 50), 50)
            else: s = F.provision_expense(s, random.uniform(0, 1) * s["ext_claims"])
        except ValueError: pass
        worst = max(worst, abs(F.balance_gap(s)))
        ok &= abs(F.balance_gap(s)) < 1e-9 and min(s["deposits"], s["bonds"], s["ext_claims"], s["encumbrance"]) >= -1e-9
chk("2000 random sequences: balance sheet identity, non-negative balances", ok, f"max gap {worst:.2e}")
with open(os.path.join(ROOT, "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(rows)
print("TOTAL", len(rows), "PASS", sum(r[1] == "PASS" for r in rows), "FAIL", sum(r[1] == "FAIL" for r in rows)); sys.exit(0 if all(r[1] == "PASS" for r in rows) else 1)
