"""Replace direct interest once, with settlement through the common cash ledger."""
import os
from math import fsum, isclose

from bank_income import (BankIncomeLedger, capital_status, equity_update,
                         incremental_interest, interest_entries, profit_chain,
                         required_reserve_release, reserve_effect_of_profit,
                         settle_interest)

MODE = os.environ.get("SPE_BANK_INCOME", "")
if MODE not in ("", "R0", "R0G", "R1", "R2"):
    raise ValueError(f"Unsupported financial sensitivity {MODE!r}")

ITEMS = {"direct_loan_interest", "direct_deposit_interest"}


def replacement(ledger, envelope, scale, caps, deposit_rate, loan_rate):
    """Extract the existing bilateral amounts from the unmodified envelope."""
    remainder = {sector: list(values) for sector, values in envelope.items()}
    fin_capacity = [value * scale for value in caps["FIN"]]
    claims = []
    borrower_delta = {}
    for sector in ("HH", "NFC"):
        for payer, payee, kind, stock, rate, cap_index in (
            ("FIN", sector, "deposit", ledger._open[sector, "DEP"][0], deposit_rate, 1),
            (sector, "FIN", "loan", ledger._open[sector, "LOAN"][1], loan_rate, 0),
        ):
            stock = max(0., stock)
            ceiling = caps[sector][1 - cap_index] * scale
            old = max(0., min(stock * rate, ceiling, fin_capacity[cap_index],
                               remainder[payer][1], remainder[payee][0]))
            remainder[payer][1] -= old
            remainder[payee][0] -= old
            fin_capacity[cap_index] -= old
            new_rate = 0.0124 if kind == "loan" else min(rate, 0.00287) if MODE == "R2" else rate
            if MODE in ("R0", "R0G"):
                new_rate = rate
            potential = incremental_interest(stock, new_rate)
            new = potential if kind == "loan" else min(old, potential)
            if MODE == "R0":
                new = old
            if kind == "loan" and sector == "NFC":
                import expbank
                if expbank.cr_flags()[1]:
                    prem = expbank.premium_interest()
                    if prem > 0. and stock > 0.:
                        new, potential, new_rate = new + prem, potential + prem, new_rate + prem / stock
            claims.append((payer, payee, kind, stock, new_rate, potential, new))
            borrower_delta[sector] = borrower_delta.get(sector, 0.) + (new - old) * (1 if payee == sector else -1)
    return remainder, claims, borrower_delta


def post(ledger, plan):
    remainder, claims, _ = plan
    for payer, payee, kind, _, _, _, amount in claims:
        ledger.pay(payer, payee, "direct_" + kind + "_interest", amount)
    for sector, (received, paid) in remainder.items():
        ledger.pay("CLR", sector, "property_income_received", received)
        ledger.pay(sector, "CLR", "property_income_paid", paid)
    return claims


def signed_cash(rows):
    return fsum(paid * (int(payee == "FIN") - int(payer == "FIN"))
                for _, payer, payee, item, _, paid in rows if item in ITEMS)


def check(actual, expected, label):
    if not isclose(actual, expected, abs_tol=1e-8, rel_tol=0.):
        raise ValueError((label, actual, expected))


def _research_hqla(trial, k):
    """Unencumbered bank-held government bonds at the close (research switch, else zero)."""
    import Research_Closure as RC
    if not RC.HQLA or getattr(trial, "fin_sector_book", None) is None:
        return 0.
    from fin_sector import get
    from NativeCBOps import HAIRCUT_RATIO
    return RC.HQLA_REALIZABLE_SHARE * max(0., get(trial.fin_sector_book, "BANK", "BOND", "A")
                                         - k.get("cb_loan_close", 0.) / HAIRCUT_RATIO)


class Audit:
    def __init__(self):
        self.book = BankIncomeLedger(enabled=True)
        self.claims = []
        self.years = []

    def accept(self, year, trial, credit, parameters):
        result = trial.cash_result
        entries = []
        for payer, payee, kind, stock, rate, potential, booked in trial.interest_claims:
            item = "direct_" + kind + "_interest"
            accrued, cash = (fsum(row[i] for row in result["ledger"] if row[1:4] == (payer, payee, item))
                             for i in (4, 5))
            prior_cash = fsum(row[5] for row in result["repayments"] if row[1:4] == (payer, payee, item))
            check(accrued, booked, "single interest invoice")
            check(potential, stock * rate, "opening interest basis")
            unpaid, status = settle_interest(accrued, cash)
            entries.extend(interest_entries(cash))
            self.claims.append(dict(year=year, payer=payer, payee=payee, kind=kind, stock_open=stock,
                rate=rate, potential=potential, accrued=accrued, cash=cash, unpaid=unpaid,
                prior_cash=prior_cash, payment_status=status))
        fin = next(row for row in result["enterprise_profit"] if row[1] == "FIN")
        from Enterprise import SCHEMA
        fin = dict(zip(SCHEMA.split(), fin))
        k = credit
        equity = equity_update(k["equity_open"], k["retention_for_equity"], k["provision"])
        check(equity["without_extra"], k["equity_close"], "equity roll")
        check(k["net_interest_new"], 0., "duplicate interest")
        check(profit_chain(fin["os_net"], fin["property_receivable"], fin["property_payable_nondiv"]),
              fin["entrepreneurial_profit"], "FIN profit")
        opening = dict(deposits=k["deposits_open"], reserves=k["reserves_open_proxy"], equity=k["equity_open"])
        closing = dict(deposits=k["deposits_close"], reserves=k["reserves_close"], equity=k["equity_close"])
        try:
            self.book.trial((MODE, year), opening, entries, closing)
            if not self.book.commit():
                raise ValueError("accepted interest year not committed")
        except Exception:
            self.book.discard()
            raise
        net_direct = signed_cash(result["ledger"]) + signed_cash(result["repayments"])
        release = required_reserve_release(net_direct, parameters["liq_min"])
        room = capital_status(k["equity_close"], k["assets_close"], parameters["k_min"], k["rejected"])
        self.last = dict(year=year, equity=k["equity_close"], assets=k["assets_close"], provision=k["provision"], payable=k["dividends_payable_close"], k_min=parameters["k_min"])
        self.last.update(earnings=k["retention_for_equity"] + k["dividends_declared"],
                         cash=k.get("fin_cash_before_dividend", 0.),
                         liquidity=max(0., k["reserves_close"] + _research_hqla(trial, k) - parameters["liq_min"] * k["deposits_close"]))
        self.years.append(dict(year=year, fin_profit=fin["entrepreneurial_profit"],
            fin_tax=fin["tax_accrued"], fin_retention=fin["retention_accrual"],
            fin_dividend_declared=fin["dividend_declared"], fin_dividend_cash=k["dividends_paid"],
            equity_retention=k["retention_for_equity"], provision=k["provision"],
            net_direct_cash=net_direct, required_reserve_release_direct=release,
            required_reserves_close=parameters["liq_min"] * closing["deposits"],
            capital_ratio_close=room["ratio"], capital_headroom_close=room["free_capital"],
            capital_interval_status=k["binding"], capital_cap_screen=k["cap_capital"],
            reserve_proxy_created=reserve_effect_of_profit(net_direct),
            hh_disposable=trial.rows[-1]["HH_disposable"], committed=1))
