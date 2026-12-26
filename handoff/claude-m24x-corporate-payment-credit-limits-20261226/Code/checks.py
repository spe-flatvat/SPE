"""M24x self checks.  checks.py RUNS   (from the delivery root).  Python -I -B.  Self check, not an independent verification."""
import csv, glob, hashlib, os, re, sys
import pandas as pd

R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
JOBS = {l.split()[0]: l.split() for l in open("Config/Jobs.txt", encoding="utf-8") if l.strip()}
ENV = {t: dict(x.split("=", 1) for x in v[2:]) for t, v in JOBS.items()}
OUT = []


def chk(i, what, ok, value, note=""):
    OUT.append(dict(id=i, check=what, status="PASS" if ok else "FAIL", value=value, note=note))


def rd(c, f):
    return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)


fa = sorted(os.path.basename(p) for p in glob.glob(f"{R}/X_TRQ2/*.csv")); fb = sorted(os.path.basename(p) for p in glob.glob(f"{R}/X_XRG2/*.csv"))
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
same = sum(h(f"{R}/X_TRQ2/{f}") == h(f"{R}/X_XRG2/{f}") for f in fa if f in fb)
chk("R1", "all M24x switches unset (XRG2) reproduces the M24w run TRQ2 byte for byte", fa == fb and same == len(fa), f"{same}/{len(fa)}")

W = dict.fromkeys("cash bs pay neg arr credit bank conv bop hhb gap leak xleak base div order prin stop param sep loan screen".split(), 0.0)
W["it"] = 0; n = dict(div=0, order=0, stop=0, sq=0)
for v in CASES:
    c, env = v["case"], ENV[v["case"]]
    L, P = rd(c, "ledger"), rd(c, "repayments")
    ca = rd(c, "Cash_Annual").set_index("year"); cr = rd(c, "Credit_Annual").set_index("year"); m = rd(c, "Government_Market").set_index("year")
    bs, k = rd(c, "Balance_Sheets"), rd(c, "Kernel_ON_Annual").set_index("year")
    li = L[(L.payee == "NFC") & (L.payer != "NFC")].groupby("year").paid.sum(); lo = L[(L.payer == "NFC") & (L.payee != "NFC")].groupby("year").paid.sum()
    pi = P[(P.payee == "NFC") & (P.payer != "NFC")].groupby("year").paid.sum(); po = P[(P.payer == "NFC") & (P.payee != "NFC")].groupby("year").paid.sum()
    for y in Y:
        rhs = li.get(y, 0) + pi.get(y, 0) - lo.get(y, 0) - po.get(y, 0) + cr.executed_nfc[y] - cr.principal_nfc[y] - m.nfc_actual[y]
        W["cash"] = max(W["cash"], abs(ca.dep_NFC[y] - ca.dep_NFC[y - 1] - rhs))
    for _, g in bs.groupby(["sector", "instrument"]):
        g = g.sort_values("year")
        for side in ("asset", "liability"):
            if len(g) > 1:
                W["bs"] = max(W["bs"], abs(g["open_" + side].values[1:] - g["close_" + side].values[:-1]).max())
    W["pay"] = max(W["pay"], (L.paid - L.accrued).max())
    W["neg"] = max(W["neg"], -min(0.0, ca[[x for x in ca if x.startswith("dep_") and x != "dep_FIN"]].min().min(), L.paid.min(), P.paid.min()))
    stock = L.assign(u=L.accrued - L.paid).groupby(["payer", "payee", "item"]).u.sum().sub(P.groupby(["payer", "payee", "item"]).paid.sum(), fill_value=0.0)
    W["arr"] = max(W["arr"], -min(0.0, stock.min()))
    prior_arr = cr.arrears_nfc_close.shift(1).fillna(0.0)
    W["credit"] = max(W["credit"], (cr.executed_nfc - cr.approved_nfc).loc[Y].max(), (cr.principal_nfc - cr.scheduled_nfc - prior_arr).loc[Y].max())
    W["bank"] = max(W["bank"], -min(0.0, cr.cap_liquidity.loc[Y].min(), cr.cap_capital.loc[Y].min()))
    it = rd(c, "Iterations"); last = it.groupby("year").tail(1)
    W["conv"] = max(W["conv"], last[[x for x in it if x.endswith("_residual")]].abs().max().max()); W["it"] = max(W["it"], int(ca.iterations.max()))
    W["bop"] = max(W["bop"], m.boj_underwriting.abs().max(), ca.bop_ca_financed.abs().max())
    W["hhb"] = max(W["hhb"], k.HH_borrow_plan.loc[2027:].abs().max(), k.credit_draw_hh.loc[2027:].abs().max())
    excl = env.get("SPE_INVEST_EXCLUDE", "")
    adj = k.INV_cash_gap_ledger - (k.INV_retained_unpaid if "RETAINED" in excl else 0) - (k.INV_noncash_receipts if "NONCASH" in excl else 0)
    W["gap"] = max(W["gap"], (k.D_nfc_cash_gap - adj).loc[Y].abs().max())
    # bank reserve leak: 0 when switched off (reserves then do not move on new credit), 5 % of approved credit otherwise
    if env.get("SPE_BANK_LEAK") == "OFF":
        W["xleak"] = max(W["xleak"], cr.reserve_leak_memo.loc[Y].abs().max())
    else:
        W["leak"] = max(W["leak"], (cr.reserve_leak_memo - 0.05 * cr.executed_total).loc[Y].abs().max())
    # loan stock identity
    d = cr.loans_nfc_close.diff() - (cr.executed_nfc - cr.principal_nfc + cr.legacy_loan_net_nfc)
    W["loan"] = max(W["loan"], d.loc[2028:].abs().max())
    # credit screen: approval within request, screened amount and each bank cap
    W["screen"] = max(W["screen"], (cr.approved_nfc - cr.demand_nfc).loc[Y].max(), (cr.approved_nfc - cr.bank_nfc_screened).loc[Y].max(),
                      (cr.approved_nfc - cr.cap_liquidity).loc[Y].max(), (cr.approved_nfc - cr.cap_capital).loc[Y].max())
    lev = float(env.get("SPE_LEV_NFC", 6)); m_ = env.get("SPE_BANK_LIQ_MIN")
    W["param"] = max(W["param"], (cr.debt_nfc_limit - lev * cr.screening_base_nfc.clip(lower=0)).loc[Y].abs().max(),
                     0.0 if m_ is None else (cr.liq_min_parameter.loc[Y] - float(m_)).abs().max())
    w = L[(L["item"] == "wage") & (L.payer == "NFC")]
    if env.get("SPE_NFC_DIV") == "OCF":
        e = rd(c, "enterprise_profit"); e = e[e.sector == "NFC"].set_index("year")
        div = "profit_linked_dividend"
        for y in range(2028, 2056):
            flow = 0.0
            for t in (L[L.year == y - 1], P[P.year == y - 1]):
                flow += t[(t.payee == "NFC") & (t.payer != "NFC")].paid.sum()
                flow -= t[(t.payer == "NFC") & (t.payee != "NFC") & (t["item"] != div) & ~t["item"].str.startswith("capex_purchase")].paid.sum()
            W["div"] = max(W["div"], e.dividend_declared[y] - max(0.0, flow)); n["div"] += 1
    if "DIV_JUNIOR" in env.get("SPE_NFC_ORDER", ""):
        u = L[(L.payer == "NFC") & ~L["item"].str.startswith(("capex_purchase", "consumption_incl_vat", "patient_charge"))]
        other = u[u["item"] != "profit_linked_dividend"].assign(u=lambda t: t.accrued - t.paid).groupby("year").u.sum()
        divp = u[u["item"] == "profit_linked_dividend"].groupby("year").paid.sum()
        for y in Y:
            if other.get(y, 0.0) > 1e-6:
                W["order"] = max(W["order"], divp.get(y, 0.0)); W["prin"] = max(W["prin"], cr.principal_nfc[y]); n["order"] += 1
    if env.get("SPE_BANK_ARREARS") == "STOP":
        for y in Y:
            if prior_arr[y] > 1e-8:
                W["stop"] = max(W["stop"], cr.approved_nfc[y]); n["stop"] += 1
    if v["policy"] == "SQ":
        bad = [x for x in env if re.match(r"SPE_(F|N3|MED)_", x)]
        pt = rd(c, "Policy_Tax"); med = pt[[x for x in pt if x.startswith("medical_")]].abs().max().max()
        W["sep"] = max(W["sep"], len(bad), med); n["sq"] += 1

chk("C1", "NFC deposit change = current+old receipts - current+old payments + loan draw - principal - bond purchase", W["cash"] < 1e-6, f"{W['cash']:.2e}")
chk("C2", "balance sheet: opening = previous close, all sectors and instruments", W["bs"] < 1e-8, f"{W['bs']:.2e}")
chk("C3", "payment ceiling: paid <= accrued on every ledger line", W["pay"] < 1e-8, f"{W['pay']:.2e}")
chk("C4", "no negative deposit (deposit-issuing FIN excluded) or payment", W["neg"] < 1e-8, f"{W['neg']:.2e}")
chk("C5", "claims symmetry: no payer repays a counterparty more than it left unpaid", W["arr"] < 1e-6, f"{W['arr']:.2e}")
chk("C6", "credit executed <= approved; principal paid <= scheduled + prior loan arrears", W["credit"] < 1e-6, f"{W['credit']:.2e}")
chk("C7", "bank liquidity and capital capacity never negative", W["bank"] < 1e-8, f"{W['bank']:.2e}")
chk("C8", "convergence: residual within 1e-8 and iterations < 1800 (accepted point)", W["conv"] <= 1.0001e-8 and W["it"] < 1800, f"residual {W['conv']:.2e}, iterations {W['it']}")
chk("C9", "BOJ underwriting = 0 and BOP financing = 0", W["bop"] < 1e-8, f"{W['bop']:.2e}")
chk("C10", "household virtual borrowing room is not used", W["hhb"] < 1e-8, f"{W['hhb']:.2e}")
chk("C11", "operating cash input = ledger cash gap minus exactly the excluded items", W["gap"] < 1e-6, f"{W['gap']:.2e}")
chk("C12", "SPE_BANK_LEAK=OFF: no reserve leak", W["xleak"] < 1e-12, f"{W['xleak']:.2e}")
chk("C13", "negative control: without the switch the leak is 5 % of executed new credit", W["leak"] < 1e-6, f"{W['leak']:.2e}")
chk("C14", "NFC loan stock change = executed - principal + legacy movement", W["loan"] < 1e-6, f"{W['loan']:.2e}")
chk("C15", "NFC approval <= request, screened amount, liquidity cap, capital cap", W["screen"] < 1e-6, f"{W['screen']:.2e}")
chk("C16", "borrower limit = multiple x income base; required-reserve ratio = setting", W["param"] < 1e-6, f"{W['param']:.2e}")
chk("C17", "dividend condition: declared <= previous year's operating cash flow (2028-55)", W["div"] < 1e-6 and n["div"] > 0, f"{W['div']:.2e} ({n['div']} case-years)")
chk("C18", "junior dividends: none paid in a year with other current bills unpaid", W["order"] < 1e-6 and n["order"] > 0, f"{W['order']:.2e} ({n['order']} case-years)")
chk("C19", "junior principal: none paid in a year with current bills unpaid", W["prin"] < 1e-6 and n["order"] > 0, f"{W['prin']:.2e} ({n['order']} case-years)")
chk("C20", "arrears stop: no new NFC credit while principal is in arrears at the opening", W["stop"] < 1e-8 and n["stop"] > 0, f"{W['stop']:.2e} ({n['stop']} years)")
src = open("Overlay/NativePayPolicy.py", encoding="utf-8").read().split('"""', 2)[2]
named = re.findall(r"['\"](SQ|F|N3)['\"]|SPE_(?:NATIVE_TAX_POLICY|F_|N3_|MED_)", src)
chk("C21", "policy separation: SQ runs carry no F/N3/medical switch, medical tax columns are 0; the new module names no policy",
    W["sep"] == 0 and not named and n["sq"] > 0, f"{W['sep']:.2e}, names in module {len(named)} ({n['sq']} SQ cases)")
with open("Results/Checks.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=["id", "check", "status", "value", "note"], lineterminator="\n"); wr.writeheader(); wr.writerows(OUT)
for o in OUT:
    print(o["status"], o["id"], o["value"])
