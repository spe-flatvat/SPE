"""Apply the M-26e research switches to a COPY of the M-26d research stage.  Usage: python3 -I -B apply_m26e.py <stage dir>"""
import shutil, sys
from pathlib import Path

stage = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent


def patch(name, old, new, count=1):
    path = stage / name
    text = path.read_text(encoding="utf-8")
    if text.count(old) != count:
        raise SystemExit(f"anchor mismatch in {name}: {old!r} found {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")


shutil.copy(here / "M26E.py", stage / "M26E.py")

# 1. intra-year settlement of the financial sector
patch("CashBridge.py", "ss_finance=None, fund_quote=None):\n    year = ledger.year",
      "ss_finance=None, fund_quote=None, m26e=None):\n    year = ledger.year")
patch("CashBridge.py", """        M26B.wrap(unid_ident_factory({year: nominal}, 642.4147, 10.1608, .5126 + .2332)))
    if booking:""", """        M26B.wrap(unid_ident_factory({year: nominal}, 642.4147, 10.1608, .5126 + .2332)))
    m26e_draw = 0.
    if m26e is not None and year > 2026:
        import M26E
        def _m26e_settle(draw):
            f = dict(financing_for_settlement)
            f["FIN"] = f.get("FIN", 0.) + draw
            return settlement(opening_for_settlement, year, claims_for_settlement, f, options, SHARES, noncash,
                              M26B.wrap(unid_ident_factory({year: nominal}, 642.4147, 10.1608, .5126 + .2332)))
        closing, result = M26E.fund(_m26e_settle, closing, result, opening_for_settlement["dep"].get("FIN", 0.), *m26e)
        m26e_draw = result["m26e_finliq"]["draw"]
    if booking:""")
patch("CashBridge.py", '            cf_financing["GOV"]+=plan["unabsorbed"]\n',
      '            cf_financing["GOV"]+=plan["unabsorbed"]\n            if m26e_draw:\n                cf_financing["FIN"]=cf_financing.get("FIN",0.)+m26e_draw\n')
patch("AgentYear.py", 'pension_draw, pension_drawn, pension_forgone, getattr(trial,"ss_finance",None), fund_quote)\n',
      'pension_draw, pension_drawn, pension_forgone, getattr(trial,"ss_finance",None), fund_quote,\n'
      '        m26e=(trial.fin_sector_book, __import__("M26E").known_disposals(trial, ledger)) if __import__("M26E").finliq() and getattr(trial,"fin_sector_book",None) is not None else None)\n'
      '    if __import__("M26E").finliq() and "m26e_finliq" in trial.cash_result:\n'
      '        row.update({"M26E_fin_"+key:value for key,value in trial.cash_result["m26e_finliq"].items()})\n')
with open(stage / "M26E.py", "a", encoding="utf-8") as h:
    h.write('''

def known_disposals(trial, ledger):
    from NativeDebtRoll import SHARE, enabled
    total = SHARE * ledger._open[("FIN", "BOND")][0] if enabled() else 0.
    total += (getattr(trial, "f_repay_paid", {}) or {}).get("FIN", 0.)
    total += (getattr(trial, "surplus_paid", {}) or {}).get("FIN", 0.)
    return total
''')

# 2. the draw is part of the same facility loan: collateral, ceiling, interest and next-year repayment
patch("NativeCredit.py", "        operations, cb = NativeCBOps.plan(x, choice, session.p, base, probe, trial.fin_sector_book, disposals)\n",
      '        if "m26e_finliq" in trial.cash_result:\n            x["m26e_settle_draw"] = trial.cash_result["m26e_finliq"]["draw"]\n'
      "        operations, cb = NativeCBOps.plan(x, choice, session.p, base, probe, trial.fin_sector_book, disposals)\n")
patch("NativeCBOps.py", """    if conditional:
        draw = min(draw, limit) if solvent else 0.
""", """    if conditional:
        draw = min(draw, limit) if solvent else 0.
    settle = x.get("m26e_settle_draw", 0.)
    if settle:
        if not (facility and conditional and solvent) or settle > collateral + 1e-8:
            raise ValueError(("M-26e settlement draw outside the facility rules", settle, collateral, solvent))
        draw = settle + min(need, max(0., min(collateral, limit) - settle))
        extra["cb_settlement_draw"] = settle
""")

# 3. unforeseen business shortfall goes to the existing screen
patch("StagedNFC.py", """    effective = min(approval, request, current["credit_request"])""",
      """    if __import__("M26E").inyear():
        request = max(request, current["credit_request"])
    effective = min(approval, request, current["credit_request"])""")

# 4. sector attribution of undelivered investment
patch("AgentYear.py", "                    **split))\n            if diagnostic.mode:",
      """                    **split))
                if __import__("M26E").active():
                    investment_rows[-1].update(firm_fin_undelivered=math.fsum(v["identified_unfulfilled"]+v["supply_short"] for v in firm_capex if v["payer"]=="FIN"),
                        firm_nfc_undelivered=math.fsum(v["identified_unfulfilled"]+v["supply_short"] for v in firm_capex if v["payer"]=="NFC"))
            if diagnostic.mode:""")
patch("M26D.py", "    unfilled = max(0.0, placed_ord - delivered_ord)\n",
      """    unfilled = max(0.0, placed_ord - delivered_ord)
    if __import__("M26E").attrib():
        fin_part = float(ledger["firm_fin_undelivered"]) / price * (placed_ord / placed if placed > 0 else 0.0)
        row["M26E_backlog_excluded_fin"] = min(unfilled, fin_part)
        unfilled -= row["M26E_backlog_excluded_fin"]
""")


# 5. borrowed settlement funds are not own cash: they do not raise the existing own-cash limit on FIN dividends
patch("NativeCredit.py", "        dividend_limit = min(dividend_limit, max(0., own_cash))\n",
      '        if "m26e_finliq" in trial.cash_result:\n            own_cash -= trial.cash_result["m26e_finliq"]["draw"]\n            result["fin_cash_borrowed_excluded"] = trial.cash_result["m26e_finliq"]["draw"]\n'
      "        dividend_limit = min(dividend_limit, max(0., own_cash))\n")
print("applied M-26e")
