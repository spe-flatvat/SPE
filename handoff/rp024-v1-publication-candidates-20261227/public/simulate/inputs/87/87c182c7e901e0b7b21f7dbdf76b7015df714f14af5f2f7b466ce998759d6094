"""M24x: corporate payment order, dividend condition and bank / borrower limit switches.  Every switch is default OFF.
All of them act on the common corporate and bank routes; none reads the policy name (SQ / F / N3).

SPE_BANK_LEAK=OFF            connection-correction candidate: no reserve outflow per new loan.  The fixed engine removes
                             leak (0.05) x new credit from the bank reserve proxy while the matching deposit stays at the
                             bank and no other account receives it.
SPE_BANK_LIQ_MIN=<ratio>     sensitivity: required reserves / deposits used by the bank screen (fixed engine: half of the
                             opening ratio, about 0.13)
SPE_LEV_NFC=<multiple>       sensitivity: NFC borrower limit = multiple x income base (fixed engine: 6)
SPE_NFC_DIV=OCF              behaviour sensitivity: NFC dividends declared <= operating cash flow of the previous accepted year
                             (receipts - payments, before dividends, capital-goods imports and loan principal)
SPE_BANK_ARREARS=STOP        behaviour sensitivity: no new NFC credit while NFC principal is in arrears at the opening
SPE_NFC_ORDER                priority sensitivities, comma list of
    DIV_JUNIOR               NFC pays current dividends only after every other current claim
    PRINCIPAL_JUNIOR         NFC loan principal only from cash left after the current claims (unpaid stays a bank claim)
"""
import math
import os

ORDERS = ("DIV_JUNIOR", "PRINCIPAL_JUNIOR")
DIVIDEND = "profit_linked_dividend"
PURCHASES = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")


def _number(name, low, high):
    v = os.getenv(name, "")
    if not v:
        return None
    x = float(v)
    if not (math.isfinite(x) and low <= x <= high):
        raise ValueError(f"{name} out of range: {v}")
    return x


def orders():
    s = {x for x in os.getenv("SPE_NFC_ORDER", "").split(",") if x}
    if s - set(ORDERS):
        raise ValueError("SPE_NFC_ORDER takes DIV_JUNIOR, PRINCIPAL_JUNIOR")
    return s


def bank_params(params):
    """Override bank screen parameters in place."""
    leak = os.getenv("SPE_BANK_LEAK", "")
    if leak not in ("", "OFF"):
        raise ValueError("SPE_BANK_LEAK must be OFF or unset")
    if leak:
        params["leak"] = 0.0
    liq = _number("SPE_BANK_LIQ_MIN", 1e-6, 1.0)
    if liq is not None:
        params["liq_min"] = liq
    lev = _number("SPE_LEV_NFC", 0.0, 100.0)
    if lev is not None:
        params["lev_nfc"] = lev
    return params


def arrears_stop(opening_arrears):
    v = os.getenv("SPE_BANK_ARREARS", "")
    if v not in ("", "STOP"):
        raise ValueError("SPE_BANK_ARREARS must be STOP or unset")
    return v == "STOP" and opening_arrears > 1e-8


def unpaid_before_principal(ledger_lines):
    """Current-year NFC bills left unpaid that rank above principal; lines are (year, payer, payee, item, accrued, paid)."""
    skip_div = "DIV_JUNIOR" in orders()
    return math.fsum(a - p for _, payer, _, item, a, p in ledger_lines
                     if payer == "NFC" and not item.startswith(PURCHASES) and not (skip_div and item == DIVIDEND))


def dividend_rule():
    v = os.getenv("SPE_NFC_DIV", "")
    if v not in ("", "OCF", "FREE", "LINTNER"):
        raise ValueError("SPE_NFC_DIV must be OCF, FREE, LINTNER or unset")
    return v


def lintner_params():
    """Post-M24 C1 (default OFF).  speed: BOJ WP 05-J-06 (listed firms, about 0.3).  target: FY2024 SNA NFC dividends and
    withdrawals / (entrepreneurial income - taxes), 37.28 / 61.75 = 0.60, the definition the model itself uses."""
    speed = _number("SPE_DIV_SPEED", 0.0, 1.0)
    target = _number("SPE_DIV_TARGET", 0.0, 1.0)
    floor = os.getenv("SPE_DIV_FLOOR", "")
    if floor not in ("", "OFF"):
        raise ValueError("SPE_DIV_FLOOR must be OFF or unset")
    return (0.3 if speed is None else speed), (0.60 if target is None else target), floor != "OFF"


def lintner_plan(year, prior, row, deposit_open):
    """Dividend declaration of year t from accepted results up to t-1 only (no same-year feedback).
    D = D(t-1) + speed * (target * max(0, E(t-1)) - D(t-1)), then limited by payable cash:
    opening deposit + (t-1 cash change before dividends) - operating floor - unfunded maintenance of t-1.
    2027 keeps D(2026): the 2026 profit of the base ledger is gross of capital consumption and not comparable."""
    speed, target, use_floor = lintner_params()
    before = prior["dividend"]
    goal = target * max(0.0, prior["profit_after_tax"])
    smooth = before if year <= 2027 else max(0.0, before + speed * (goal - before))
    # row: corporate funding plan of t-1.  The 2026 base year has none (2027 then has no floor; the cap is far from binding).
    floor = max(0.0, float(row["operating_floor"])) if use_floor and row else 0.0
    unfunded = max(0.0, float(row["maintenance_demand"]) - float(row["investment_budget"])) if row else 0.0
    if year > 2027 and not row:
        raise ValueError(("dividend rule needs the previous funding plan", year))
    cap = max(0.0, deposit_open + prior["cash_before_dividend"] - floor - unfunded)
    declared = min(smooth, cap)
    return dict(year=year, div_prior=before, profit_after_tax_prior=prior["profit_after_tax"], div_target=goal,
                div_smoothed=smooth, deposit_open=deposit_open, cash_before_dividend_prior=prior["cash_before_dividend"],
                operating_floor=floor, maintenance_unfunded_prior=unfunded, payable_cash_cap=cap, div_declared=declared,
                cash_bound=int(cap < smooth - 1e-9), speed=speed, target_ratio=target,
                retained_surplus_open=prior["surplus"])


def free_cash_cap(operating, capex_cash, row, deposit_open):
    """Post-M24 A-3 (default OFF).  Dividends of the year <= previous year's operating cash (which already bears the cost of
    own-account investment) less capital goods actually paid to others, principal repaid, any shortfall of the opening deposit
    below the operating floor, and replacement (capital maintenance) investment that could not be funded.  Flows only: deposits
    accumulated earlier are not distributed."""
    principal = max(0., float(row["credit_paid_nfc"]))
    unfunded = max(0., float(row["CFP_maintenance_demand"]) - float(row["CFP_investment_budget"]))
    shortfall = max(0., float(row["CFP_operating_floor"]) - deposit_open)
    return max(0., operating - capex_cash - principal - shortfall - unfunded), dict(
        div_operating_cash_prior=operating, div_capex_cash_prior=capex_cash, div_principal_prior=principal,
        div_maintenance_unfunded_prior=unfunded, div_floor_shortfall=shortfall)


def capex_cash(result):
    """Cash the NFC sector paid to other sectors for capital goods in the settled year (imported content)."""
    return math.fsum(rest[-1] for rows in (result["ledger"], result["repayments"])
                     for _, payer, payee, item, *rest in rows
                     if payer == "NFC" and payee != "NFC" and item.startswith("capex_purchase"))


def operating_cash(result):
    """NFC cash receipts less cash payments of the settled year, without dividends, capital goods and loan principal."""
    total = []
    for rows in (result["ledger"], result["repayments"]):
        for _, payer, payee, item, *rest in rows:
            paid = rest[-1]
            if payer == payee:
                continue
            if payee == "NFC":
                total.append(paid)
            elif payer == "NFC" and item != DIVIDEND and not item.startswith("capex_purchase"):
                total.append(-paid)
    return math.fsum(total)
