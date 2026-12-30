"""Research only.  Stock-flow closure switches.  Every switch is default OFF and none reads the policy name.
Apply to a stage that already has Recovery_Patch.py, Connect.py and Connect_Household.py:  python3 -I -B Closure_Patch.py <stage>/stages/bank_cb

SPE_RESEARCH_HQLA_UNENCUMBERED=ON (with the existing SPE_BANK_LIQ_BASIS=HQLA)
    Bank-held government bonds count as liquid assets (Basel III LCR Level 1) together with the conditional central-bank facility.
    Bonds pledged for the opening central-bank loan are excluded.  The year-end liquidity used for FX purchases uses the same basis.
    The existing banking-book rate-risk limit SPE_BANK_IRR_LIMIT is measured on all holdings, pledged ones included.
SPE_RESEARCH_GOV_RATE=<rate>
    Market yield on government debt.  The effective rate moves from the baseline rate to the market yield as debt is refinanced
    (refunding share of NativeDebtRoll), for fiscal interest and for the bank's purchase decision.
SPE_RESEARCH_IMPORT_FX=<share>
    Foreign-currency settlement of imports: banks sell FX claims to importers for yen.  Retires bank FX claims, lowers the
    rest-of-world yen deposit and restores the rest-of-world FX cash.  Limited by both.  No currency is created from outside.
SPE_RESEARCH_NFC_COVENANT=ON
    No dividend in a year with loan arrears; otherwise the dividend is capped at operating cash less scheduled principal.
SPE_RESEARCH_BANK_ISSUE=ON
    Only when capital is short of writing off old arrears, households buy bank shares out of deposits, up to their unmet
    equity demand.  Deposits become equity; no money is created.
SPE_RESEARCH_GOV_HH_YIELD=ON
    The existing household asset-choice response uses the market yield on government debt.  Its sensitivity is not observed.
"""
from pathlib import Path
import sys

stage = Path(sys.argv[1])


def patch(name, old, new, count=1):
    p = stage / name
    s = p.read_text()
    assert s.count(old) == count, (name, old[:70], s.count(old))
    p.write_text(s.replace(old, new))


# ---- shared helpers
(stage / "Research_Closure.py").write_text('''"""Research only (default OFF).  Parameters of Closure_Patch."""
import math
import os

HQLA = os.getenv("SPE_RESEARCH_HQLA_UNENCUMBERED", "") == "ON"
GOV_RATE = os.getenv("SPE_RESEARCH_GOV_RATE", "")
GOV_RATE = float(GOV_RATE) if GOV_RATE else None
IMPORT_FX = float(os.getenv("SPE_RESEARCH_IMPORT_FX", "0") or 0.)
if (GOV_RATE is not None and not 0. <= GOV_RATE <= .1) or not 0. <= IMPORT_FX <= 1.:
    raise ValueError("research closure switches out of range")


def effective_rate(base, year):
    if GOV_RATE is None:
        return base
    from NativeDebtRoll import SHARE
    return GOV_RATE - (GOV_RATE - base) * (1. - SHARE) ** max(0, year - 2026)


def import_settlement(result, deps, financing, successor, cohort_rows, fx_cash):
    """Banks sell FX claims to importers; returns (amount, imports paid)."""
    imports = math.fsum(row[5] for key in ("ledger", "repayments") for row in result.get(key, ())
                        if row[2] == "ROW" and "import_content" in row[3])
    held = [i for i, b in enumerate(successor) if b.currency == "FX" and b.holder == "FIN" and b.face > 0.]
    face = math.fsum(successor[i].face for i in held)
    cap = result.get("rowcap_clearing") or {}
    # ROW deposits that the capacity rule restricts are not available (upper bound of what finalize will restrict)
    held_back = (cap.get("restriction_open", 0.) + cap.get("excluded_cash", 0.)
                 + math.fsum(row[5] for row in result.get("repayments", ()) if row[2] == "ROW" and row[1] != "ROW"))
    q = max(0., min(IMPORT_FX * imports, face, deps["ROW"] - held_back - 1e-9))
    if q <= 1e-10:
        return 0., imports
    from dataclasses import replace
    left = q
    for i in held:
        a = min(left, successor[i].face)
        if a <= 0.:
            break
        bond = successor[i]
        successor[i] = replace(bond, face=bond.face - a)
        rest = a
        for row in cohort_rows:
            if row["currency"] == "FX" and row["holder"] == "FIN" and row["origin"] == bond.origin and row["closing"] > 0.:
                b = min(rest, row["closing"])
                row["principal_due"] += b
                row["principal_paid"] += b
                row["closing"] -= b
                rest -= b
        if rest > 1e-8:
            raise ValueError(("FX claim sale without a matching cohort", rest))
        left -= a
    deps["ROW"] -= q
    financing["ROW"] = financing.get("ROW", 0.) - q
    return q, imports
''')

# ---- liquidity basis
patch("NativeCredit.py",
      'if not NativeClosure.on("SPE_BANK_BOOK") or os.getenv("SPE_CB_PURCHASE") or (os.getenv("SPE_CB_FACILITY") and NativeBankLiquidity.hqla_on()):',
      'import Research_Closure as RC\n        if not NativeClosure.on("SPE_BANK_BOOK") or os.getenv("SPE_CB_PURCHASE") or (os.getenv("SPE_CB_FACILITY") and NativeBankLiquidity.hqla_on() and not RC.HQLA):')
patch("NativeCredit.py",
      '        x["bank_bonds_open"] = max(0., get(trial.fin_sector_book, "BANK", "BOND", "A"))\n',
      '        x["bank_bonds_open"] = max(0., get(trial.fin_sector_book, "BANK", "BOND", "A"))\n        if RC.HQLA:   # face pledged for the loan outstanding at the opening is not liquid\n            from NativeCBOps import HAIRCUT_RATIO\n            x["research_pledged_open"] = min(x["bank_bonds_open"], max(0., session.s.get("cb_loan", 0.)) / HAIRCUT_RATIO)\n            x["bank_bonds_open"] -= x["research_pledged_open"]\n')
patch("fin_credit.py",
      '0.20 * max(0., equity_screen) / (duration * 0.01) - x["bank_bonds_open"]))',
      '0.20 * max(0., equity_screen) / (duration * 0.01) - x["bank_bonds_open"] - x.get("research_pledged_open", 0.)))')
patch("NativeBankIncome.py",
      'liquidity=max(0., k["reserves_close"] - parameters["liq_min"] * k["deposits_close"]))',
      'liquidity=max(0., k["reserves_close"] + _research_hqla(trial, k) - parameters["liq_min"] * k["deposits_close"]))')
patch("NativeBankIncome.py", "class Audit:\n",
      'def _research_hqla(trial, k):\n    """Unencumbered bank-held government bonds at the close (research switch, else zero)."""\n    import Research_Closure as RC\n    if not RC.HQLA or getattr(trial, "fin_sector_book", None) is None:\n        return 0.\n    from fin_sector import get\n    from NativeCBOps import HAIRCUT_RATIO\n    return max(0., get(trial.fin_sector_book, "BANK", "BOND", "A") - k.get("cb_loan_close", 0.) / HAIRCUT_RATIO)\n\n\nclass Audit:\n')

# ---- government market yield
patch("AgentYear.py",
      'r=float(fa.loc[s,"borrowing_rate"]); y=float(fa.loc[s,"asset_yield"])',
      'r=float(fa.loc[s,"borrowing_rate"]); y=float(fa.loc[s,"asset_yield"])\n                    if s in ("CENTRAL","LOCAL"):\n                        from Research_Closure import effective_rate\n                        r=effective_rate(r,year)')
patch("NativeCredit.py", "government_purchase=govt_purchase, bond_coupon=.00698,",
      'government_purchase=govt_purchase, bond_coupon=__import__("Research_Closure").effective_rate(.00698, year),')

# ---- import settlement in FX
patch("NativeROWFunding.py",
      "            if RR.FX_BUDGET is not None:\n                fx_open",
      "            import Research_Closure as RC\n            sold_fx, imports_paid = (RC.import_settlement(result, deps, financing, successor, cohort_rows,\n                                                          opening.get(\"research_row_fx_cash\", RR.FX_BUDGET))\n                                     if RC.IMPORT_FX and RR.FX_BUDGET is not None else (0., 0.))\n            if RR.FX_BUDGET is not None:\n                fx_open")
patch("NativeROWFunding.py", "fx_close = fx_open - bought_fx\n", "fx_close = fx_open - bought_fx + sold_fx\n")
patch("NativeROWFunding.py", "row_fx_cash_gap=fx_open-bought_fx-closing[\"research_row_fx_cash\"])",
      "row_fx_import_received=sold_fx, row_fx_imports_paid=imports_paid,\n                    row_fx_cash_gap=fx_open-bought_fx+sold_fx-closing[\"research_row_fx_cash\"])")
print("patched")

# ---- firm dividend covenant (payment-default stopper, debt service before dividends)
patch("AgentYear.py",
      '                state.cash_state["nfc_div_plan"] = dict(dividend_trace)\n',
      '''                if os.getenv("SPE_RESEARCH_NFC_COVENANT") == "ON":
                    before_cov = dividend_trace["div_declared"]
                    cap_cov = before_cov
                    if credit_session is not None and credit_session.s.get("arrears_nfc", 0.) > 1e-8:
                        cap_cov = 0.
                    elif corporate_funding_rows and credit_rows:
                        cap_cov = max(0., float(corporate_funding_rows[-1]["operating_cash"])
                                      - float(credit_rows[-1].get("scheduled_nfc", 0.)))
                    dividend_trace["div_declared"] = min(before_cov, cap_cov)
                    dividend_trace["research_covenant_withheld"] = before_cov - dividend_trace["div_declared"]
                state.cash_state["nfc_div_plan"] = dict(dividend_trace)
''')
print("covenant patched")

# ---- bank capital raising from households, ahead of the existing write-off
patch("AgentYear.py", "written = RR.year_end(year, trial, credit_session, bank_income_audit,\n",
      'written = RR.year_end(year, trial, credit_session, bank_income_audit, research_equity_demand=(hh_asset_rows[-1].get("equity_demand", 0.) if hh_asset_rows and hh_asset_rows[-1].get("year") == year else 0.), others=\n')
patch("Research_Recovery.py", "def year_end(year, trial, session, audit, others=()):\n", '''def year_end(year, trial, session, audit, others=(), research_equity_demand=0.):
''')
patch("Research_Recovery.py", "    if YEARS:\n        arrears = s.get(\"arrears_nfc\", 0.)\n",
      '''    session.research_bank_issue = 0.
    if YEARS and os.getenv("SPE_RESEARCH_BANK_ISSUE") == "ON" and last["earnings"] > 0.:
        # Households subscribe new bank shares with deposits, up to their own unmet equity demand of the year, and only as far as
        # the aged arrears cannot be written off without using the capital buffer.  Nothing is created: deposits become equity.
        aged = max(0., min(s.get("arrears_nfc", 0.), HIST.get(year - YEARS, 0.)))
        need = max(0., last["k_min"] * (1. + 2.5 / 4.5) * last["assets"] + aged - last["equity"]) if aged > 1e-9 else 0.
        raised = max(0., min(need, research_equity_demand, trial.cash_state["dep"]["HH"], trial.led.A["HH"]["DEP"]))
        if raised > 1e-9:
            trial.led.A["HH"]["DEP"] -= raised
            trial.led.fin_sync()
            trial.cash_state["dep"]["HH"] -= raised
            trial.cash_state["research_hh_bank_shares"] = trial.cash_state.get("research_hh_bank_shares", 0.) + raised
            for sector in ("HH", "FIN"):
                trial.nw_prev[sector] = trial._nw(sector)
            s["equity"] += raised
            s["deposits"] -= raised
            for other in (audit, *others):
                if other is None:
                    continue
                for key, closing_book in getattr(other.book, "closing", {}).items():
                    if key[1] == year:
                        if closing_book.get("equity") is not None:
                            closing_book["equity"] += raised
                        if closing_book.get("deposits") is not None:
                            closing_book["deposits"] -= raised
            last["equity"] += raised
            session.research_bank_issue = raised
    if YEARS:
        arrears = s.get("arrears_nfc", 0.)
''')
patch("AgentYear.py", 'credit_rows[-1]["research_writeoff_nfc"] = written\n',
      'credit_rows[-1]["research_writeoff_nfc"] = written\n                credit_rows[-1]["research_bank_issue"] = getattr(credit_session, "research_bank_issue", 0.)\n                if credit_rows[-1]["research_bank_issue"] and hh_asset_rows:   # the household deposit book carries the subscription\n                    hh_asset_rows[-1]["research_bank_share_purchase"] = credit_rows[-1]["research_bank_issue"]\n                    hh_asset_rows[-1]["deposit_close"] -= credit_rows[-1]["research_bank_issue"]\n                credit_rows[-1]["research_hh_bank_shares"] = trial.cash_state.get("research_hh_bank_shares", 0.)\n')
print("bank issue patched")

# ---- household demand responds to the market yield (same existing portfolio-score rule, yield instead of the contract coupon)
patch("CashBridge.py", "            choice = primary(hh_cash, external_config[\"hh_target\"], ledger._open[(\"HH\",\"BOND\")][0],\n",
      "            if os.getenv(\"SPE_RESEARCH_GOV_HH_YIELD\") == \"ON\":\n                import NativeHousehold\n                from Research_Closure import effective_rate\n                NativeHousehold.P[\"bond_model_coupon\"] = effective_rate(.00698, year)\n            choice = primary(hh_cash, external_config[\"hh_target\"], ledger._open[(\"HH\",\"BOND\")][0],\n")
print("household yield response patched")
