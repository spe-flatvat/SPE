"""M24ai: reconnect the existing SPE common risk events to the cumulative native route.  Every switch is default OFF.

SPE_RISK_CASE=BACKGROUND|TAIWAN|NANKAI|COMPOUND   (unset = no event at all, i.e. the M24ah peacetime series)
    Definitions are taken from the fixed assets the engine already loads (model.options): compound-risk add-on e6419dff
    (Taiwan 2027: loss 5%, 5-year linear recovery, +5pp inflation; Nankai 2031: loss 10%, 20 years) and capital-recovery
    add-on 5fa8272d (productive-capital damage, reconstruction work capacity, non-capital share of the loss).
    BACKGROUND factors (regional disaster 1% every third year from 2029, climate 0.5% every other year from 2028, one year
    each) come from the same EVENTS list the fixed engine installs (0311d99e Sens_Run.py).  TAIWAN, NANKAI and COMPOUND
    include BACKGROUND, as docs/CommonRiskEvents.md section 5 defines the comparison cases.
    The GDP-denominated loss is translated into the capacity multiplier with output/core ratio 1: in the cumulative route
    real GDP equals supply capacity when supply binds (the old engine used its own SQ output/core ratio).
SPE_RISK_RECON=PUBLIC      the existing schedule's public reconstruction spending is ordered as central government capital
    formation (same definition as the capital-recovery add-on's public_book).  The private half has no payer in any fixed
    definition and stays unconnected.  Repaired capital is added once, by the schedule; the purchase is not added again.
SPE_RISK_INVEST_PRICE=SHOCK   the capital-goods price is an exogenous SNA trend in the cumulative route, so the external
    price shock reached consumption prices only and inflated real capital formation.  With the switch, the direct shock
    level exp(sum of shock_log_inflation) also multiplies the capital price (the B10-3 price definition 2d4a70ab sets
    investment_price equal to the shocked price).  Indirect second-round price effects are not added.
SPE_ROW_FIN_BUY=AVAILABLE   (implemented in NativeROWFunding.py) the private financial sector buys ROW bonds only out of
    the cash left after the year's own payments.  Without it, a year in which the sector's cash runs out stops the run.
SPE_N3_CRISIS_FREEZE=PREV_EVENT_YEAR   sensitivity only: the existing N3 VAT review receives its 'danger in the previous
    year' flag in the year after an event begins.  The formal text leaves the criterion to later design.
"""
import math
import os

YEARS = range(2026, 2056)
CASES = ("", "BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
ONSET = {"TAIWAN": (2027,), "NANKAI": (2031,), "COMPOUND": (2027, 2031)}
BACKGROUND_EVENTS = [(y, "disaster", .01) for y in range(2029, 2056, 3)] + \
                    [(y, "climate", .005) for y in range(2028, 2056, 2)]


def settings():
    case = os.getenv("SPE_RISK_CASE", "")
    recon = os.getenv("SPE_RISK_RECON", "")
    freeze = os.getenv("SPE_N3_CRISIS_FREEZE", "")
    invest_price = os.getenv("SPE_RISK_INVEST_PRICE", "")
    if invest_price not in ("", "SHOCK"):
        raise ValueError("SPE_RISK_INVEST_PRICE must be SHOCK or unset")
    if invest_price and not case:
        raise ValueError("SPE_RISK_INVEST_PRICE needs a risk case")
    if case not in CASES:
        raise ValueError("SPE_RISK_CASE must be one of BACKGROUND,TAIWAN,NANKAI,COMPOUND or unset")
    if recon not in ("", "PUBLIC"):
        raise ValueError("SPE_RISK_RECON must be PUBLIC or unset")
    if freeze not in ("", "PREV_EVENT_YEAR"):
        raise ValueError("SPE_N3_CRISIS_FREEZE must be PREV_EVENT_YEAR or unset")
    if recon and case not in ONSET:
        raise ValueError("SPE_RISK_RECON needs a case with a damaging event")
    if freeze and case not in ONSET:
        raise ValueError("SPE_N3_CRISIS_FREEZE needs a case with an event")
    return dict(case=case, recon=recon, freeze=freeze, invest_price=invest_price)


def background_factor(year):
    return math.prod(1. - loss for y, _, loss in BACKGROUND_EVENTS if y == year)


def options(model, condition, route, risk, mode):
    """The native route options; unchanged object path when no case is set."""
    case = settings()["case"]
    if not case:
        return model.options(condition, route, risk, mode)
    unit = [dict(Y=1., coreY=1.) for _ in YEARS]
    opts = model.options(condition, route, case, mode, unit)
    opts = dict(opts)
    event_only = list(opts["multipliers"])
    opts["multipliers"] = [m * background_factor(y) for y, m in zip(YEARS, event_only, strict=True)]
    opts["m24ai_event_multiplier"] = event_only
    return opts


def freeze_flag(policy, year):
    s = settings()
    if not s["freeze"]:
        return False
    if policy != "N3":
        raise ValueError("SPE_N3_CRISIS_FREEZE applies to the N3 route only")
    return (year - 1) in ONSET[s["case"]]


def public_reconstruction_real(opts, year):
    return opts["capital"][year - 2026]["public_reconstruction_real_trn"] if settings()["recon"] else 0.


def ledger_row(opts, year, state, recon_order, recon_delivered, deflator, fin_cash, fin_withheld):
    """One row of Risk_Events.csv: planned values of the schedule and what the native year actually used."""
    i = year - 2026
    cap = opts["capital"][i]
    return dict(year=year, case=settings()["case"],
                event_multiplier=opts["m24ai_event_multiplier"][i], background_factor=background_factor(year),
                applied_multiplier=state["disruption"], inflation_shock_pp=opts["inflation"][i],
                damage_tw_real=cap["damage_tw_real_trn"], damage_nankai_real=cap["damage_na_real_trn"],
                applied_damage_real=state["damage"], repair_real=cap["repairs_real_trn"],
                applied_repair_real=state["repair"], backlog_real=cap["backlog_real_trn"],
                public_recon_planned_real=cap["public_reconstruction_real_trn"],
                private_recon_planned_real=cap["private_reconstruction_real_trn"],
                public_recon_ordered_real=recon_order, public_recon_delivered_real=recon_delivered,
                public_recon_ordered_nominal=recon_order * deflator,
                capacity_real=state["capacity"], capital_open_real=state["capital_open"],
                fin_cash_close=fin_cash, row_fin_purchase_withheld=fin_withheld)
