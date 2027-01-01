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
M-25b follow-up (each OFF unless set; any of the first four turns on owner-tagged loan cohorts):
  SPE_M25B_TAG=1            owner-tagged contracts only (control case for the four switches below)
  SPE_M25B_STRICT_B=1       covenant deducts only own-money principal (executed refinancing excluded), by group
  SPE_M25B_GROUPFLOW=1      group interest, dividends and capital-linked share of operating cash
  SPE_M25B_RESCHEDULE=1     term extension / principal holiday for viable groups (a modification, not forgiveness)
  SPE_M25B_WC=1             separate one-year working-capital loans within the existing limits
  SPE_M25B_EXT, SPE_M25B_DEBT_YEARS, SPE_M25B_LEV, SPE_M25B_CAPYEARS   sensitivities
  SPE_M25B_MAXIT=<n>        solver iteration budget (tolerances are not changed)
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


def new_mode():
    return split() and any(_flag(n) for n in ("SPE_M25B_TAG", "SPE_M25B_STRICT_B", "SPE_M25B_GROUPFLOW",
                                              "SPE_M25B_RESCHEDULE", "SPE_M25B_WC"))


def iteration_limit(default):
    v = os.getenv("SPE_M25B_MAXIT", "")
    return max(default, int(v) + 1) if v else default


def covenant_cap(operating_cash, scheduled):
    """Dividend covenant cap.  Strict plan B: the sum of group distributable amounts from the previous accepted year."""
    if split() and _flag("SPE_M25B_STRICT_B") and STATE is not None and STATE.get("dist") is not None:
        return math.fsum(STATE["dist"].values())
    return max(0., operating_cash - covenant_due(scheduled))


def _num(name, default):
    v = os.getenv(name, "")
    return float(v) if v else default


def _owner_sum(cohorts, g, f):
    return math.fsum(f(c) for c in cohorts if c.get("g", "D") == g)


def _balance(c):
    return c["principal"] - c["paid"]


def _past_due(c):
    return max(0., c.get("due_cum", 0.) - c["paid"])


def _probe(session, year, p):
    """Cohorts as they will stand this year before payment (copy; the state is not touched)."""
    from credit_engine import cohort_new, cohort_step
    _, st = cohort_step(session.s.get("cohorts_nfc", cohort_new()), year, 0., 0., int(p["maturity"]),
                        p["loss_given_arrears"])
    return st["cohorts"]


def _capital_shares(names, sh, capital):
    """Share of operating cash that follows each group's capital: unfilled replacement lowers the group's share."""
    raw = {g: sh["ocf"][g] * max(0.05, 1. - STATE["gap"][g] / (sh["inv"][g] * capital)) for g in names}
    total = math.fsum(raw.values())
    return {g: raw[g] / total for g in names}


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


def open_year(year, session, dep, loans, prior_rows, gdp_prior, floor, scheduled_due, capital=None):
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
                     inc={g: 0. for g in names}, arrears={g: 0. for g in names}, delta={g: 0. for g in names},
                     gap={g: 0. for g in names}, wc_run={g: 0 for g in names}, ni={g: 0. for g in names},
                     div={g: 0. for g in names}, ni_total=0., dist=None)
    new = new_mode()
    written = {g: 0. for g in names}
    if new:
        cohorts = session.s.setdefault("cohorts_nfc", dict(cohorts=[]))["cohorts"]
        for c in cohorts:
            c.setdefault("g", "D")
        balance = {g: _owner_sum(cohorts, g, _balance) for g in names}
        if abs(math.fsum(balance.values()) - inc) > 1e-6:
            raise ValueError(("owner cohorts do not add up to incremental loans", year, balance, inc))
        written = {g: STATE["inc"][g] - balance[g] for g in names}
        STATE["inc"] = balance
    # reconcile with the ledger; anything booked outside the group flows (e.g. write-offs) is recorded, not hidden
    adjust_dep = dep - math.fsum(STATE["dep"].values())
    adjust_inc = inc - math.fsum(STATE["inc"].values())
    adjust_legacy = (loans - inc) - math.fsum(STATE["legacy"].values())
    total = math.fsum(STATE["inc"].values())
    if new:
        adjust_inc = 0.
    for g in names:
        STATE["dep"][g] += sh["ocf"][g] * adjust_dep
        STATE["inc"][g] += adjust_inc * (STATE["inc"][g] / total if total > 0 else sh["inv"][g])
        STATE["legacy"][g] += sh["loan"][g] * adjust_legacy
    p = {**P0, **session.p}
    base = max(0., session.s.get("screen_base_prior", 0.))
    ocf_prior = float(prior_rows[-1]["operating_cash"]) if prior_rows else base
    groupflow = new and _flag("SPE_M25B_GROUPFLOW")
    if groupflow:
        share_now = _capital_shares(names, sh, capital)
        cf_group = {g: share_now[g] * (ocf_prior + STATE["ni_total"]) - STATE["ni"][g] for g in names}
    else:
        share_now = dict(sh["ocf"])
        cf_group = {g: sh["ocf"][g] * ocf_prior for g in names}
    if new and os.getenv("SPE_M25B_LEV", ""):
        session.p["lev_nfc"] = p["lev_nfc"] = float(os.environ["SPE_M25B_LEV"])
    restructured = {g: 0. for g in names}
    m = maturity()
    rate = 0. if m is None else min(1., SHORT_SHARE + (1. - SHORT_SHARE) / m)
    targets = _targets(floor, gdp_prior)
    out = {}
    total_inc = math.fsum(STATE["inc"].values())
    for g in names:
        legacy, ginc = STATE["legacy"][g], STATE["inc"][g]
        debt = legacy + ginc
        limit = p["lev_nfc"] * base * sh["loan"][g]
        cash_flow = cf_group[g]
        # principal already past due stays due; only the performing part matures again
        overdue = 0. if new else STATE["arrears"][g]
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
        # follow-up: term extension / principal holiday, decided at the opening from the previous year's information
        floor_g = floor * sh["dep"][g]
        rs = dict(shortfall=0., approved=0., reason="OFF", cohort=0., legacy=0.)
        if new and _flag("SPE_M25B_RESCHEDULE"):
            rs = _reschedule(year, session, p, g, legacy, ginc, cash_flow, floor_g, maturing - approved)
            restructured[g] = rs["approved"]
            if rs["legacy"] > 0:      # legacy principal moved to its own schedule; the loan total does not change
                maturing -= rs["legacy"]
                STATE["legacy"][g] -= rs["legacy"]
                STATE["inc"][g] += rs["legacy"]
                session.s["inc_nfc"] += rs["legacy"]
        due_cash = maturing - approved
        paid = min(due_cash, max(0., STATE["dep"][g]))
        unpaid = due_cash - paid
        new_arrears = max(0., unpaid - overdue)
        converted = 0.
        if new and unpaid > 1e-12:   # unpaid legacy principal becomes an overdue contract (arrears and write-off rules apply)
            st = session.s["cohorts_nfc"]
            st["cohorts"].append(dict(year=year - (0.35 if g == "D" else 0.15), vintage=year, g=g, principal=unpaid,
                                      paid=0., due_cum=unpaid, flat=True))
            st["arrears_prev"] = st.get("arrears_prev", 0.) + unpaid
            session.s["inc_nfc"] += unpaid
            session.s["arrears_nfc"] += unpaid
            STATE["legacy"][g] -= unpaid
            STATE["inc"][g] += unpaid
            converted = unpaid
        inc_share = ginc / total_inc if total_inc > 0 else 0.
        # Applications this year are of two kinds.  Refinancing the instalments of new cohorts due this year follows
        # the rollover rule (borrower limit and positive cash flow).  Net new money also has to pass the existing
        # repayment-capacity screen (cash flow x maturity).
        if new:
            probe = _probe(session, year, p)
            due = _owner_sum(probe, g, _past_due)
        else:
            due = scheduled_due * inc_share
        room = max(0., limit - (debt - paid - due))
        eligible = cash_flow > 0 or _flag("SPE_M25B_ROLL_WAIVER")
        capacity = 0. if cash_flow <= 0 else cash_flow * _num("SPE_M25B_CAPYEARS", p["maturity"])
        out[g] = dict(legacy_open=legacy, inc_open=ginc, dep_open=STATE["dep"][g], limit=limit, cash_flow_prior=cash_flow,
                      maturing=maturing, roll_request=wanted, roll_approved=approved, roll_reason=reason, swept=sweep,
                      legacy_paid=paid, legacy_unpaid=unpaid, legacy_new_arrears=new_arrears,
                      new_room=room, new_capacity=capacity, eligible=eligible,
                      scheduled=due, target=targets[g], application=None, floor=floor_g, rs=rs, converted=converted,
                      written=written[g], arrears_open=(_owner_sum(session.s["cohorts_nfc"]["cohorts"], g, _past_due)
                                                        if new else 0.))
    if prior_rows and split():
        row = prior_rows[-1]
        planned = float(row["maintenance_demand"]) + float(row["expansion_demand"])
        for g in names:
            o = out[g]
            cash = o["dep_open"] + o["cash_flow_prior"] - o["scheduled"] - o["legacy_paid"] - STATE["delta"][g]
            if groupflow:
                cash -= STATE["div"][g]
            o["application"] = max(0., sh["inv"][g] * planned + o["target"] - cash)
    session.s["m25b_new_arrears"] = math.fsum(o["legacy_new_arrears"] for o in out.values()) + math.fsum(restructured.values())
    CUR = dict(year=year, groups=out, names=names, share=sh, adjust=(adjust_dep, adjust_inc, adjust_legacy),
               capital_share=share_now, capital=capital, groupflow=groupflow,
               legacy_paid=math.fsum(o["legacy_paid"] for o in out.values()))
    return CUR


def _commit_new(year, row, draw, dep_close, loans_close, flows, session, declared_dividend):
    """Follow-up accounting: owner-tagged cohorts, explicit group flows, group distributable amount for next year."""
    names, sh, share = CUR["names"], CUR["share"], CUR["capital_share"]
    G = CUR["groups"]
    used = {g: row["M25B_%s_used" % g] for g in names}
    total_used = math.fsum(used.values())
    new = {g: (draw * used[g] / total_used if total_used > 0 else draw * sh["inv"][g]) for g in names}
    parts = {}
    for g in names:
        refi = min(used[g], row["M25B_%s_refi_screened" % g])
        wc = min(used[g] - refi, row["M25B_%s_wc_screened" % g])
        f = new[g] / used[g] if used[g] > 0 else 0.
        parts[g] = dict(refi=refi * f, wc=wc * f, inv=new[g] - refi * f - wc * f)
    st = session.s["cohorts_nfc"]
    fresh = [c for c in st["cohorts"] if c["year"] == year and "g" not in c]
    if draw > 0:
        if len(fresh) != 1 or abs(fresh[0]["principal"] - draw) > 1e-6:
            raise ValueError(("this year's cohort not found", year, draw, fresh))
        st["cohorts"].remove(fresh[0])
        pieces = []
        for g in names:
            main = new[g] - parts[g]["wc"]
            if main > 0:
                pieces.append(dict(year=year + (0. if g == "D" else 0.25), vintage=year, g=g, principal=main, paid=0.,
                                   due_cum=0.))
            if parts[g]["wc"] > 1e-12:
                pieces.append(dict(year=year + (0.5 if g == "D" else 0.6), vintage=year, g=g, term=1,
                                   principal=parts[g]["wc"], paid=0., due_cum=0.))
            elif parts[g]["wc"] > 0 and main > 0:
                pieces[-1]["principal"] += parts[g]["wc"]
        pieces[-1]["principal"] += draw - math.fsum(c["principal"] for c in pieces)
        st["cohorts"].extend(pieces)
    balance = {g: _owner_sum(st["cohorts"], g, _balance) for g in names}
    principal = {g: STATE["inc"][g] + new[g] - balance[g] for g in names}
    invest = {g: row["M25B_%s_invest" % g] for g in names}
    loans_open = {g: G[g]["legacy_open"] + G[g]["inc_open"] for g in names}
    dep_open = {g: STATE["dep"][g] for g in names}
    loan_int = math.fsum(a for y, src, dst, item, a in flows if y == year and src == "NFC" and item == "direct_loan_interest")
    dep_int = math.fsum(a for y, src, dst, item, a in flows if y == year and dst == "NFC" and item == "direct_deposit_interest")
    dividends = declared_dividend   # settled inside the native property-income line, so it is not in these flows
    tl, td = math.fsum(loans_open.values()), math.fsum(dep_open.values())
    netint = {g: loan_int * loans_open[g] / tl - dep_int * dep_open[g] / td for g in names}
    prior_dist = STATE["dist"]
    dist_total = math.fsum(prior_dist.values()) if prior_dist else 0.
    dividend = {g: dividends * (prior_dist[g] / dist_total if dist_total > 0 else share[g]) for g in names}
    if not CUR["groupflow"]:
        netint = {g: share[g] * (loan_int - dep_int) for g in names}
        dividend = {g: share[g] * dividends for g in names}
    explicit = {g: new[g] - principal[g] - G[g]["legacy_paid"] - invest[g] - dividend[g] - netint[g] for g in names}
    residual = dep_close - math.fsum(dep_open.values()) - math.fsum(explicit.values())
    operating = float(row["D_nfc_operating_cash_raw"])
    ni_total = loan_int - dep_int
    cf = ({g: share[g] * (operating + ni_total) - netint[g] for g in names} if CUR["groupflow"]
          else {g: sh["ocf"][g] * operating for g in names})
    delta_capital = float(row["CFP_maintenance_demand"]) / CUR["capital"]
    planned = float(row["CFP_maintenance_demand"]) + float(row["CFP_expansion_demand"])
    dist = {}
    for g in names:
        o = G[g]
        STATE["dep"][g] = dep_open[g] + explicit[g] + share[g] * residual
        STATE["legacy"][g] -= o["legacy_paid"]
        written_open = o["written"]
        STATE["inc"][g] = balance[g]
        executed_refi = min(parts[g]["refi"], max(0., principal[g]))
        own_principal = max(0., principal[g]) + o["legacy_paid"] - executed_refi
        arrears = _owner_sum(st["cohorts"], g, _past_due)
        modified = _owner_sum(st["cohorts"], g, lambda c: _balance(c) if c.get("rs", 0.) else 0.)
        dist[g] = 0. if arrears > 1e-8 or modified > 1e-6 else max(0., min(cf[g] - own_principal,
                                                                        STATE["dep"][g] - o["floor"]))
        STATE["wc_run"][g] = STATE["wc_run"][g] + 1 if parts[g]["wc"] > 1e-6 else 0
        STATE["gap"][g] = STATE["gap"][g] * (1. - delta_capital) + sh["inv"][g] * planned - invest[g]
        rec = dict(year=year, group=g, open_adjust_deposit=CUR["adjust"][0], open_adjust_new_loans=written_open,
                   open_adjust_legacy=CUR["adjust"][2], deposit_open=dep_open[g], deposit_close=STATE["dep"][g],
                   residual_allocated=share[g] * residual, cash_target=o["target"], loans_open=loans_open[g],
                   loans_close=STATE["legacy"][g] + STATE["inc"][g], legacy_open=o["legacy_open"],
                   legacy_close=STATE["legacy"][g], new_cohort_open=o["inc_open"], new_cohort_close=STATE["inc"][g],
                   borrower_limit=o["limit"], cash_flow_prior=o["cash_flow_prior"], maturing=o["maturing"],
                   roll_request=o["roll_request"], roll_approved=o["roll_approved"], roll_reason=o["roll_reason"],
                   swept=o["swept"], legacy_repaid=o["legacy_paid"], legacy_overdue_close=0.,
                   legacy_new_arrears=o["legacy_new_arrears"], new_room=o["new_room"], new_capacity=o["new_capacity"],
                   instalment_due=o["scheduled"], new_loan=new[g], new_principal_repaid=principal[g],
                   interest_reallocated=0., new_refi=parts[g]["refi"], new_working_capital=parts[g]["wc"],
                   new_investment=parts[g]["inv"], executed_refi_on_principal=executed_refi,
                   own_money_principal=own_principal, reschedule_shortfall=o["rs"]["shortfall"],
                   reschedule_approved=o["rs"]["approved"], reschedule_reason=o["rs"]["reason"],
                   reschedule_legacy=o["rs"]["legacy"], legacy_to_overdue=o["converted"],
                   written_off_prior_year=written_open, arrears_close=arrears, modified_balance=modified,
                   net_interest=netint[g], dividend=dividend[g], distributable_next=dist[g],
                   operating_share=share[g], cash_flow=cf[g])
        for k in ("plan", "need", "request", "refi_request", "refi_screened", "new_screened", "screened", "granted",
                  "used", "buffer_drawn", "invest", "cash_before", "repay_funds", "wc_request", "wc_screened"):
            rec["inv_" + k] = row.get("M25B_%s_%s" % (g, k), "")
        ROWS.append(rec)
    STATE.update(ni=netint, ni_total=ni_total, div=dividend, dist=dist)
    _close(year, dep_close, loans_close)


def _close(year, dep_close, loans_close):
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
        if CUR["groupflow"]:
            cf_now = CUR["capital_share"][g] * (funding_inputs["operating_cash"] + STATE["ni_total"]) - STATE["ni"][g]
            before = o["dep_open"] + cf_now - STATE["div"][g] - gov * sh["dep"][g] - o["legacy_paid"]
        cash = before - o["scheduled"]
        plan = sh["inv"][g] * planned
        # financing need: planned investment plus any shortfall of cash below its target (debt service included)
        need = max(0., plan + o["target"] - cash)
        request = need if o["application"] is None else o["application"]
        refi, refi_ok, new_ok = _screen(o, request)
        wc_request = wc_ok = 0.
        if new_mode() and _flag("SPE_M25B_WC"):
            # three applications in order of priority; together they equal the single request (no double counting)
            wc_request = min(request - refi, max(0., o["floor"] - (cash + refi)))
            chronic = STATE["wc_run"][g] >= 3
            if o["cash_flow_prior"] > 0 and o["arrears_open"] <= 1e-8 and not chronic:
                wc_ok = min(wc_request, o["cash_flow_prior"], max(0., o["new_room"] - refi_ok))
            new_ok = min(request - refi - wc_request, max(0., o["new_capacity"] - wc_ok),
                         max(0., o["new_room"] - refi_ok - wc_ok)) + wc_ok
        work[g] = dict(before=before, cash=cash, target=o["target"], plan=plan, need=need, request=request,
                       refi_request=refi, refi_screened=refi_ok, new_screened=new_ok, screened=refi_ok + new_ok,
                       wc_request=wc_request, wc_screened=wc_ok)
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
            repay_funds=funds, **(dict(wc_request=w["wc_request"], wc_screened=w["wc_screened"])
                                  if new_mode() else {})).items()})
        used_total += used
        invest_total += invest
        funds_total += funds
    result["M25B_repay_funds"] = funds_total
    result["M25B_repay_shortfall"] = math.fsum(CUR["groups"][g]["scheduled"] for g in names) - funds_total
    # own may be negative: credit that covers debt service stays on deposit
    return dict(own=invest_total - used_total, used=used_total, budget=invest_total,
                bank_demand=total_screened, legacy_paid=CUR["legacy_paid"], detail=result)


def _reschedule(year, session, p, g, legacy, ginc, cash_flow, floor_g, legacy_cash):
    """Term extension with a one-year holiday.  A non-performing modification: nothing is forgiven, interest runs on the
    outstanding principal, the amount is provisioned, each contract can be modified once, overdue amounts are not touched."""
    probe = _probe(session, year, p)
    cohorts = session.s["cohorts_nfc"]["cohorts"]
    old_due = {c["year"]: c.get("due_cum", 0.) for c in cohorts}
    inst = {c["year"]: max(0., c.get("due_cum", 0.) - old_due.get(c["year"], 0.)) for c in probe
            if c.get("g", "D") == g and not c.get("rs", 0.)}
    service = _owner_sum(probe, g, _past_due) + legacy_cash
    available = STATE["dep"][g] + cash_flow - floor_g
    short = service - max(0., available)
    result = dict(shortfall=max(0., short), approved=0., reason="NOT_NEEDED", cohort=0., legacy=0.)
    if short <= 1e-6:
        return result
    deferrable = legacy_cash + math.fsum(inst.values())
    amount = min(short, deferrable)
    s = session.s
    assets = s["loans_hh"] + s["loans_nfc"] + s["bonds"] + s["reserves"] + s.get("other_loans", 0.)
    headroom = s["equity"] - p["k_min"] * assets
    years = (legacy + ginc - STATE["dep"][g]) / cash_flow if cash_flow > 0 else float("inf")
    if cash_flow <= 0:
        result["reason"] = "REJECT_NOT_VIABLE"
    # public workout criterion: debt at the END of the plan (1 year holiday + extension) at most about 10 x cash flow
    elif years - (1 + int(_num("SPE_M25B_EXT", 5))) > _num("SPE_M25B_DEBT_YEARS", 10.):
        result["reason"] = "REJECT_DEBT_YEARS"
    elif amount <= 1e-9:
        result["reason"] = "REJECT_NOTHING_DEFERRABLE"
    elif p["loss_given_arrears"] * amount > headroom:
        result["reason"] = "REJECT_BANK_CAPITAL"
    else:
        ext = int(_num("SPE_M25B_EXT", 5))
        from_legacy = amount * legacy_cash / deferrable
        from_cohorts = amount - from_legacy
        total_inst = math.fsum(inst.values())
        for c in cohorts:
            part = from_cohorts * inst.get(c["year"], 0.) / total_inst if total_inst > 0 else 0.
            if part > 0:
                adj = c.setdefault("adj", {})
                adj[year] = adj.get(year, 0.) - part
                for k in range(1, ext + 1):
                    adj[year + 1 + k] = adj.get(year + 1 + k, 0.) + part / ext
                c["rs"] = c.get("rs", 0.) + part
        if from_legacy > 0:
            cohorts.append(dict(year=year - (0.3 if g == "D" else 0.2), vintage=year, g=g, principal=from_legacy, paid=0.,
                                due_cum=0., flat=True, rs=from_legacy,
                                adj={year + 1 + k: from_legacy / ext for k in range(1, ext + 1)}))
        result.update(approved=amount, cohort=from_cohorts, legacy=from_legacy,
                      reason="APPROVED" if amount >= short - 1e-6 else "PARTIAL")
    return result


def commit(year, row, approved, dep_close, loans_close, flows=(), session=None, declared_dividend=0.):
    """Update the group balances from the accepted year; the residual of the ledger is split by the cash-flow share."""
    global LAST_REFI
    names, sh = CUR["names"], CUR["share"]
    total_inc = math.fsum(STATE["inc"].values())
    if split():
        LAST_REFI = math.fsum(min(row["M25B_%s_used" % g], row["M25B_%s_refi_screened" % g]) for g in names)
    draw, paid = approved["approved_nfc"], approved["principal_nfc"]
    if new_mode():
        return _commit_new(year, row, draw, dep_close, loans_close, flows, session, declared_dividend)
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
