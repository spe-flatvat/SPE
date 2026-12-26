"""M24w self checks.  checks.py RUNS   (from the delivery root).  Python -I -B.  Self check, not an independent verification."""
import csv, glob, hashlib, os, sys
import pandas as pd
R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
A = pd.read_csv("Data/Annual_Comparison_M24w.csv")
OUT = []
def chk(i, what, ok, value, note=""): OUT.append(dict(id=i, check=what, status="PASS" if ok else "FAIL", value=value, note=note))
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)

# R: same switches, same code -> byte identical
fa = sorted(os.path.basename(p) for p in glob.glob(f"{R}/X_AQR0/*.csv")); fb = sorted(os.path.basename(p) for p in glob.glob(f"{R}/X_WREG/*.csv"))
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
same = sum(h(f"{R}/X_AQR0/{f}") == h(f"{R}/X_WREG/{f}") for f in fa if f in fb)
chk("R1", "re-run of the M24v switches (WREG) is byte identical to AQR0", fa == fb and same == len(fa), f"{same}/{len(fa)}")

W = dict(cash=0.0, bs=0.0, pay=0.0, neg=0.0, arr=0.0, credit=0.0, bank=0.0, conv=0.0, it=0, bop=0.0, hhb=0.0, gap=0.0, wage=0.0, pr=0.0, ar=0.0)
ft = {}
for v in CASES:
    c = v["case"]
    L, P, ca, cr, m, bs = rd(c, "ledger"), rd(c, "repayments"), rd(c, "Cash_Annual").set_index("year"), rd(c, "Credit_Annual").set_index("year"), rd(c, "Government_Market").set_index("year"), rd(c, "Balance_Sheets")
    k = rd(c, "Kernel_ON_Annual").set_index("year")
    li = L[(L.payee == "NFC") & (L.payer != "NFC")].groupby("year").paid.sum(); lo = L[(L.payer == "NFC") & (L.payee != "NFC")].groupby("year").paid.sum()
    pi = P[(P.payee == "NFC") & (P.payer != "NFC")].groupby("year").paid.sum(); po = P[(P.payer == "NFC") & (P.payee != "NFC")].groupby("year").paid.sum()
    for y in Y:
        lhs = ca.dep_NFC[y] - ca.dep_NFC[y - 1]
        rhs = li.get(y, 0) + pi.get(y, 0) - lo.get(y, 0) - po.get(y, 0) + cr.executed_nfc[y] - cr.principal_nfc[y] - m.nfc_actual[y]
        W["cash"] = max(W["cash"], abs(lhs - rhs))
    for _, g in bs.groupby(["sector", "instrument"]):
        g = g.sort_values("year")
        for side in ("asset", "liability"):
            W["bs"] = max(W["bs"], (g["open_" + side].values[1:] - g["close_" + side].values[:-1]).__abs__().max() if len(g) > 1 else 0.0)
    W["pay"] = max(W["pay"], (L.paid - L.accrued).max())
    W["neg"] = max(W["neg"], -min(0.0, ca[[x for x in ca if x.startswith("dep_") and x != "dep_FIN"]].min().min(), L.paid.min(), P.paid.min()))
    u = L.assign(u=L.accrued - L.paid).groupby(["payer", "payee", "item"]).u.sum()
    r = P.groupby(["payer", "payee", "item"]).paid.sum()
    stock = u.sub(r, fill_value=0.0)
    W["arr"] = max(W["arr"], -min(0.0, stock.min()))          # no counterparty is repaid more than it is owed
    s = A[(A.case == c)].set_index("year")
    W["credit"] = max(W["credit"], (s.nfc_credit_executed - s.nfc_credit_approved).max(), (cr.principal_nfc - cr.scheduled_nfc - cr.arrears_nfc_close.shift(1).fillna(0)).loc[Y].max())
    W["bank"] = max(W["bank"], -min(0.0, cr.cap_liquidity.loc[Y].min(), cr.cap_capital.loc[Y].min()))
    it = rd(c, "Iterations"); last = it.groupby("year").tail(1)
    res = [x for x in it if x.endswith("_residual")]
    W["conv"] = max(W["conv"], last[res].abs().max().max()); W["it"] = max(W["it"], int(ca.iterations.max()))
    W["bop"] = max(W["bop"], m.boj_underwriting.abs().max(), ca.bop_ca_financed.abs().max())
    W["hhb"] = max(W["hhb"], k.HH_borrow_plan.loc[2027:].abs().max(), k.credit_draw_hh.loc[2027:].abs().max())
    w = L[(L["item"] == "wage") & (L.payer == "NFC")]
    W["wage"] = max(W["wage"], (w.payee != "HH").sum())
    cf = rd(c, "Corporate_Funding_Plan").set_index("year")
    if "INV_retained_unpaid" in k:     # operating cash = accrual internal funds + (cash gap - excluded items)
        sw = next(l for l in open("Config/Jobs.txt") if l.split()[0] == c)
        excl = dict(t.split("=", 1) for t in sw.split()[2:]).get("SPE_INVEST_EXCLUDE", "")   # later setting wins, as in env
        adj = k.INV_cash_gap_ledger - (k.INV_retained_unpaid if "RETAINED" in excl else 0) - (k.INV_noncash_receipts if "NONCASH" in excl else 0)
        d = (k.D_nfc_cash_gap - adj).loc[Y].abs().max(); W["gap"] = max(W["gap"], d)
    ft[c] = s
chk("C1", "NFC deposit change = current+old receipts - current+old payments + loan draw - principal - bond purchase, all cases", W["cash"] < 1e-6, f"{W['cash']:.2e}")
chk("C2", "balance sheet: opening = previous close, all sectors and instruments", W["bs"] < 1e-8, f"{W['bs']:.2e}")
chk("C3", "payment ceiling: paid <= accrued on every ledger line", W["pay"] < 1e-8, f"{W['pay']:.2e}")
chk("C4", "no negative deposit (deposit-issuing FIN excluded) or payment", W["neg"] < 1e-8, f"{W['neg']:.2e}")
chk("C5", "claims symmetry: no payer repays a counterparty more than it left unpaid (by payer, payee, item)", W["arr"] < 1e-6, f"{W['arr']:.2e}")
chk("C6", "credit executed <= approved; principal paid <= due + prior loan arrears", W["credit"] < 1e-6, f"{W['credit']:.2e}")
chk("C7", "bank liquidity and capital capacity never negative", W["bank"] < 1e-8, f"{W['bank']:.2e}")
chk("C8", "convergence: residual within 1e-8 and iterations < 1800 (accepted point)", W["conv"] <= 1.0001e-8 and W["it"] < 1800, f"residual {W['conv']:.2e}, iterations {W['it']}")
chk("C9", "BOJ underwriting = 0 and BOP financing = 0", W["bop"] < 1e-8, f"{W['bop']:.2e}")
chk("C10", "household virtual borrowing room is not used (borrow plan and new loans = 0)", W["hhb"] < 1e-8, f"{W['hhb']:.2e}")
chk("C11", "NFC wage payable has households as the only counterparty", W["wage"] == 0, str(W["wage"]))
chk("C12", "operating cash input = ledger cash gap minus exactly the excluded items (no double use of unpaid / non-cash)", W["gap"] < 1e-6, f"{W['gap']:.2e}")
k0 = rd("AQR0", "Kernel_ON_Annual").set_index("year")
chk("C13", "negative control: without the switch, the 2040 cash gap used for operating cash still holds > 100 of unpaid bills", float(k0.INV_retained_unpaid[2040]) > 100 and abs(k0.D_nfc_cash_gap[2040] - k0.INV_cash_gap_ledger[2040]) < 1e-6,
    f"{k0.INV_retained_unpaid[2040]:.1f}")
with open("Results/Checks.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "check", "status", "value", "note"], lineterminator="\n"); w.writeheader(); w.writerows(OUT)
for o in OUT: print(o["status"], o["id"], o["value"])
