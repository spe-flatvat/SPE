"""Common income and contribution formation with explicit 2026 anchors."""
import math

LABOR_SHARE = .6
GDP_REAL_2026 = 580.
DEFLATOR_2026 = 600./580.
CONTRIBUTION_SECTOR = {
    "CENTRAL": .454874699, "LOCAL": 1.739274699, "SOCIAL_SECURITY": 83.016974096,
}
CONTRIBUTIONS_2026 = sum(CONTRIBUTION_SECTOR.values())


def formation(settings, year, core, labor, labor_anchor, deflator, lagged_gap, gap_coefficient):
    labor_index = labor / labor_anchor
    productivity_index = core / GDP_REAL_2026 / labor_index
    real_wage_index = productivity_index**settings["alpha"]
    # Leave the inherited output-gap term in the resource equation. Its
    # counterpart is shown in wages without charging it twice to consumption.
    lagged_income = gap_coefficient * lagged_gap * deflator
    gross_before_gap = LABOR_SHARE * GDP_REAL_2026 * real_wage_index * labor_index * deflator
    gross_before_gap *= settings.get("wage_reset_factor",1.)
    wage_bill = gross_before_gap + lagged_income
    if labor <= 0 or productivity_index <= 0 or wage_bill <= 0:
        raise ValueError((year, "nonpositive income base", labor, productivity_index, wage_bill))
    rate = CONTRIBUTIONS_2026 / (LABOR_SHARE * 600.)
    contribution = rate * wage_bill
    scale = deflator / DEFLATOR_2026
    real_delta = (contribution / scale - CONTRIBUTIONS_2026) / DEFLATOR_2026
    if year == 2026 and not math.isclose(contribution, CONTRIBUTIONS_2026, abs_tol=1e-8):
        raise ValueError(("2026 contribution anchor", contribution))
    return dict(effective_labor=labor, effective_labor_index=labor_index,
                productivity_index=productivity_index, real_wage_index=real_wage_index,
                nominal_wage_index_including_gap=(wage_bill/(LABOR_SHARE*600.))/labor_index,
                real_wage_index_including_gap=(wage_bill/(LABOR_SHARE*600.))/labor_index/scale,
                wage_bill=wage_bill, wage_bill_before_gap=gross_before_gap,
                inherited_lagged_income=lagged_income, gross_resource=gross_before_gap+lagged_income,
                wage_resource_adjustment=gross_before_gap-LABOR_SHARE*core*deflator,
                contribution_rate=rate, gross_common_contribution=contribution,
                real_contribution_delta=real_delta, contribution_per_effective_unit=contribution*1e12/labor,
                native_core_deflator=deflator, lagged_gap=lagged_gap)


def channels(settings, year, core, labor, labor_anchor, deflator, gap, gap_coefficient):
    b5 = formation(settings, year, core, labor, labor_anchor, deflator, gap, gap_coefficient)
    source = settings["annual"][str(year)]
    delta = b5["real_contribution_delta"]
    if settings["dynamic_contributions"]:
        household = delta*settings["shares"]["household_actual"]
        employer = delta*settings["shares"]["employer_actual"]
    else:
        household, employer = source["household_real"], source["employer_real"]
    pension, care = source["pension_real"],source["care_real"]
    household_cash = (pension-household)*deflator
    orders = -employer*settings["employer_investment_response"]*deflator
    services = care*settings["care_domestic_response"]*deflator
    # Include the 2026 embedded amount at current prices only in level diagnostics.
    common_level = b5["gross_common_contribution"] if settings["dynamic_contributions"] else (
        CONTRIBUTIONS_2026/DEFLATOR_2026+source["contributions_real"])*deflator
    b5.update(book_common_contribution=common_level,
              household_contribution=common_level*settings["shares"]["household_actual"],
              employer_contribution=common_level*settings["shares"]["employer_actual"],
              imputed_contribution=common_level*settings["shares"]["other_imputed"],
              household_contribution_real_delta=household, employer_contribution_real_delta=employer,
              pension_real_delta=pension, care_real_delta=care, cash_adjustment=household_cash,
              employer_orders=orders, care_services=services)
    return household_cash+b5["wage_resource_adjustment"], orders, services, b5


def book_common(amounts, scope, state):
    if state is None or not state["dynamic_contributions"]:
        return amounts
    gross = state["book_common_contribution"]
    return dict(amounts, social_contributions=gross * CONTRIBUTION_SECTOR[scope] / CONTRIBUTIONS_2026)
