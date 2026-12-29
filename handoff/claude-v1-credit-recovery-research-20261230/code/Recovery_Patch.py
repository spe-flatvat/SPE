"""Research only.  Apply on top of the Work integrated stage (JOIN).  Every switch is default OFF; none reads the policy name.

SPE_RESEARCH_FX=<share>      share of ROW export invoices billed in foreign currency (MOF customs, 2025 H2: yen 37.0%, so 0.63).
                             At their first due year the FX-billed part still unpaid is received in FX and bought for yen by the
                             domestic banking sector (new deposit against a foreign-currency asset).
SPE_RESEARCH_FX_INCOME=<s>   same for ROW's unpaid external property income (assumption: 1.0, income on foreign assets is FX).
SPE_RESEARCH_FX_CHARGE=<r>   bank capital required per unit of open FX position (default 0.08).
                             Purchases are limited by the previous year's spare bank capital / charge and free liquidity / liq_min.
                             No coupon, no FX gain and no price effect is booked (conservative on income, not on FX risk).
SPE_RESEARCH_WRITEOFF=<N>    NFC principal past due for N or more years is written off at the year end (bank equity bears the part
                             not already provisioned; limited by bank capital above the minimum ratio plus the conservation buffer).
"""
from pathlib import Path
import sys

stage = Path(sys.argv[1])


def patch(name, old, new, count=1):
    p = stage / name
    s = p.read_text()
    assert s.count(old) == count, (name, old[:70], s.count(old))
    p.write_text(s.replace(old, new))


MODULE = '''"""Research only (default OFF): FX receipts bought by banks, and write-off of aged NFC arrears."""
import math
import os

FX = float(os.getenv("SPE_RESEARCH_FX", "0") or 0.)
FX_INCOME = float(os.getenv("SPE_RESEARCH_FX_INCOME", "0") or 0.)
FX_CHARGE = float(os.getenv("SPE_RESEARCH_FX_CHARGE", ".08") or .08)
YEARS = int(os.getenv("SPE_RESEARCH_WRITEOFF", "0") or 0)
if not (0. <= FX <= 1. and 0. <= FX_INCOME <= 1. and 0. < FX_CHARGE <= 1. and 0 <= YEARS <= 20):
    raise ValueError("research recovery switches out of range")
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
    scale = min(1., cap / total) if total else 0.
    done = []
    for c, q in wanted:
        q *= scale
        if q > 1e-10:
            c["out"] -= q
            done.append((c["payee"], c["item"], c["year"], q))
    return done, total, cap


def year_end(year, trial, session, audit, others=()):
    """Write off aged past-due principal, then record the accepted bank position."""
    s = session.s
    written = 0.
    last = audit.last
    if YEARS:
        arrears = s.get("arrears_nfc", 0.)
        written = max(0., min(arrears, HIST.get(year - YEARS, 0.)))
        # never write off into the capital conservation buffer (Basel III: 2.5 on top of the 4.5 minimum)
        headroom = max(0., last["equity"] - last["k_min"] * (1. + 2.5 / 4.5) * last["assets"])
        written = min(written, headroom / .5)          # 50% of the face is already provisioned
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
'''
(stage / "Research_Recovery.py").write_text(MODULE)

f = "NativeROWFunding.py"
patch(f, "    part = [b.face * NONDIRECT[b.holder] for b in bonds]\n",
      '    part = [0. if b.currency == "FX" else b.face * NONDIRECT[b.holder] for b in bonds]\n')
patch(f, "        reinvested = bond.face * REINVEST_RATE[bond.holder] if ALLOC else 0.\n",
      '        reinvested = bond.face * REINVEST_RATE[bond.holder] if ALLOC and bond.currency != "FX" else 0.\n')
patch(f, "                                        closing=amount,valuation=0.,netted=0.,reinvested=0.))\n    else:\n",
      """                                        closing=amount,valuation=0.,netted=0.,reinvested=0.))
        import Research_Recovery as RR
        if RR.FX or RR.FX_INCOME:
            stock = fsum(b.face for b in successor if b.currency == "FX")
            done, wanted_fx, cap_fx = RR.convert(year, opening, closing, stock)
            for payee, item, vintage, amount in done:   # bank buys the currency: new deposit, no one else pays
                deps[payee] += amount
                financing[payee] = financing.get(payee, 0.) + amount
            bought_fx = fsum(v for *_, v in done)
            if bought_fx:
                successor.append(Bond(year, "FIN", bought_fx, rate=0., currency="FX"))
                cohort_rows.append(dict(year=year,origin=year,holder="FIN",currency="FX",
                                        maturity=year+MATURITY,opening=0.,issue=bought_fx,coupon_accrued=0.,
                                        coupon_arrears_open=0.,coupon_paid=0.,coupon_arrears_close=0.,
                                        principal_due=0.,principal_paid=0.,principal_overdue=0.,
                                        closing=bought_fx,valuation=0.,netted=0.,reinvested=0.))
            result["fx_converted"] = done
            result["fx_report"] = dict(fx_wanted=wanted_fx, fx_capacity=cap_fx, fx_converted=bought_fx,
                                       fx_face=stock + bought_fx,
                                       fx_converted_exports=fsum(v for _, i, _, v in done if i == "exports"))
    else:
""")
patch(f, "        row_bond_face=fsum(c.face for c in successor),valuation=0.)\n",
      '        row_bond_face=fsum(c.face for c in successor),valuation=0.)\n    result["row_funding"].update(result.get("fx_report", {}))\n')

patch("NativeLoss.py", '    for vintage, amount in result.get("row_funding_extinguished", ()):\n        transferred["ROW","NFC","exports",vintage,"invoice"] += amount\n',
      '    for vintage, amount in result.get("row_funding_extinguished", ()):\n        transferred["ROW","NFC","exports",vintage,"invoice"] += amount\n    for payee, item, vintage, amount in result.get("fx_converted", ()):\n        transferred["ROW",payee,item,vintage,"invoice"] += amount\n')

patch("ExternalFinance.py", '    for vintage, amount in result.get("row_funding_extinguished", ()):\n',
      '    fx = [(v, a) for p, i, v, a in result.get("fx_converted", ()) if (p, i) == ("NFC", "exports")]\n    for vintage, amount in [*result.get("row_funding_extinguished", ()), *fx]:\n')

patch("NativeCredit.py", '        x["book_adjust"] = x.get("book_adjust", 0.) + funding["fin_bond_face"]\n',
      '        x["book_adjust"] = x.get("book_adjust", 0.) + funding["fin_bond_face"]\n    if funding.get("fx_face"):   # research: open FX position needs FX_CHARGE of capital, not only k_min\n        import Research_Recovery as RR\n        k_min = session.p.get("k_min", .0371)\n        x["book_adjust"] = x.get("book_adjust", 0.) + funding["fx_face"] * max(0., RR.FX_CHARGE / k_min - 1.)\n')

patch("AgentYear.py", "            state,prod,price,fin,medical=trial,opening,pp,fiscal,next_medical\n",
      """            if native_credit and bank_income_audit:
                import Research_Recovery as RR
                written = RR.year_end(year, trial, credit_session, bank_income_audit,
                                      (reproduction_audit, underwriting_audit if underwriting_audit and hasattr(underwriting_audit, "book") else None))
                credit_rows[-1]["research_writeoff_nfc"] = written
            state,prod,price,fin,medical=trial,opening,pp,fiscal,next_medical
""")
print("patched")
