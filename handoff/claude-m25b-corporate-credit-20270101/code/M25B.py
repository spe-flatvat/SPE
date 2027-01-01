"""SPE M-25b research module (default OFF; not part of the formal engine).

The macro ledger keeps ONE consolidated NFC sector.  This module keeps, inside it, two funding groups whose
deposits and loans add up to the ledger balances every year (no intra-group transfer is booked):
  D  borrowing-dependent (debt exceeds deposits at the opening)
  S  surplus            (deposits exceed debt at the opening)
Switches (unset = OFF, the formal path is untouched):
  SPE_M25B_SPLIT=1          group funding plan, group screening, investment constraint
  SPE_M25B_MATURITY=<years> legacy NFC loans mature: share = short + (1-short)/years per year, rolled over by screening
  SPE_M25B_ROLL_WAIVER=1    sensitivity: rollover is not refused for non-positive operating cash
  SPE_M25B_SWEEP=1          sensitivity: group S repays maturing loans from deposits above its target
  SPE_M25B_HARD_FLOOR=1     sensitivity: the cash target cannot be drawn down
  SPE_M25B_CAL="l,d,w,k"    group D shares of legacy loans, deposits, operating cash, investment
  SPE_M25B_COVENANT_NET=1   the dividend covenant counts scheduled principal net of the part refinanced
  SPE_M25B_INTEREST=1       loan and deposit interest follow group balances (default: cash-flow share)
  SPE_M25B_OUT=<csv>        annual group table
The policy is never read.  The aggregate bank screen (borrower, capital, liquidity) is unchanged and still applies
on top of the group screens, so no bank constraint is relaxed.
"""
import csv
import math
import os

SHORT_SHARE = 2003759 / (2003759 + 3943006)   # MOF Financial Statements Statistics FY2022, short / all bank-type borrowing
DEFAULT_CAL = (0.85, 0.35, 0.40, 0.58)   # group D: loans, deposits, operating cash, investment
TOL = 1e-7
STATE = None       # group balances (committed)
CUR = None         # the open year's predetermined amounts
ROWS = []
LAST_REFI = 0.     # cohort instalments refinanced in the last accepted year


def covenant_net():
    return split() and os.getenv("SPE_M25B_COVENANT_NET", "") == "1"


def covenant_due(scheduled):
    """Cash burden of scheduled principal for the dividend covenant: refinanced instalments are not a cash use."""
    return max(0., scheduled - LAST_REFI) if covenant_net() else scheduled


def split():
    return os.getenv("SPE_M25B_SPLIT", "") == "1"


def maturity():
    v = os.getenv("SPE_M25B_MATURITY", "")
    return float(v) if v else None


def active():
    return split() or maturity() is not None


def _flag(name):
    return os.getenv(name, "") == "1"


def _cal():
    v = os.getenv("SPE_M25B_CAL", "")
    c = tuple(float(x) for x in v.split(",")) if v else DEFAULT_CAL
    if len(c) != 4 or not all(0. <= x <= 1. for x in c):
        raise ValueError("SPE_M25B_CAL needs four shares")
    return c


def _groups():
    if not split():
        return ("ALL",), dict(loan=dict(ALL=1.), dep=dict(ALL=1.), ocf=dict(ALL=1.), inv=dict(ALL=1.))
    l, d, w, k = _cal()
    return ("D", "S"), dict(loan=dict(D=l, S=1-l), dep=dict(D=d, S=1-d), ocf=dict(D=w, S=1-w), inv=dict(D=k, S=1-k))


def _targets(floor, gdp_prior):
    """Cash target by group.  D holds its opening deposit/GDP ratio; S and the unsplit firm keep the formal floor share."""
    names, sh = _groups()
    if names == ("ALL",):
        return dict(ALL=floor)
    return dict(D=STATE["dep0"] * sh["dep"]["D"] * gdp_prior / STATE["gdp0"], S=floor * sh["dep"]["S"])


def open_year(year, session, dep, loans, prior_rows, gdp_prior, floor, scheduled_due):
    """Predetermined at the opening of the year from the previous accepted year only."""
    global STATE, CUR, ROWS, LAST_REFI
    from fin_credit import P0
    names, sh = _groups()
    inc = session.s.get("inc_nfc", 0.)
    if year == 2027 or STATE is None:
        ROWS = []
        LAST_REFI = 0.
        legacy = loans - inc
        if abs(inc) > TOL:
            raise ValueError("M25B needs an opening without incremental NFC loans")
        STATE = dict(dep0=dep, gdp0=gdp_prior, loan0=legacy,
                     dep={g: dep * sh["dep"][g] for g in names},
                     legacy={g: legacy * sh["loan"][g] for g in names},
                     inc={g: 0. for g in names}, arrears={g: 0. for g in names}, delta={g: 0. for g in names})
    # reconcile with the ledger; anything booked outside the group flows (e.g. write-offs) is recorded, not hidden
    adjust_dep = dep - math.fsum(STATE["dep"].values())
    adjust_inc = inc - math.fsum(STATE["inc"].values())
    adjust_legacy = (loans - inc) - math.fsum(STATE["legacy"].values())
    total = math.fsum(STATE["inc"].values())
    for g in names:
        STATE["dep"][g] += sh["ocf"][g] * adjust_dep
        STATE["inc"][g] += adjust_inc * (STATE["inc"][g] / total if total > 0 else sh["inv"][g])
        STATE["legacy"][g] += sh["loan"][g] * adjust_legacy
    p = {**P0, **session.p}
    base = max(0., session.s.get("screen_base_prior", 0.))
    ocf_prior = float(prior_rows[-1]["operating_cash"]) if prior_rows else base
    m = maturity()
    rate = 0. if m is None else min(1., SHORT_SHARE + (1. - SHORT_SHARE) / m)
    targets = _targets(floor, gdp_prior)
    out = {}
    total_inc = math.fsum(STATE["inc"].values())
    for g in names:
        legacy, ginc = STATE["legacy"][g], STATE["inc"][g]
        debt = legacy + ginc
        limit = p["lev_nfc"] * base * sh["loan"][g]
        cash_flow = sh["ocf"][g] * ocf_prior
        # principal already past due stays due; only the performing part matures again
        overdue = STATE["arrears"][g]
        maturing = 0. if m is None else overdue + rate * max(0., legacy - overdue)
        wanted = maturing
        sweep = 0.
        if maturing > 0 and g == "S" and _flag("SPE_M25B_SWEEP"):
            sweep = min(maturing, max(0., STATE["dep"][g] - targets[g]))
            wanted = maturing - sweep
        after = debt - maturing
        if wanted <= 0:
            approved, reason = 0., "NO_REQUEST"
        elif after > limit + TOL:
            approved, reason = 0., "REJECT_OVER_LIMIT"
        elif cash_flow <= 0 and not _flag("SPE_M25B_ROLL_WAIVER"):
            approved, reason = 0., "REJECT_REPAYMENT_CAPACITY"
        else:
            approved = min(wanted, max(0., limit - after))
            reason = "APPROVED" if approved >= wanted - TOL else "PARTIAL_BORROWER_LIMIT"
        due_cash = maturing - approved
        paid = min(due_cash, max(0., STATE["dep"][g]))
        unpaid = due_cash - paid
        new_arrears = max(0., unpaid - overdue)
        inc_share = ginc / total_inc if total_inc > 0 else 0.
        # Applications this year are of two kinds.  Refinancing the instalments of new cohorts due this year follows
        # the rollover rule (borrower limit and positive cash flow).  Net new money also has to pass the existing
        # repayment-capacity screen (cash flow x maturity).
        due = scheduled_due * inc_share
        room = max(0., limit - (debt - paid - due))
        eligible = cash_flow > 0 or _flag("SPE_M25B_ROLL_WAIVER")
        capacity = 0. if cash_flow <= 0 else cash_flow * p["maturity"]
        out[g] = dict(legacy_open=legacy, inc_open=ginc, dep_open=STATE["dep"][g], limit=limit, cash_flow_prior=cash_flow,
                      maturing=maturing, roll_request=wanted, roll_approved=approved, roll_reason=reason, swept=sweep,
                      legacy_paid=paid, legacy_unpaid=unpaid, legacy_new_arrears=new_arrears,
                      new_room=room, new_capacity=capacity, eligible=eligible,
                      scheduled=due, target=targets[g], application=None)
    if prior_rows and split():
        row = prior_rows[-1]
        planned = float(row["maintenance_demand"]) + float(row["expansion_demand"])
        for g in names:
            o = out[g]
            cash = o["dep_open"] + o["cash_flow_prior"] - o["scheduled"] - o["legacy_paid"] - STATE["delta"][g]
            o["application"] = max(0., sh["inv"][g] * planned + o["target"] - cash)
    session.s["m25b_new_arrears"] = math.fsum(o["legacy_new_arrears"] for o in out.values())
    CUR = dict(year=year, groups=out, names=names, share=sh, adjust=(adjust_dep, adjust_inc, adjust_legacy),
               legacy_paid=math.fsum(o["legacy_paid"] for o in out.values()))
    return CUR


def _screen(o, request):
    """Split an application into refinancing and net new money and apply the group limits."""
    refi = min(request, o["scheduled"])
    refi_ok = min(refi, o["new_room"]) if o["eligible"] else 0.
    new_ok = min(request - refi, o["new_capacity"], max(0., o["new_room"] - refi_ok))
    return refi, refi_ok, new_ok


def trial(funding_inputs, repay_incremental, approval):
    """Group funding plan for one solver trial.  Returns the firm's own funds, credit used, budget and bank demand."""
    names, sh = CUR["names"], CUR["share"]
    planned = funding_inputs["maintenance"] + funding_inputs["expansion"]
    gov = max(0., funding_inputs["commitments"] - repay_incremental)
    work = {}
    for g in names:
        o = CUR["groups"][g]
        before = o["dep_open"] + sh["ocf"][g] * funding_inputs["operating_cash"] - gov * sh["dep"][g] - o["legacy_paid"] - STATE["delta"][g]
        cash = before - o["scheduled"]
        plan = sh["inv"][g] * planned
        # financing need: planned investment plus any shortfall of cash below its target (debt service included)
        need = max(0., plan + o["target"] - cash)
        request = need if o["application"] is None else o["application"]
        refi, refi_ok, new_ok = _screen(o, request)
        work[g] = dict(before=before, cash=cash, target=o["target"], plan=plan, need=need, request=request,
                       refi_request=refi, refi_screened=refi_ok, new_screened=new_ok, screened=refi_ok + new_ok)
    total_screened = math.fsum(w["screened"] for w in work.values())
    result = {}
    used_total, invest_total, funds_total = 0., 0., 0.
    for g, w in work.items():
        share = w["screened"] / total_screened if total_screened > 0 else 0.
        granted = max(0., approval) * share
        used = min(granted, w["need"])
        # the target is not an absolute floor: after credit, deposits can be drawn down to zero to keep investing
        keep = w["target"] if _flag("SPE_M25B_HARD_FLOOR") else 0.
        invest = min(w["plan"], max(0., w["cash"] + used - keep))
        drawn = max(0., invest - used - max(0., w["cash"] - w["target"]))
        # a group can only service its own instalments from its own money (no silent intra-group transfer)
        funds = min(CUR["groups"][g]["scheduled"], max(0., w["before"] + used))
        result.update({"M25B_%s_%s" % (g, k): v for k, v in dict(
            plan=w["plan"], need=w["need"], request=w["request"], refi_request=w["refi_request"],
            refi_screened=w["refi_screened"], new_screened=w["new_screened"], screened=w["screened"],
            granted=granted, used=used, buffer_drawn=drawn, invest=invest, cash_before=w["cash"],
            repay_funds=funds).items()})
        used_total += used
        invest_total += invest
        funds_total += funds
    result["M25B_repay_funds"] = funds_total
    result["M25B_repay_shortfall"] = math.fsum(CUR["groups"][g]["scheduled"] for g in names) - funds_total
    # own may be negative: credit that covers debt service stays on deposit
    return dict(own=invest_total - used_total, used=used_total, budget=invest_total,
                bank_demand=total_screened, legacy_paid=CUR["legacy_paid"], detail=result)


def commit(year, row, approved, dep_close, loans_close, flows=()):
    """Update the group balances from the accepted year; the residual of the ledger is split by the cash-flow share."""
    global LAST_REFI
    names, sh = CUR["names"], CUR["share"]
    total_inc = math.fsum(STATE["inc"].values())
    if split():
        LAST_REFI = math.fsum(min(row["M25B_%s_used" % g], row["M25B_%s_refi_screened" % g]) for g in names)
    draw, paid = approved["approved_nfc"], approved["principal_nfc"]
    if split():
        used = {g: row["M25B_%s_used" % g] for g in names}
        invest = {g: row["M25B_%s_invest" % g] for g in names}
    else:
        used, invest = {"ALL": 1.}, {"ALL": 0.}
    total_used = math.fsum(used.values())
    new = {g: (draw * used[g] / total_used if total_used > 0 else draw * sh["inv"][g]) for g in names}
    principal = {g: (paid * STATE["inc"][g] / total_inc if total_inc > 0 else 0.) for g in names}
    explicit = {g: new[g] - principal[g] - CUR["groups"][g]["legacy_paid"] - invest[g] for g in names}
    # optional: net interest follows each group's loans and deposits instead of its cash-flow share.
    # delta sums to zero, so the consolidated ledger is unchanged; next year's group plan uses it as known information.
    delta = {g: 0. for g in names}
    if split() and _flag("SPE_M25B_INTEREST"):
        paid_int = math.fsum(a for y, src, dst, item, a in flows if y == year and src == "NFC" and item == "direct_loan_interest")
        recv_int = math.fsum(a for y, src, dst, item, a in flows if y == year and dst == "NFC" and item == "direct_deposit_interest")
        loans = {g: CUR["groups"][g]["legacy_open"] + CUR["groups"][g]["inc_open"] for g in names}
        deps = {g: STATE["dep"][g] for g in names}
        tl, td = math.fsum(loans.values()), math.fsum(deps.values())
        delta = {g: paid_int * (loans[g] / tl - sh["ocf"][g]) - recv_int * (deps[g] / td - sh["ocf"][g]) for g in names}
        explicit = {g: explicit[g] - delta[g] for g in names}
    residual = dep_close - math.fsum(STATE["dep"].values()) - math.fsum(explicit.values()) - math.fsum(delta.values())
    STATE["delta"] = delta
    for g in names:
        o = CUR["groups"][g]
        opening = STATE["dep"][g]
        STATE["dep"][g] = opening + explicit[g] + sh["ocf"][g] * residual
        STATE["legacy"][g] -= o["legacy_paid"]
        STATE["inc"][g] += new[g] - principal[g]
        STATE["arrears"][g] = o["legacy_unpaid"]
        rec = dict(year=year, group=g, open_adjust_deposit=CUR["adjust"][0], open_adjust_new_loans=CUR["adjust"][1],
                   open_adjust_legacy=CUR["adjust"][2], deposit_open=opening, deposit_close=STATE["dep"][g],
                   residual_allocated=sh["ocf"][g] * residual, cash_target=o["target"],
                   loans_open=o["legacy_open"] + o["inc_open"], loans_close=STATE["legacy"][g] + STATE["inc"][g],
                   legacy_open=o["legacy_open"], legacy_close=STATE["legacy"][g], new_cohort_open=o["inc_open"],
                   new_cohort_close=STATE["inc"][g], borrower_limit=o["limit"], cash_flow_prior=o["cash_flow_prior"],
                   maturing=o["maturing"], roll_request=o["roll_request"], roll_approved=o["roll_approved"],
                   roll_reason=o["roll_reason"], swept=o["swept"], legacy_repaid=o["legacy_paid"],
                   legacy_overdue_close=o["legacy_unpaid"], legacy_new_arrears=o["legacy_new_arrears"],
                   new_room=o["new_room"], new_capacity=o["new_capacity"], instalment_due=o["scheduled"],
                   new_loan=new[g], new_principal_repaid=principal[g], interest_reallocated=delta[g])
        for k in ("plan", "need", "request", "refi_request", "refi_screened", "new_screened", "screened", "granted",
                  "used", "buffer_drawn", "invest", "cash_before", "repay_funds"):
            rec["inv_" + k] = row.get("M25B_%s_%s" % (g, k), "")
        ROWS.append(rec)
    if abs(math.fsum(STATE["dep"].values()) - dep_close) > 1e-6:
        raise ValueError(("group deposits do not add up", year))
    if abs(math.fsum(STATE["legacy"].values()) + math.fsum(STATE["inc"].values()) - loans_close) > 1e-6:
        raise ValueError(("group loans do not add up", year,
                          math.fsum(STATE["legacy"].values()) + math.fsum(STATE["inc"].values()), loans_close))
    path = os.getenv("SPE_M25B_OUT", "")
    if path:
        with open(path, "w", newline="") as h:
            w = csv.DictWriter(h, fieldnames=list(ROWS[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(ROWS)
