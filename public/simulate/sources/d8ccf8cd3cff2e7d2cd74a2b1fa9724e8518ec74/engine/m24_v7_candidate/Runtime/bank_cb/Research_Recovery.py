"""Research only (default OFF): FX receipts bought by banks, and write-off of aged NFC arrears."""
import math
import os

FX = float(os.getenv("SPE_RESEARCH_FX", "0") or 0.)
FX_INCOME = float(os.getenv("SPE_RESEARCH_FX_INCOME", "0") or 0.)
FX_CHARGE = float(os.getenv("SPE_RESEARCH_FX_CHARGE", ".08") or .08)
YEARS = int(os.getenv("SPE_RESEARCH_WRITEOFF", "0") or 0)
if not (0. <= FX <= 1. and 0. <= FX_INCOME <= 1. and 0. < FX_CHARGE <= 1. and 0 <= YEARS <= 20):
    raise ValueError("research recovery switches out of range")
FX_BUDGET = os.getenv("SPE_RESEARCH_ROW_FX_STOCK", "")
FX_BUDGET = float(FX_BUDGET) if FX_BUDGET else None
if FX_BUDGET is not None and (not math.isfinite(FX_BUDGET) or FX_BUDGET < 0.):
    raise ValueError("SPE_RESEARCH_ROW_FX_STOCK must be a finite nonnegative stock")
BANK = {}      # accepted bank position of a year, used only by the following year
HIST = {}      # year -> past-due NFC principal left at the year end


def capacity(year, stock):
    b = BANK.get(year - 1)
    if not b:
        return 0.
    spare = b["equity"] - b["k_min"] * b["assets"] - FX_CHARGE * stock
    return max(0., min(spare / FX_CHARGE, b["free_liq"] / b["liq_min"]))


def share_of(item):
    if item == "exports":
        return FX
    return FX_INCOME if item.startswith("property_income_external") else 0.


def convert(year, opening, closing, stock):
    """Return [(payee, item, vintage, amount)] and reduce the claims.  Only invoices first due this year."""
    billed = {}
    for c in opening["arrears"]:
        if c["payer"] == "ROW" and c["year"] == year - 1:
            key = c["payee"], c["item"]
            billed[key] = billed.get(key, 0.) + c["out"]
    wanted, left = [], {k: share_of(k[1]) * v for k, v in billed.items()}
    for c in closing["arrears"]:
        if c["payer"] != "ROW" or c["year"] != year - 1:
            continue
        key = c["payee"], c["item"]
        q = min(c["out"], left.get(key, 0.))
        if q > 1e-10:
            left[key] -= q
            wanted.append((c, q))
    total = math.fsum(q for _, q in wanted)
    cap = capacity(year, stock)
    if FX_BUDGET is not None:
        cap = min(cap, max(0., opening.get("research_row_fx_cash", FX_BUDGET)))
    scale = min(1., cap / total) if total else 0.
    done = []
    for c, q in wanted:
        q *= scale
        if q > 1e-10:
            c["out"] -= q
            done.append((c["payee"], c["item"], c["year"], q))
    return done, total, cap


def year_end(year, trial, session, audit, others=(), research_equity_demand=0.):
    """Write off aged past-due principal, then record the accepted bank position."""
    s = session.s
    written = 0.
    last = audit.last
    session.research_bank_issue = 0.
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
        written = max(0., min(arrears, HIST.get(year - YEARS, 0.)))
        # never write off into the capital conservation buffer (Basel III: 2.5 on top of the 4.5 minimum)
        headroom = max(0., last["equity"] - last["k_min"] * (1. + 2.5 / 4.5) * last["assets"])
        # The inherited treatment subtracts the full face from equity.
        # Bound that same debit by full headroom when the revised rule is selected.
        safe = os.getenv("SPE_RESEARCH_WRITEOFF_FULL_CAP", "") == "ON"
        written = min(written, headroom if safe else headroom / .5)
        if written > 1e-9:
            left = written
            for c in sorted(s["cohorts_nfc"]["cohorts"], key=lambda c: c["year"]):
                past = max(0., c.get("due_cum", 0.) - c["paid"])
                a = min(past, left)
                c["paid"] += a
                left -= a
            written -= left
            s["arrears_nfc"] -= written
            s["inc_nfc"] -= written
            s["loans_nfc"] -= written
            s["equity"] -= written
            s["cohorts_nfc"]["arrears_prev"] = max(0., s["cohorts_nfc"].get("arrears_prev", 0.) - written)
            trial.led.L["NFC"]["LOAN"] -= written
            trial.led.fin_sync()
            for sector in ("NFC", "FIN"):
                trial.nw_prev[sector] = trial._nw(sector)
            for other in (audit, *others):          # every equity continuity book of this accepted year
                if other is None:
                    continue
                for key, closing_book in getattr(other.book, "closing", {}).items():
                    if key[1] == year and closing_book.get("equity") is not None:
                        closing_book["equity"] -= written
            last["equity"] -= written
            for y in HIST:
                HIST[y] = max(0., HIST[y] - written)
        else:
            written = 0.
        HIST[year] = s.get("arrears_nfc", 0.)
    BANK[year] = dict(equity=last["equity"], assets=last["assets"], k_min=last["k_min"],
                      free_liq=last["liquidity"], liq_min=session.p["liq_min"])
    return written
