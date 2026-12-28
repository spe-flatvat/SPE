"""Single-year accounting tests for the three default-OFF switches.
usage: python -I -B unit_tests.py RUNTIME_DIR OUT_CSV      (runs each part in its own interpreter, switches are read at import)"""
import csv, json, os, subprocess, sys, tempfile
from math import fsum

TOL = 1e-9


def check(rows, part, case, name, got, want):
    ok = abs(got - want) <= 1e-8 if isinstance(want, (int, float)) else got == want
    rows.append([part, case, name, got, want, "PASS" if ok else "FAIL"])


def part_a(rows):
    """ROW bid: previous-year household demand inside the existing total limit."""
    import NativeROWFunding as R
    base = 1000.0                                   # limit = 2.3 % of 1000 = 23
    for case, demand, dep, need in (("demand_above_quota", 15.0, dict(HH=100., NFC=100., FIN=100.), 50.),
                                    ("demand_below_quota", 1.0, dict(HH=100., NFC=100., FIN=100.), 50.),
                                    ("others_without_cash", 15.0, dict(HH=100., NFC=0., FIN=0.), 50.),
                                    ("household_without_cash", 15.0, dict(HH=0., NFC=100., FIN=100.), 50.),
                                    ("need_below_limit", 15.0, dict(HH=100., NFC=100., FIN=100.), 10.)):
        dep = dict(dep, ROW=0.)
        opening = dict(dep=dep, arrears=[dict(year=2039, payer="ROW", payee="NFC", item="exports", out=need)],
                       row_fa_base_GDP=base, hh_foreign_demand_prior=demand)
        settle, order = R.prepare(2040, opening, dict(dep=dict(dep)), dict(HH=0., NFC=0.), 0., 0., 0.)
        w = dict(order.within)
        total = w["hh_bid"] + w["nfc_bid"] + w["fin_bid"]
        check(rows, "A", case, "total_bid_not_above_limit", int(total <= w["fa_limit"] + TOL), 1)
        check(rows, "A", case, "limit_unchanged", w["fa_limit"], 23.0)
        for k in ("hh", "nfc", "fin"):
            check(rows, "A", case, k + "_bid_within_own_cash", int(w[k + "_bid"] <= dep[k.upper()] + TOL), 1)
        closing = dict(dep=dict(settle["dep"]), arrears=[dict(x) for x in opening["arrears"]])
        result = dict(annual={}, row_bond_service={})
        financing = dict(HH=0., NFC=0., FIN=0., ROW=0.)
        R.finish(2040, order, opening, closing, result, financing)
        f = result["row_funding"]
        check(rows, "A", case, "deposits_conserved", fsum(closing["dep"].values()), fsum(dep.values()))
        check(rows, "A", case, "claims_extinguished_equal_issue", fsum(v for _, v in result["row_funding_extinguished"]), f["issue"])
        check(rows, "A", case, "claim_left", fsum(x["out"] for x in closing["arrears"]), need - f["issue"])
        check(rows, "A", case, "bonds_equal_issue", f["row_bond_face"], f["issue"])
        check(rows, "A", case, "holders_sum", f["hh_issue"] + f["nfc_issue"] + f["fin_issue"], f["issue"])
        check(rows, "A", case, "nfc_receipt_is_issue_less_own_purchase", f["nfc_cash_credit"], f["issue"] - f["nfc_issue"])
        rows.append(["A", case, "info:bids", json.dumps({k: round(v, 6) for k, v in w.items()}), "", ""])


def part_b(rows):
    """Dividend changes go to the identified clearing recipients by one rule, both signs; foreign holders not assigned."""
    import Enterprise as E
    claims = [("NFC", "CLR", "property_income_paid", 100.), ("CLR", "HH", "property_income_received", 60.),
              ("CLR", "FIN", "property_income_received", 30.), ("CLR", "ROW", "property_income_received", 10.)]
    for case, os_nfc, plan in (("zero_change", 200., None), ("decrease", 60., None), ("increase_test_input", 200., 130.),
                               ("decrease_with_plan", 200., 70.)):
        basis = dict(NFC=(os_nfc, 0., 0.), FIN=(0., 0., 0.))
        passed = {}
        out, prepared, _ = E.accrue(2040, claims, basis, "DIV", (), None, plan, passed)
        profile = [p for s, _, p in prepared if s == "NFC"][0]
        declared = plan if plan is not None else profile["dividends_declared"]
        excess = declared - 100.
        got = lambda q: fsum(a for p, qq, l, a in out if p == "CLR" and qq == q)
        check(rows, "B", case, "nfc_outlay", fsum(a for p, q, l, a in out if p == "NFC"), 100. + excess)
        check(rows, "B", case, "domestic_recipients_change", got("HH") + got("FIN") - 90., excess)
        check(rows, "B", case, "pro_rata_HH", got("HH") - 60., excess * 60 / 90)
        check(rows, "B", case, "foreign_recipient_unchanged", got("ROW"), 10.)
        check(rows, "B", case, "passed_excess", passed.get("excess", 0.), excess)
        rows.append(["B", case, "info:declared", declared, "", ""])
    # accrued = paid + unpaid (settlement lines as CashBridge delivers them)
    basis = dict(NFC=(200., 0., 0.), FIN=(0., 0., 0.))
    out, prepared, _ = E.accrue(2040, claims, basis, "DIV", (), None, 80., {})
    for case, paid in (("fully_paid", 80.), ("part_unpaid", 50.), ("unpaid", 0.)):
        result = dict(ledger=[(2040, "NFC", "CLR", E.KEY, 80., paid)], repayments=[])
        closing = dict(dep=dict(NFC=0., FIN=0.), arrears=[dict(payer="NFC", item=E.KEY, out=80. - paid)] if paid < 80 else [])
        row = dict(zip(E.SCHEMA.split(), [r for r in E.close(2040, prepared, result, dict(dep={}), closing) if r[1] == "NFC"][0]))
        check(rows, "B", case, "declared", row["dividend_declared"], 80.)
        check(rows, "B", case, "paid_plus_unpaid", row["explicit_dividend_paid"] + row["explicit_dividend_close"], 80.)


def part_c(rows):
    """Conditional secured borrowing against the bank's own government bonds."""
    import fin_sector as F, NativeCBOps as C
    p = dict(liq_min=.13, leak=0.)
    for case, bonds, signed, demand, equity, capital, prior in (
            ("no_shortage", 500., 100., 50., 20., 1., 0.), ("shortage_full", 500., 0., 100., 20., 1., 0.),
            ("ceiling", 500., -40., 900., 20., 1., 0.), ("collateral", 10., -40., 400., 20., 1., 0.),
            ("insolvent", 500., -40., 400., -1., -1., 0.), ("repay_and_redraw", 500., -5., 50., 20., 1., 30.)):
        book = F.new_book()
        for s, i, k, v in (("BANK", "BOND", "A", bonds), ("BANK", "RESERVES", "A", 400.), ("BOJ", "RESERVES", "L", 400. ),
                           ("BOJ", "BOND", "A", C.BOJ_PAIR), ("BANK", "BOJLOAN", "L", prior), ("BOJ", "BOJLOAN", "A", prior)):
            F.set_(book, s, i, k, v)
        x = dict(demand_hh=0., demand_nfc=demand)
        choice = dict(government_voluntary=0., government_purchase=0., external_actual=0.)
        probe = dict(signed_liquidity_at_screen=signed, cap_borrower_hh=0., cap_borrower_nfc=1e9, signed_capital_at_screen=capital)
        base = dict(deposits=1000., equity=equity, cb_loan=prior)
        _, r = C.plan(x, choice, p, base, probe, book)
        new = C.close(book, r)
        check(rows, "C", case, "interest_rate", r["cb_interest"], C.RATE * prior)
        check(rows, "C", case, "draw_within_haircut_collateral", int(r["cb_draw"] <= .93 * bonds + TOL), 1)
        check(rows, "C", case, "draw_within_ceiling", int(r["cb_draw"] <= .10 * 1000 + TOL), 1)
        check(rows, "C", case, "pledged_not_above_holdings", int(r["cb_draw"] / .93 <= bonds + TOL), 1)
        check(rows, "C", case, "no_need_or_insolvent_no_draw", int((r["cb_need"] > 0 and equity > 0) or r["cb_draw"] == 0), 1)
        check(rows, "C", case, "loan_symmetric", F.get(new, "BANK", "BOJLOAN", "L"), F.get(new, "BOJ", "BOJLOAN", "A"))
        check(rows, "C", case, "loan_stock_is_this_years_draw", F.get(new, "BOJ", "BOJLOAN", "A"), r["cb_draw"])
        check(rows, "C", case, "reserves_symmetric", F.get(new, "BANK", "RESERVES", "A"), F.get(new, "BOJ", "RESERVES", "L"))
        check(rows, "C", case, "bank_bonds_not_sold", F.get(new, "BANK", "BOND", "A"), bonds)
        rows.append(["C", case, "info:draw/need/reason", f'{r["cb_draw"]:.4f}/{r["cb_need"]:.4f}/{r["cb_reason"]}', "", ""])


ENV = {"A": dict(SPE_ROW_FUNDING="CASH", SPE_ROW_FA="GDP:0.023", SPE_ROW_FA_ALLOC="SECTOR", SPE_ROW_FA_HH="WITHIN"),
       "B": dict(SPE_DIV_SYMMETRIC="ON"),
       "C": dict(SPE_CB_FACILITY="COND", SPE_CB_RATE=".0175")}

if __name__ == "__main__":
    runtime, out = sys.argv[1], sys.argv[2]
    part = os.getenv("UNIT_PART")
    if part:
        sys.path.insert(0, runtime)
        rows = []
        {"A": part_a, "B": part_b, "C": part_c}[part](rows)
        with open(out, "a", newline="") as h:
            csv.writer(h).writerows(rows)
        sys.exit(0)
    with open(out, "w", newline="") as h:
        csv.writer(h).writerow(["part", "case", "check", "got", "want", "result"])
    sna = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
    sna.write("sector,item,value_trn\n" + "".join(f"{s},div,1\n{s},withdraw,0\n{s},prop_paid,1\n" for s in ("NFC", "FIN")))
    sna.close()
    for name, env in ENV.items():
        e = {k: v for k, v in os.environ.items() if not k.startswith("SPE_")}
        e.update(env, UNIT_PART=name, SPE_PROFIT_SNA=sna.name)
        subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), runtime, out], env=e, check=True)
    os.unlink(sna.name)
    res = [r for r in csv.reader(open(out))][1:]
    print("PASS", sum(r[5] == "PASS" for r in res), "FAIL", sum(r[5] == "FAIL" for r in res))
    for r in res:
        if r[5] == "FAIL" or r[2].startswith("info"):
            print(r)
