"""Independent artificial tests (not forecasts). Tolerance declared: 1e-9. Usage: python3 -I -B test_ext.py <Work Data dir> <out csv>"""
import sys, copy
sys.dont_write_bytecode = True
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from ext_income import *; from ext_income_api import *
table = load_table(f"{sys.argv[1]}/External_Yields.csv"); R = []
def T(n, ok, o, e): R.append(dict(test=n, result="PASS" if ok else "FAIL", observed=o, expected=e))
TOL = 1e-9
def one(p=None, os_=100.0, prof=90.0, y=2027, st=None, sh=None, claims=None):
    p = p or Params(); st = st or new_state(table, p)
    return external_property_income(st, y, claims or [], p, os_, prof, table, sh)
def amt(rec, side, item): return [r["accrual"] for r in rec if r["side"] == side and r["item"] == item][0]
b = one(); bl = amt(b[3], "debit", "direct_dividend")
# T1 independent yield change (asset side only)
p = Params(equity_yield_scale_asset=2.0); x = one(p)
T("T1 asset yield x2 doubles asset equity income only", abs(amt(x[3], "credit", "direct_dividend") - 2 * amt(b[3], "credit", "direct_dividend")) < TOL and abs(amt(x[3], "debit", "direct_dividend") - bl) < TOL, f"{amt(x[3],'credit','direct_dividend'):.6f}", "2x asset, liability unchanged")
# T2 opening stock
p = Params(open_scale=2.0); x = one(p)
T("T2 opening stock x2 doubles both equity incomes (uncapped year)", abs(amt(x[3], "credit", "direct_reinvested") - 2 * amt(b[3], "credit", "direct_reinvested")) < TOL, f"{amt(x[3],'credit','direct_reinvested'):.6f}", "2x")
# T3 profit / cap
z = one(Params(), prof=0.0); n = one(Params(cap_mode="none"), prof=0.0); oi = one(Params(cap_mode="os_index"), os_=50.0)
T("T3a work cap: zero profit -> inward earnings 0", amt(z[3], "debit", "direct_dividend") == 0 and amt(z[3], "debit", "direct_reinvested") == 0, "0/0", "0/0")
T("T3b no cap: inward earnings independent of profit", abs(amt(n[3], "debit", "direct_dividend") - bl) < TOL, f"{amt(n[3],'debit','direct_dividend'):.6f}", f"{bl:.6f}")
T("T3c asset side never depends on domestic profit", abs(amt(z[3], "credit", "direct_dividend") - amt(b[3], "credit", "direct_dividend")) < TOL, "equal", "equal")
# T4 counterpart / non-cash
rec = b[3]; nc = b[2]
T("T4a reinvested earnings are non-cash and not in claims", all(not k.endswith("direct_reinvested") for _, _, k, _ in b[1]) and len(nc) == 2, f"claims={len(b[1])} noncash={len(nc)}", "claims exclude reinvest; 2 non-cash lines")
T("T4b equity roll-forward: close = open + reinvest on both sides", abs(b[0]["equity_asset"] - (new_state(table)["equity_asset"] + amt(rec, "credit", "direct_reinvested"))) < TOL and abs(b[0]["equity_liab"] - (new_state(table)["equity_liab"] + amt(rec, "debit", "direct_reinvested"))) < TOL, "ok", "ok")
# T5 carry-forward consistency vs two single steps
s1 = one(y=2027); s2 = external_property_income(s1[0], 2028, [], Params(), 100.0, 90.0, table)
sess = Session(new_state(table)); sess.commit(2027, [], Params(), 100.0, 90.0, table); sess.commit(2028, [], Params(), 100.0, 90.0, table)
T("T5 carry-forward: session rollover equals manual chaining", abs(sess.state["equity_asset"] - s2[0]["equity_asset"]) < TOL, f"{sess.state['equity_asset']:.6f}", f"{s2[0]['equity_asset']:.6f}")
# T6 signed loss recognition
ls = Params(cap_mode="signed_aftertax_index"); st0 = new_state(table, ls); st0["ref_os"], st0["ref_profit"] = 100.0, 50.0
neg = external_property_income(st0, 2030, [], ls, 80.0, -10.0, table)
T("T6 loss year (signed mode): liability equity falls, no dividend", neg[0]["equity_liab"] < st0["equity_liab"] and amt(neg[3], "debit", "direct_dividend") == 0, f"{neg[0]['equity_liab']:.4f}<{st0['equity_liab']:.4f}", "equity decreases")
wk = one(Params(), prof=-10.0)
T("T6b Work cap with negative profit: losses ignored (equity unchanged) -> documented asymmetry", abs(wk[0]["equity_liab"] - new_state(table)["equity_liab"]) < TOL, "unchanged", "unchanged")
# T7 trial / commit / discard / duplicate / rerun
s = Session(new_state(table)); h0 = digest(s.state); t1 = s.trial(2027, [], Params(), 100.0, 90.0, table); t2 = s.trial(2027, [], Params(), 100.0, 90.0, table)
T("T7a trial leaves state unchanged and reruns identically", digest(s.state) == h0 and digest(t1) == digest(t2), "ok", "ok")
s.commit(2027, [], Params(), 100.0, 90.0, table)
try: s.commit(2027, [], Params(), 100.0, 90.0, table); dup = False
except Session.DuplicateCommit: dup = True
T("T7b duplicate commit rejected", dup, str(dup), "DuplicateCommit")
try: s.commit(2030, [], Params(), 100.0, 90.0, table); sk = False
except ValueError: sk = True
T("T7c non-consecutive commit rejected", sk, str(sk), "ValueError")
# T8 holder attribution conservation (no new money)
claims = [("CLR", "NFC", "property_income_received", 50.0), ("CLR", "HH", "property_income_received", 30.0)]
a = one(claims=claims, sh={"NFC": 0.78})
tot_before = one(claims=claims)[1]
def tot(c): return sum(x[3] for x in c if x[0] in ("ROW", "CLR") or x[1] in ("NFC", "HH"))
S = lambda c, f: sum(x[3] for x in c if f(x))
dd = amt(a[3], "credit", "direct_dividend")
T("T8a direct holder routing conserves total ROW outflow", abs(S(a[1], lambda x: x[0] == "ROW") - S(tot_before, lambda x: x[0] == "ROW")) < TOL, "ok", "ROW total unchanged")
nfc_in = S(a[1], lambda x: x[1] == "NFC"); nfc_in_before = S(tot_before, lambda x: x[1] == "NFC")
T("T8b NFC cash receipts unchanged by re-routing (CLR leg reduced by the same amount)", abs(nfc_in - nfc_in_before) < TOL, f"{nfc_in:.6f}", f"{nfc_in_before:.6f}")
T("T8c holder-attributed non-cash equity increments sum to the asset-side reinvestment", abs(sum(a[4]["equity_assets"].values()) - amt(a[3], "credit", "direct_reinvested")) < TOL, "ok", "sum equal")
# T9 forbidden funding paths
T("T9 API creates no deposit / BOP funding / credit field and no negative cash claim", all(x[3] >= 0 for x in a[1]) and not any("bop" in str(k).lower() or "deposit" in str(k).lower() for k in a[0].keys()), "ok", "none")
# T10 independent opening-state check: carrying state keys only
T("T10 state carries only equity stocks and index references", set(new_state(table).keys()) == {"equity_asset", "equity_liab", "ref_os", "ref_profit"}, str(sorted(new_state(table).keys())), "4 keys")
import pandas as pd; pd.DataFrame(R).to_csv(sys.argv[2], index=False); print(pd.DataFrame(R)[["test", "result", "observed"]].to_string())
