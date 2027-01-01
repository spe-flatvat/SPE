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
M24aj (all default OFF):
SPE_RISK_RECON=FUNDED      public AND private reconstruction are orders that must be financed and delivered.  Public: central
    government capital formation.  Private: the business sector's replacement-investment demand (the damaged pool is defined by
    5fa8272d as business-type productive capital), financed by the same own-cash / credit route as other replacement, pro rata.
    Both are valued at the capital-goods price.  Capital is repaired only in proportion to what was delivered; the rest stays in
    the backlog ("unexecuted").  The 50:50 public/private split is the add-on's uncalibrated experimental value, not official.
SPE_RISK_PUBLIC_SHARE=0.75 sensitivity: the add-on's defined PUBLIC_HIGH value.
SPE_N3_CRISIS_FREEZE=BACKLOG_OPEN      sensitivity only: the N3 review receives the danger flag while unrepaired damage remains
    at the start of the year.  Neither the trigger nor the duration is defined by the formal text.
"""
import math
import os

import Extend

YEARS = range(2026, Extend.END + 1)
CASES = ("", "BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
ONSET = {"TAIWAN": (2027,), "NANKAI": (2031,), "COMPOUND": (2027, 2031)}
BACKGROUND_EVENTS = [(y, "disaster", .01) for y in range(2029, Extend.END + 1, 3)] + \
                    [(y, "climate", .005) for y in range(2028, Extend.END + 1, 2)]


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
    if recon not in ("", "PUBLIC", "FUNDED"):
        raise ValueError("SPE_RISK_RECON must be PUBLIC, FUNDED or unset")
    if freeze not in ("", "PREV_EVENT_YEAR", "BACKLOG_OPEN"):
        raise ValueError("SPE_N3_CRISIS_FREEZE must be PREV_EVENT_YEAR, BACKLOG_OPEN or unset")
    share = os.getenv("SPE_RISK_PUBLIC_SHARE", "")
    if share not in ("", "0.75", "0.31"):   # 0.31: M24ak sensitivity, not a calibrated value
        raise ValueError("SPE_RISK_PUBLIC_SHARE must be 0.75 (add-on PUBLIC_HIGH), 0.31 (M24ak sensitivity) or unset")
    if share and recon != "FUNDED":
        raise ValueError("SPE_RISK_PUBLIC_SHARE needs SPE_RISK_RECON=FUNDED")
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
        return Extend.options(model.options(condition, route, risk, mode))
    unit = [dict(Y=1., coreY=1.) for _ in range(30)]
    opts = model.options(condition, route, case, mode, unit)
    opts = dict(Extend.options(opts))
    event_only = list(opts["multipliers"])
    opts["multipliers"] = [m * background_factor(y) for y, m in zip(YEARS, event_only, strict=True)]
    opts["m24ai_event_multiplier"] = event_only
    return opts


def freeze_flag(policy, year, backlog_open=0.):
    s = settings()
    if not s["freeze"]:
        return False
    if policy != "N3":
        raise ValueError("SPE_N3_CRISIS_FREEZE applies to the N3 route only")
    if s["freeze"] == "BACKLOG_OPEN":
        return backlog_open > 1e-9
    return (year - 1) in ONSET[s["case"]]


class Recovery:
    """M24aj: the 5fa8272d work schedule, advanced year by year from the backlog that was actually repaired."""
    ONSET_YEAR = dict(tw=2027, na=2031)
    DELAY = 1            # Parameters.json mobilization_delay
    EFFICIENCY = .85     # Parameters.json efficiency
    COST = 1.2           # Parameters.json cost_per_repair

    def __init__(self):
        self.pending = dict(tw=0., na=0.)
        self.underfunded = False

    def backlog(self):
        return sum(self.pending.values())

    def plan(self, opts, year):
        row = opts["capital"][year - 2026]
        share = float(os.getenv("SPE_RISK_PUBLIC_SHARE", "") or .5)
        damage = dict(tw=row["damage_tw_real_trn"], na=row["damage_na_real_trn"])
        stock = {k: self.pending[k] + damage[k] for k in damage}
        eligible = {k: v if year >= self.ONSET_YEAR[k] + self.DELAY else 0. for k, v in stock.items()}
        total = sum(eligible.values())
        work = min(total / self.EFFICIENCY, row["workforce_limit_real_trn"], row["material_limit_real_trn"])
        repair = work * self.EFFICIENCY
        alloc = {k: repair * v / total if total else 0. for k, v in eligible.items()}
        spend = work * self.COST
        if not self.underfunded and abs(repair - row["repairs_real_trn"]) > 1e-9:
            raise ValueError(("recovery state departs from the fixed schedule while fully funded", year, repair))
        return dict(year=year, backlog_open=self.backlog(), damage=sum(damage.values()), stock=stock, alloc=alloc,
                    planned_repair=repair, work=work, public=spend * share, private=spend * (1. - share))

    def settle(self, plan, fraction):
        done = {k: v * fraction for k, v in plan["alloc"].items()}
        self.pending = {k: max(0., plan["stock"][k] - done[k]) for k in done}
        if fraction < 1. - 1e-9:
            self.underfunded = True
        return sum(done.values())


def public_reconstruction_real(opts, year):
    return opts["capital"][year - 2026]["public_reconstruction_real_trn"] if settings()["recon"] else 0.


def ledger_row(opts, year, state, recon_order, recon_delivered, deflator, fin_cash, fin_withheld, extra=None):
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
                fin_cash_close=fin_cash, row_fin_purchase_withheld=fin_withheld, **(extra or {}))
