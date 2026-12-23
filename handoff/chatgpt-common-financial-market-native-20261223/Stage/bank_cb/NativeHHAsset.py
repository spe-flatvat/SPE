"""Household financial asset demand in the existing government market trial."""
from math import fsum

import hhasset

TOL = 1e-8
MU = {"bond": .015, "equity": .07, "foreign": .08}
SIGMA = {"bond": .04, "equity": .17, "foreign": .15}
WEIGHTS = hhasset.target_weights(hhasset.asset_scores(MU, SIGMA, .005, 2.))
LIVING = ("consumption_incl_vat", "patient_charge_within_consumption")
INTEREST = "direct_loan_interest"


def quote(ledger, opening, closing, result, row, plan):
    hh_rows = [r for r in result["ledger"] if "HH" in r[1:3]]
    received = fsum(paid for _, _, payee, _, _, paid in hh_rows if payee == "HH")
    current_living = fsum(paid for _, payer, _, item, _, paid in hh_rows
                          if payer == "HH" and item.startswith(LIVING))
    living_due = fsum(accrued for _, payer, _, item, accrued, _ in hh_rows
                      if payer == "HH" and item.startswith(LIVING))
    interest_due = fsum(accrued for _, payer, _, item, accrued, _ in hh_rows
                        if payer == "HH" and item == INTEREST)
    interest_paid = fsum(paid for _, payer, _, item, _, paid in hh_rows
                         if payer == "HH" and item == INTEREST)
    other_paid = fsum(paid for _, payer, _, item, _, paid in hh_rows
                      if payer == "HH" and item != INTEREST and not item.startswith(LIVING))
    old_paid = fsum(paid for _, payer, _, _, _, paid in result["repayments"] if payer == "HH")
    account = ledger.sector_acct[(ledger.year, "HH")]
    principal_paid = account.get("fin:loan_repay", 0.)
    loan_draw = account.get("fin:loan_draw", 0.)
    principal_due = max(principal_paid, row.get("HH_asset_scheduled_principal", 0.))
    opening_dep = opening["dep"]["HH"] if opening is not None else ledger._open[("HH", "DEP")][0]
    floor = row.get("HH_floor")
    if plan is not None and floor is None:
        raise ValueError(("missing household liquidity floor", ledger.year))
    reserve = max(0., floor or 0.)
    actual = plan["hh_actual"] if plan else 0.
    supply = plan["offer"] if plan else 0.
    dep_close = closing["dep"]["HH"]
    cash_before_priority = max(0., opening_dep + received - other_paid - old_paid)
    funds = hhasset.household_funds(cash_before_priority, 0., living_due,
                                    principal_due + interest_due, reserve)
    living_first = hhasset.household_funds(cash_before_priority, 0., living_due,
                                           principal_due + interest_due, reserve, "LIVING_FIRST")
    # Reverse the provisional bond debit only. The settlement balance can contain
    # loan cash and other credits excluded from the household demand budget.
    cash_after_floor = max(0., dep_close + actual - loan_draw - reserve
                           - max(0., living_due - current_living)
                           - max(0., principal_due - principal_paid)
                           - max(0., interest_due - interest_paid))
    investable = min(funds["investable"], cash_after_floor, opening_dep) if plan is not None else 0.
    wants = hhasset.desired_purchases(investable, WEIGHTS, .05)
    eligible = hhasset.execute(wants, dict(bond=supply, equity=0., foreign=0.),
                               dict(bond=supply, equity=0., foreign=0.), investable)
    return dict(year=ledger.year, deposit_open=opening_dep, deposit_close=dep_close,
                cash_receipts=received, accrual_disposable_income=row["HH_disposable"],
                living_due=living_due, cash_living=current_living,
                accrual_consumption=row["HH_consumption"],
                accrual_non_cash_or_unpaid_consumption=row["HH_consumption"]-current_living,
                interest_due=interest_due, interest_paid=interest_paid,
                principal_due_identified=principal_due, principal_paid=principal_paid,
                gross_draw_excluded=loan_draw, other_current_paid=other_paid, old_paid=old_paid,
                net_cash_saving=received-other_paid-current_living-interest_paid,
                floor=floor, investable=investable, floor_shortfall=funds["floor_shortfall"],
                debt_first_living_unpaid=funds["living_unpaid"],
                living_first_debt_unpaid=living_first["debt_unpaid"],
                debt_first_debt_unpaid=funds["debt_unpaid"],
                equity_supply=None, equity_approval=0., equity_executed=0.,
                foreign_supply=None, foreign_approval=0., foreign_executed=0.,
                foreign_status="LIMITED_STOP_DEMAND_ONLY", bond_supply=supply,
                bond_approval=eligible["executed"]["bond"], bond_executed=actual,
                bond_funding_recipient="GOV",
                allocation_parameter_status="ARTIFICIAL_SENSITIVITY_NOT_OBSERVED",
                **{f"{asset}_demand": value for asset, value in wants.items()})


def accept(detail, market, previous, trial, year):
    """Verify only at the year acceptance boundary, after market convergence."""
    result = dict(detail)
    if previous and (year != previous["year"] + 1 or
                     abs(previous["deposit_close"] - result["deposit_open"]) > TOL):
        raise ValueError(("household deposit carry", year))
    if min(result["deposit_open"], result["deposit_close"]) < -TOL:
        raise ValueError(("negative household deposit", year))
    actual = result["bond_executed"]
    if actual > min(result["bond_demand"], result["bond_supply"],
                    result["bond_approval"], result["investable"]) + TOL:
        raise ValueError(("household bond exceeds confirmed funding", year, result))
    if market and abs(actual - market["hh_deposit_transfer"]) > TOL:
        raise ValueError(("household–government settlement mismatch", year))
    result["investable_cash_retained"] = max(0., result["investable"] - actual)
    for asset in WEIGHTS:
        result[f"{asset}_unmet"] = max(0., result[f"{asset}_demand"] - result[f"{asset}_executed"])
    result["legacy_principal_schedule"] = "UNIDENTIFIED"
    result["secondary_status"] = "NO_HOUSEHOLD_ORDER"
    result["legacy_external_claim_cash"] = trial.cash_result.get("external_positions", {}).get("investor_acquired", 0.)
    return result
