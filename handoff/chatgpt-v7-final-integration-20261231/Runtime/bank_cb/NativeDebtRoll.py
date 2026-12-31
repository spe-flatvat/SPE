"""M24q: government bond roll ledger (SPE_DEBT_ROLL=ON, default OFF) and repayment posting.

Diagnostic assumption: every year the share SHARE of each holder's opening bonds matures and the SAME holder buys the same
face amount of refunding bonds (same rate).  Redemption and refunding are recorded gross; cash, deposits and stocks net to
zero, so no balance is moved.  Vintage/tenor data are not in the model (limited STOP).
SHARE = FY2026 refunding-bond plan 135.8 / ordinary bond stock expected at end FY2026 1,145.4 (MOF)."""
import os
from math import fsum
from gov_bond_market import balanced, redeem

SHARE = 135.8 / 1145.4
HOLDERS = ("FIN", "HH", "NFC")


def enabled():
    v = os.getenv("SPE_DEBT_ROLL", "")
    if v not in ("", "ON"):
        raise ValueError("SPE_DEBT_ROLL must be ON or unset")
    return v == "ON"


def year_rows(year, ledger, new_issue, secondary_hh, extra, interest_fiscal, fiscal_debt_close):
    """One row per holder plus one TOTAL row; raises if any identity fails."""
    rows, entries = [], []
    opening = {h: ledger._open[(h, "BOND")][0] for h in HOLDERS}
    for h in HOLDERS:
        mat = SHARE * opening[h]
        second = secondary_hh if h == "HH" else -secondary_hh if h == "FIN" else 0.
        close = ledger.A[h]["BOND"]
        ex = extra.get(h, 0.)
        # redemption: issuer liability and holder asset down, government pays; refunding: the reverse
        leg = [("GOV", "BOND", "L", -mat), (h, "BOND", "A", -mat), ("GOV", "DEP", "A", -mat),
               (h, "DEP", "L" if h == "FIN" else "A", -mat if h == "FIN" else mat)]
        ref = [(s, i, k, -d) for s, i, k, d in leg]
        for kind, lines in (("REDEMPTION_MATURITY", leg), ("ISSUE_REFUNDING", ref)):
            if mat > 0 and not balanced(lines, 1e-8):
                raise ValueError("debt roll entry does not balance")
            entries.extend((year, kind, h, s, i, k, d) for s, i, k, d in lines if mat > 0)
        rows.append(dict(year=year, holder=h, open=opening[h], maturity_redemption=mat, refunding_issue=mat,
                         new_financing_issue=new_issue.get(h, 0.), secondary_trade=second, extra_redemption=ex,
                         close=close, identity_residual=close - opening[h] - new_issue.get(h, 0.) - second + ex))
    total = {k: fsum(r[k] for r in rows) for k in ("open", "maturity_redemption", "refunding_issue",
                                                   "new_financing_issue", "secondary_trade", "extra_redemption",
                                                   "close", "identity_residual")}
    total.update(year=year, holder="TOTAL", gov_liability_open=ledger._open[("GOV", "BOND")][1],
                 gov_liability_close=ledger.L["GOV"]["BOND"],
                 gross_issue=total["new_financing_issue"] + total["refunding_issue"],
                 net_issue=total["new_financing_issue"] - total["extra_redemption"],
                 cash_from_roll=total["refunding_issue"] - total["maturity_redemption"],
                 interest_fiscal=interest_fiscal, fiscal_debt_close=fiscal_debt_close, maturity_share=SHARE)
    rows.append(total)
    return rows, entries


def post_redemption(ledger, q, opening_cash=None):
    """Extra (non-refunded) redemption of q from government deposits, pro rata to holders' current stock.
    Never more than the government's deposits or the outstanding stock; no forced payment."""
    if q <= 0.:
        return {}
    holders = {h: ledger.A[h]["BOND"] for h in HOLDERS[1:]}
    holders["FIN"] = ledger.L["GOV"]["BOND"] - fsum(ledger.A[s]["BOND"] for s in ledger.A if s != "FIN")
    q = min(q, fsum(holders.values()))
    # opening_cash (research switch): the redemption is from the opening cash stock, so a transient negative
    # balance from current-year flows posted earlier does not limit it; the caller checks the year-end balance.
    plan = redeem(holders, q, ledger.A["GOV"]["DEP"] if opening_cash is None else opening_cash)
    paid = plan["paid"]
    if paid <= 0.:
        return {}
    pay = plan["pay_to"]
    ledger.L["GOV"]["BOND"] -= paid
    ledger._flow[("GOV", "BOND_L")] -= paid
    ledger.A["GOV"]["DEP"] -= paid
    ledger._flow[("GOV", "DEP")] -= paid
    for h, v in pay.items():
        if h == "FIN":
            continue          # derived in fin_sync; the bank's deposit liability to GOV falls with GOV DEP
        ledger.A[h]["BOND"] -= v
        ledger._flow[(h, "BOND")] -= v
        ledger.A[h]["DEP"] += v
        ledger._flow[(h, "DEP")] += v
    ledger.sector_acct[(ledger.year, "GOV")]["fin:bond_redemption"] += paid
    ledger.fin_sync()   # M24ag: keep the derived FIN bond position current for later same-year uses (bond sale check)
    return pay
