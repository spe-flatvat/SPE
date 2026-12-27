"""Trial-local ROW settlement and accepted cash-source evidence."""
from math import fsum

from rowcap import carry, close_deposit, income_account, plan_payments, settle

TOL = 1e-8
NON_RESOURCE_SECTORS = {"ROW", "UNID", "CLR"}


def receipt_class(payer, payee, category):
    if payee != "ROW" or payer in NON_RESOURCE_SECTORS:
        return "unidentified"
    return category if category not in {"UNIDENTIFIED", "government_transfer_current_capital_mixed"} else "unidentified"


def reserve_waterfall(opening, cash, coupon, principal, old):
    """Old claim indices follow the native vintage and holder ordering."""
    contract = carry(0., 0., coupon, principal)
    receipts = income_account({"same_trial_cash": (cash, "CONFIRMED_CASH")})
    return settle(opening, receipts["spendable_cash"], contract["coupon_due"],
                  contract["redemption_due"], old, "CONTRACT_FIRST")


def opening_plan(opening, coupon, principal, old):
    return plan_payments(opening, 0., coupon, principal, old)


def check_capacity(opening, eligible, payment):
    if payment > opening + eligible + TOL:
        raise ValueError(("ROW payment above identified capacity", opening, eligible, payment))
    close_deposit(opening, eligible, min(payment, opening + eligible), 0.)


def finalize(opening, closing, result):
    report = result["rowcap_clearing"]
    unknown_late = 0.
    for line in result["repayments"]:
        _, payer, payee, item, _, cash = line
        if payee == "ROW" and payer != "ROW":
            # These receipts are after the clearing pass. They can only enter
            # next year's opening cash, subject to the same source test.
            from NativeROW import category
            if receipt_class(payer, payee, category(item, payer, payee)) == "unidentified":
                unknown_late += cash
    if report["mode"] == "ON":
        restricted = report["restriction_open"] + report["excluded_cash"] + unknown_late
        restricted -= min(restricted, max(0., -report["opening_financing"]))
        if restricted > closing["dep"]["ROW"] + TOL:
            raise ValueError(("ROW restricted deposit exceeds closing account", restricted, closing["dep"]["ROW"]))
        closing["rowcap_restricted"] = max(0., min(restricted, closing["dep"]["ROW"]))
    report.update(
        close_actual=closing["dep"]["ROW"],
        restriction_close=closing.get("rowcap_restricted", 0.),
        late_unidentified_cash=unknown_late,
    )


def accepted(year, trial):
    """One ID per cash/accrual leg and one counterparty per leg."""
    result = trial.cash_result
    report = result["rowcap_clearing"]
    lines = []
    from NativeROW import category

    def record(stage, payer, payee, item, accrued, cash, vintage=None, noncash=0.):
        if "ROW" not in (payer, payee):
            return
        ident = f"{year}:{stage}:{len(lines)}"
        registry.add(ident, cash)
        lines.append(dict(year=year, id=ident, stage=stage, payer=payer, payee=payee,
                          item=item, vintage=vintage, accrued=accrued, cash=cash,
                          noncash=noncash, source=receipt_class(payer, payee, category(item, payer, payee))
                          if payee == "ROW" else category(item, payer, payee)))

    from rowcap import DemandRegistry
    registry = DemandRegistry(())
    for _, payer, payee, item, amount, cash in result["ledger"]:
        record("CURRENT_CLEARING", payer, payee, item, amount, cash)
    for _, payer, holder, item, origin, cash in result["row_recovery_cash"]:
        record("OLD_CLEARING", payer, holder, item, 0., cash, origin)
    for _, payer, payee, item, origin, cash in result["repayments"]:
        if payer != "ROW":
            record("LATE_RECOVERY", payer, payee, item, 0., cash, origin)
    for cohort in result.get("row_funding_cohorts", ()):
        for label, amount, cash in (
            ("ROW_coupon", cohort["coupon_accrued"], cohort["coupon_paid"]),
            ("ROW_redemption", cohort["principal_due"], cohort["principal_paid"]),
        ):
            if amount or cash:
                record("CONTRACT_CLEARING", "ROW", cohort["holder"], label, amount, cash,
                       cohort["origin"])
    for holder, vintage, value in result.get("row_funding_issues", ()):
        record("CLOSE_ISSUE", holder, "ROW", "ROW_bond_issue", value, value, vintage)
    for vintage, value in result.get("row_funding_extinguished", ()):
        if result["row_funding"]["mode"] == "CASH":
            if "row_funding_issues" not in result:
                record("CLOSE_ISSUE", "HH", "ROW", "ROW_bond_issue", value, value, vintage)
            record("CLOSE_REDEMPTION_OF_CLAIM", "ROW", "NFC", "exports", 0., value, vintage)
        else:
            record("CLOSE_NONCASH", "ROW", "NFC", "export_claim_exchange", 0., 0., vintage, value)
    for line in result.get("noncash", ()):
        if len(line) == 5:
            _, payer, payee, item, amount = line
            record("NONCASH", payer, payee, item, amount, 0., noncash=amount)
    incoming = fsum(r["cash"] for r in lines if r["payee"] == "ROW")
    outgoing = fsum(r["cash"] for r in lines if r["payer"] == "ROW")
    residual = report["close_actual"] - report["opening_actual"] - report["opening_financing"] - incoming + outgoing
    return dict(year=year, **report, incoming_cash=incoming, outgoing_cash=outgoing,
                cash_reconciliation_residual=residual), lines
