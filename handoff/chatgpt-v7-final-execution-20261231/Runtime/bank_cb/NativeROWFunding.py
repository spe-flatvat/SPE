"""Artificial JPY ROW contracts on trial-local cash and the existing FCE waterfall."""
from dataclasses import dataclass, replace
from math import fsum, isfinite
import os

from expect import InfoSet
from extacct import Books
from rowfund import coupon_due, exchange_in_kind, form_bid, form_request, issue_bond, match, settle_claim

START = int(os.getenv("SPE_ROW_FUNDING_START", "2039"))   # M24l: start year switch; default unchanged
# M24ac (default OFF): residents' net acquisition of ROW securities (external financial account).
# SPE_ROW_FA = GDP:<share of prior-year nominal GDP> | INCOME:<share of prior-year net cash property income from ROW>
FA = os.getenv("SPE_ROW_FA", "")
if FA and FA.split(":")[0] not in ("GDP", "INCOME"):
    raise ValueError("SPE_ROW_FA must be GDP:<share> or INCOME:<share>")
FA_FIRST = {"GDP": 642.4147, "INCOME": 30.36}   # FY2024 SNA nominal GDP / BOP primary income 41.71 less SNA net reinvested earnings 11.35 (2027 base only)
RATE = float(os.getenv("SPE_ROW_FA_RATE", ".03")) if FA else .03
MATURITY = 99 if FA else 5   # FA mode: net acquisition, no redemption inside the horizon
# M24ad (default OFF): sector-wise acquisition, holding and income return of the same ROW securities.
# Shares and instrument mix (direct investment / portfolio / deposits-loans): BOJ flow of funds FY2025,
# reinvested earnings removed from direct investment. Yields: direct .04519 cash + .03333 reinvested
# (existing model values), portfolio .0363 and other investment .0343 (BOP FY2025 income / IIP end-2025).
ALLOC = os.getenv("SPE_ROW_FA_ALLOC", "")
if ALLOC and (ALLOC != "SECTOR" or not FA):
    raise ValueError("SPE_ROW_FA_ALLOC=SECTOR needs SPE_ROW_FA")
def _pairs(name, default):
    return {k: tuple(float(x) for x in v.split("/"))
            for k, v in (item.split(":") for item in os.getenv(name, default).split(","))}
HOLDERS = ("HH", "NFC", "FIN")
WEIGHT = {k: v[0] for k, v in _pairs("SPE_ROW_FA_SHARES", "HH:0.161,NFC:0.547,FIN:0.292").items()}
MIX = _pairs("SPE_ROW_FA_MIX", "HH:0/0.958/0.042,NFC:0.481/0.203/0.316,FIN:0.218/0/0.782")
YIELD = _pairs("SPE_ROW_FA_YIELDS", "DIRECT:0.04519/0.03333,PORT:0.0363,OTHER:0.0343")
if ALLOC and (set(WEIGHT) - set(HOLDERS) or set(MIX) != set(HOLDERS) or abs(sum(WEIGHT.values()) - 1.) > 1e-9
              or any(abs(sum(m) - 1.) > 1e-9 for m in MIX.values())):
    raise ValueError("SPE_ROW_FA shares or mix invalid")
NET = os.getenv("SPE_ROW_FA_NET", "ON")
NONDIRECT = {k: m[1]*YIELD["PORT"][0] + m[2]*YIELD["OTHER"][0] for k, m in MIX.items()}
CASH_RATE = {k: MIX[k][0]*YIELD["DIRECT"][0] + NONDIRECT[k] for k in HOLDERS}
REINVEST_RATE = {k: MIX[k][0]*YIELD["DIRECT"][1] for k in HOLDERS}
# external property income that the base model already scales with nominal GDP
# D series (default OFF): who finds the yen for ROW's identified export claims.  Neither creates money: every purchase is
# paid from the buyer's own opening deposit above its floor.
# SPE_ROW_FA_HH=DEMAND   the household's own foreign-asset demand of the previous accepted year (HH_Asset_Annual foreign_demand,
#                        computed by the household asset rule but never executed) is used as its bid when above its quota.
# SPE_ROW_FA_REALLOC=ON  quota that a holder cannot fill for lack of free cash is taken up by holders with spare free cash;
#                        the total limit is unchanged.
HH_DEMAND = os.getenv("SPE_ROW_FA_HH", "")
REALLOC = os.getenv("SPE_ROW_FA_REALLOC", "")
# SPE_ROW_FA_HH_CAP=<share>  with DEMAND, the household purchase wish is bounded by this share of prior-year nominal GDP
#                            (observed household outward securities investment); 0 or unset = no bound.
HH_CAP = float(os.getenv("SPE_ROW_FA_HH_CAP", "0") or 0.)
# Common-settlement series (default OFF) SPE_ROW_FA_HH=WITHIN: the same previous-year demand is bid inside the EXISTING total
# limit.  What the household bids above its quota reduces the other buyers' bids pro rata, so the limit is never raised.
# SPE_ROW_FA_HH_PASS=<share> (sensitivity): only this share of the household's extra bid is used to settle export claims.
HH_PASS = float(os.getenv("SPE_ROW_FA_HH_PASS", "1") or 1.)
if not 0. <= HH_PASS <= 1. or (HH_PASS != 1. and HH_DEMAND != "WITHIN"):
    raise ValueError("SPE_ROW_FA_HH_PASS needs SPE_ROW_FA_HH=WITHIN and a share in [0,1]")
if HH_DEMAND not in ("", "DEMAND", "WITHIN") or REALLOC not in ("", "ON"):
    raise ValueError("SPE_ROW_FA_HH takes DEMAND or WITHIN, SPE_ROW_FA_REALLOC takes ON")
if not 0. <= HH_CAP <= 1. or (HH_CAP and (not HH_DEMAND or not FA.startswith("GDP:"))):
    raise ValueError("SPE_ROW_FA_HH_CAP needs SPE_ROW_FA_HH=DEMAND, SPE_ROW_FA=GDP:<share> and a share in [0,1]")
if (HH_DEMAND or REALLOC) and not ALLOC:
    raise ValueError("SPE_ROW_FA_HH / SPE_ROW_FA_REALLOC need SPE_ROW_FA_ALLOC=SECTOR")
# Research only (default OFF) SPE_RESEARCH_ROW_FA=CA: the limit on residents' net acquisition of ROW securities is not lower
# than the previous accepted year's current-account surplus on the accrual ledger.  Who buys, how much of the household wish
# is used, and the opening-cash constraint are unchanged; nobody is forced to buy and no money is created.
RESEARCH_FA = os.getenv("SPE_RESEARCH_ROW_FA", "")
if RESEARCH_FA not in ("", "CA", "ORDERS", "CASH_BIDS") or (RESEARCH_FA and not FA):
    raise ValueError("research ROW bids require FA funding mode")
CASH_BID_SHARE = float(os.getenv("SPE_RESEARCH_ROW_CASH_BID_SHARE", ".02"))
if not 0. <= CASH_BID_SHARE <= 1.:
    raise ValueError("ROW cash bid share outside [0,1]")
LEGACY_ITEMS = ("property_income_external_portfolio_equity", "property_income_external_other_investment",
                "property_income_external_definition_unidentified")
TOL = 1e-8
CURRENCY = "JPY"


@dataclass(frozen=True)
class Bond:
    origin: int
    holder: str
    face: float
    arrears: float = 0.
    rate: float = RATE
    currency: str = CURRENCY
    tenor: int = MATURITY

    @property
    def maturity(self):
        return self.origin + self.tenor


@dataclass(frozen=True)
class Order:
    mode: str
    request: float
    bid: float
    agreement: float
    reserve: float
    reason: str
    reserves: tuple = ()
    netting: tuple = ()
    legacy: float = 0.
    free: tuple = ()
    within: tuple = None


def legacy_income(claims):
    return fsum(v for payer, _, item, v in claims if payer == "ROW" and item in LEGACY_ITEMS)


def netting_of(bonds, delta):
    """Income of new holdings already inside the GDP-linked base flow is not paid twice."""
    part = [0. if b.currency == "FX" else b.face * NONDIRECT[b.holder] for b in bonds]
    total = fsum(part)
    amount = min(total, max(0., delta)) if NET == "ON" else 0.
    return tuple(amount * p / total if total else 0. for p in part)


def available_claims(state, before):
    assigned = {}
    for leg in state.get("external_assignments", ()):
        if leg["item"] == "exports":
            y = leg["origin"]
            assigned[y] = assigned.get(y, 0.) + leg["balance"]
    result = []
    for claim in sorted(state["arrears"], key=lambda c: c["year"]):
        y = claim["year"]
        if y >= before or (claim["payer"], claim["payee"], claim["item"]) != ("ROW", "NFC", "exports"):
            continue
        blocked = min(claim["out"], assigned.get(y, 0.))
        assigned[y] = assigned.get(y, 0.) - blocked
        result.append((claim, claim["out"] - blocked))
    if any(x > TOL for y, x in assigned.items() if y < before):
        raise ValueError("assigned export claims exceed bilateral arrears")
    return result


def prepare(year, opening, settlement_open, financing, floor, nfc_floor=0., legacy=0.):
    mode = os.getenv("SPE_ROW_FUNDING", "")
    if mode not in ("", "CASH", "IN_KIND", "NO_AGREEMENT", "BANK_UNIDENTIFIED"):
        raise ValueError("unknown ROW funding mode")
    if FA and mode != "CASH":
        raise ValueError("SPE_ROW_FA needs the CASH funding route")
    if not mode or year < START:
        return settlement_open, None
    if FA:
        kind, share = FA.split(":")
        share = float(share)
        if not isfinite(share) or not 0. <= share <= 1.:
            raise ValueError("SPE_ROW_FA share out of range")
        base = opening.get("row_fa_base_" + kind, FA_FIRST[kind])
        limit = share * max(0., base)
        if RESEARCH_FA == "CA":
            limit = max(limit, opening.get("row_ca_prior", 0.))
    else:
        limit = float(os.getenv("SPE_ROW_FUNDING_WISH", "15"))
        if not isfinite(limit) or limit not in (5., 15., 30.):
            raise ValueError("ROW artificial bid must be 5, 15 or 30")
    info = InfoSet()
    info.put("identified_opening_need", fsum(v for _, v in available_claims(opening, year)), "OPENING")
    info.put("buyer_opening_deposit", opening["dep"]["HH"], "OPENING")
    cash = info.read("buyer_opening_deposit", "OPENING")
    # Give existing fixed debits and the model floor first claim on opening deposits.
    # Positive current financing is never an eligible source for the reservation.
    free = max(0., cash + min(0., financing["HH"]) - max(0., floor))
    need = info.read("identified_opening_need", "OPENING")
    if ALLOC:
        # Each holder is bounded by its own opening cash above its floor; nobody is forced to buy.
        free_by = {"HH": free,
                   "NFC": max(0., opening["dep"]["NFC"] + min(0., financing["NFC"]) - max(0., nfc_floor)),
                   "FIN": max(0., opening["dep"]["FIN"])}
        bids = {k: min(WEIGHT.get(k, 0.) * limit, free_by[k]) for k in HOLDERS}
        within = None
        if RESEARCH_FA == "CASH_BIDS":
            wish = max(0., opening.get("hh_foreign_demand_prior", 0.))
            bids = {k: free_by[k] * CASH_BID_SHARE for k in HOLDERS}
            bids["HH"] = min(wish, free_by["HH"])
            limit = fsum(bids.values())
            within = (("hh_demand_prior", wish), ("fa_limit", limit),
                      ("hh_bid", bids["HH"]), ("nfc_bid", bids["NFC"]), ("fin_bid", bids["FIN"]))
        elif RESEARCH_FA == "ORDERS":
            if HH_DEMAND != "WITHIN":
                raise ValueError("ORDERS requires separately observed household intent")
            quota = dict(bids)
            wish = max(0., opening.get("hh_foreign_demand_prior", 0.))
            # Retain the calibrated institutional bid as an order proxy. The additional
            # household order competes for actual settlement cash, not a GDP quota.
            bids["HH"] += HH_PASS * max(0., min(wish, free_by["HH"]) - bids["HH"])
            limit = fsum(bids.values())
            within = (("hh_demand_prior", wish), ("fa_limit", limit),
                      ("hh_quota_bid", quota["HH"]), ("hh_bid", bids["HH"]),
                      ("nfc_quota_bid", quota["NFC"]), ("nfc_bid", bids["NFC"]),
                      ("fin_quota_bid", quota["FIN"]), ("fin_bid", bids["FIN"]))
        elif HH_DEMAND == "WITHIN":
            quota = dict(bids)
            wish = max(0., opening.get("hh_foreign_demand_prior", 0.))
            want = max(bids["HH"], min(wish, free_by["HH"], limit))
            own = bids["HH"] + HH_PASS * (want - bids["HH"])
            others = bids["NFC"] + bids["FIN"]
            allowed = max(0., limit - own)
            scale = allowed / others if others > allowed else 1.
            bids = {"HH": own, "NFC": bids["NFC"] * scale, "FIN": bids["FIN"] * scale}
            within = (("hh_demand_prior", wish), ("fa_limit", limit), ("hh_quota_bid", quota["HH"]), ("hh_bid", own),
                      ("nfc_quota_bid", quota["NFC"]), ("nfc_bid", bids["NFC"]),
                      ("fin_quota_bid", quota["FIN"]), ("fin_bid", bids["FIN"]))
        if HH_DEMAND == "DEMAND":
            wish = max(0., opening.get("hh_foreign_demand_prior", 0.))
            if HH_CAP:
                wish = min(wish, HH_CAP * max(0., base))
            own = max(bids["HH"], min(wish, free_by["HH"]))
            limit += own - bids["HH"]
            bids["HH"] = own
        if REALLOC:
            spare = {k: max(0., free_by[k] - bids[k]) for k in HOLDERS}
            short = max(0., min(need, limit) - fsum(bids.values()))
            total_spare = fsum(spare.values())
            if short > 0. and total_spare > 0.:
                part = min(1., short / total_spare)
                bids = {k: bids[k] + spare[k] * part for k in HOLDERS}
        free = fsum(bids.values())
    request = form_request({}, need, limit if FA else 30., RATE, CURRENCY, MATURITY)
    holder_resource = need if mode == "IN_KIND" else free
    bid = None if mode == "BANK_UNIDENTIFIED" else form_bid(
        holder_resource, limit, .04 if mode == "NO_AGREEMENT" else (min(.02, RATE) if FA else .02), CURRENCY, MATURITY)
    agreement, reason = match(request, bid)
    if os.getenv("SPE_ROW_CAPACITY") == "ON":
        from rowcap import issue
        agreement = issue(agreement,request["qty"],holder_resource)
    reserve = agreement if mode == "CASH" else 0.
    if ALLOC:
        reserves = tuple((k, reserve * bids[k] / free) for k in HOLDERS if free and bids[k] > 0.)
        reserve = fsum(v for _, v in reserves)
        deposits = dict(settlement_open["dep"])
        for k, v in reserves:
            deposits[k] -= v
        bonds = opening.get("row_funding_bonds", ())
        delta = legacy - opening.get("row_fa_legacy_base", legacy)
        return dict(settlement_open, dep=deposits), Order(
            mode, request["qty"], 0. if bid is None else bid["qty"], agreement, reserve, reason,
            reserves, netting_of(bonds, delta), legacy, tuple((k, free_by[k]) for k in HOLDERS), within)
    if reserve:
        deposits = dict(settlement_open["dep"])
        deposits["HH"] -= reserve
        settlement_open = dict(settlement_open, dep=deposits)
    return settlement_open, Order(mode, request["qty"], 0. if bid is None else bid["qty"],
                                  agreement, reserve, reason)


def service_legs(year, bonds, netting=()):
    """Coupon incl. arrears, then maturity principal, then FCE's old invoices."""
    result = {}
    for kind in ("coupon", "principal"):
        for i, bond in enumerate(bonds):
            due = (bond.arrears + coupon_due(bond.face, bond.rate) - (netting[i] if netting else 0.) if kind == "coupon"
                   else bond.face if year >= bond.maturity else 0.)
            if due > 0.:
                result[f"__ROW_OLD:BOND:{kind}:{i}"] = (i, bond.holder, kind, due)
    return result


def finish(year, order, opening, closing, result, financing):
    bonds = opening.get("row_funding_bonds", ())
    paid = result.get("row_bond_service", {})
    legs = service_legs(year, bonds, order.netting)
    if set(paid) - legs.keys():
        raise ValueError("unrecognized ROW service entry")
    before = fsum(closing["dep"].values())
    cohort_rows, successor = [], []
    for i, bond in enumerate(bonds):
        netted = order.netting[i] if order.netting else 0.
        accrued = coupon_due(bond.face, bond.rate) - netted
        reinvested = bond.face * REINVEST_RATE[bond.holder] if ALLOC and bond.currency != "FX" else 0.
        interest = paid.get(f"__ROW_OLD:BOND:coupon:{i}", 0.)
        principal = paid.get(f"__ROW_OLD:BOND:principal:{i}", 0.)
        due = bond.face if year >= bond.maturity else 0.
        residual_interest = bond.arrears + accrued - interest
        face = bond.face - principal
        if min(residual_interest, face, interest, principal) < -TOL or principal > due + TOL:
            raise ValueError("ROW service outside contract")
        newer = replace(bond, face=max(0., face) + reinvested, arrears=max(0., residual_interest))
        if newer.face or newer.arrears:
            successor.append(newer)
        financing["ROW"] -= interest + principal
        financing[bond.holder] = financing.get(bond.holder, 0.) + interest + principal
        cohort_rows.append(dict(year=year,origin=bond.origin,holder=bond.holder,currency=bond.currency,
                                maturity=bond.maturity,opening=bond.face,issue=0.,coupon_accrued=accrued,
                                coupon_arrears_open=bond.arrears,coupon_paid=interest,
                                coupon_arrears_close=newer.arrears,principal_due=due,principal_paid=principal,
                                principal_overdue=newer.face if due else 0.,closing=newer.face,valuation=0.))
        if ALLOC:
            cohort_rows[-1].update(netted=netted, reinvested=reinvested)

    held = "HH" if order.mode == "CASH" else "NFC"
    transformed, issues = [], []
    if ALLOC:
        # Same export-claim settlement as below, split over the holders by their reservations.
        deps = closing["dep"]
        books = Books()
        # M24ai SPE_ROW_FIN_BUY=AVAILABLE (default OFF).  FIN is the payment issuer of the settlement, so this year's
        # payments are not limited by its cash, while its bond bid was fixed at the opening.  With the switch, FIN buys
        # only what is left after the year's own payments (the same "fixed debits first" order HH and NFC already have).
        fin_mode = os.getenv("SPE_ROW_FIN_BUY", "")
        if fin_mode not in ("", "AVAILABLE"):
            raise ValueError("SPE_ROW_FIN_BUY must be AVAILABLE or unset")
        returned = dict(order.reserves)
        usable = dict(returned)
        if fin_mode and "FIN" in usable:
            usable["FIN"] = min(usable["FIN"], max(0., deps["FIN"] + usable["FIN"]))
            if not usable["FIN"]:
                del usable["FIN"]
        for k, v in order.reserves:
            deps[k] += v
            before += v
            books.open(k, "A", "deposit_JPY", usable.get(k, 0.))
        total = fsum(usable.values()) if fin_mode else order.reserve
        weight = {k: v / total for k, v in usable.items()} if total else {}
        bought = {k: 0. for k in weight}
        remaining = order.agreement - (order.reserve - total) if total != order.reserve else order.agreement
        if fin_mode:
            result["row_fin_withheld"] = returned.get("FIN", 0.) - usable.get("FIN", 0.)
        for claim, eligible in available_claims(closing, year):
            quantity = min(remaining, eligible)
            if not quantity or not weight:
                continue
            vintage = claim["year"]
            key = f"export:{vintage}:{len(transformed)}"
            books.open("NFC", "A", key, eligible)
            books.open("ROW", "L", key, eligible)
            for k, w in weight.items():
                part = quantity * w
                issue_bond(books, f"{key}:{k}:issue", "ROW", k, part)
                settle_claim(books, f"{key}:{k}:settle", "ROW", "NFC", key, part)
                bought[k] += part
                issues.append((k, vintage, part))
            claim["out"] -= quantity
            transformed.append((vintage, quantity))
            remaining -= quantity
        executed = fsum(v for _, v in transformed)
        cash = executed
        if cash > order.reserve + TOL or abs(books.bal("ROW","L","bond_JPY")
                - fsum(books.bal(k,"A","bond_JPY") for k in weight)) > TOL:
            raise ValueError("unfunded purchase or unmatched bond")
        for k, amount in bought.items():
            deps[k] -= amount
            deps["NFC"] += amount
            financing[k] = financing.get(k, 0.) - amount
            financing["NFC"] += amount
            if deps[k] < -TOL:
                # M24aj SPE_ROW_CHECK=ACCEPTED (default OFF): a trial iterate may break the constraint; only the accepted
                # fixed point is judged (AgentYear).  Without the switch every iterate stops the run, as before.
                if os.getenv("SPE_ROW_CHECK", "") != "ACCEPTED":
                    raise ValueError(("ROW acquisition made a holder deposit negative", k, deps[k]))
                result["row_negative_holder"] = (k, deps[k])
        if abs(fsum(deps.values()) - before) > TOL:
            raise ValueError("ROW transaction violated deposit conservation")
        for k, amount in bought.items():
            if amount:
                new = Bond(year, k, amount, rate=CASH_RATE[k])
                successor.append(new)
                cohort_rows.append(dict(year=year,origin=year,holder=k,currency=CURRENCY,
                                        maturity=new.maturity,opening=0.,issue=amount,coupon_accrued=0.,
                                        coupon_arrears_open=0.,coupon_paid=0.,coupon_arrears_close=0.,
                                        principal_due=0.,principal_paid=0.,principal_overdue=0.,
                                        closing=amount,valuation=0.,netted=0.,reinvested=0.))
        import Research_Recovery as RR
        if RR.FX or RR.FX_INCOME:
            stock = fsum(b.face for b in successor if b.currency == "FX")
            done, wanted_fx, cap_fx = RR.convert(year, opening, closing, stock)
            for payee, item, vintage, amount in done:   # bank buys the currency: new deposit, no one else pays
                deps[payee] += amount
                financing[payee] = financing.get(payee, 0.) + amount
            bought_fx = fsum(v for *_, v in done)
            if bought_fx:
                import Research_Closure as RC
                contract = Bond(year, "FIN", bought_fx, rate=RC.FX_ASSET_RATE, currency="FX")
                if RC.FX_ASSET_TENOR:
                    contract = replace(contract, tenor=RC.FX_ASSET_TENOR)
                successor.append(contract)
                cohort_rows.append(dict(year=year,origin=year,holder="FIN",currency="FX",
                                        maturity=contract.maturity,opening=0.,issue=bought_fx,coupon_accrued=0.,
                                        coupon_arrears_open=0.,coupon_paid=0.,coupon_arrears_close=0.,
                                        principal_due=0.,principal_paid=0.,principal_overdue=0.,
                                        closing=bought_fx,valuation=0.,netted=0.,reinvested=0.))
            import Research_Closure as RC
            sold_fx, imports_paid = (RC.import_settlement(result, deps, financing, successor, cohort_rows,
                                                          opening.get("research_row_fx_cash", RR.FX_BUDGET))
                                     if RC.IMPORT_FX and RR.FX_BUDGET is not None else (0., 0.))
            if RR.FX_BUDGET is not None:
                fx_open = opening.get("research_row_fx_cash", RR.FX_BUDGET)
                fx_close = fx_open - bought_fx + sold_fx
                if fx_close < -TOL:
                    raise ValueError(("ROW foreign settlement above liquid stock", fx_open, bought_fx))
                closing["research_row_fx_cash"] = max(0., fx_close)
                result["fx_foreign_cash"] = dict(row_fx_cash_open=fx_open,
                    row_fx_cash_paid=bought_fx, row_fx_cash_close=closing["research_row_fx_cash"],
                    row_fx_import_received=sold_fx, row_fx_imports_paid=imports_paid,
                    row_fx_cash_gap=fx_open-bought_fx+sold_fx-closing["research_row_fx_cash"])
            result["fx_converted"] = done
            result["fx_report"] = dict(fx_wanted=wanted_fx, fx_capacity=cap_fx, fx_converted=bought_fx,
                                       fx_face=fsum(b.face for b in successor if b.currency == "FX"),
                                       fx_converted_exports=fsum(v for _, i, _, v in done if i == "exports"))
    else:
        # Current-year cash is never used to fund the purchase. The unused opening
        # reservation is returned after existing clearing/asset choices have run.
        deps = closing["dep"]
        deps["HH"] += order.reserve
        before += order.reserve
        books = Books()
        books.open("HH", "A", "deposit_JPY", order.reserve)
        remaining = order.agreement
        for claim, eligible in available_claims(closing, year):
            quantity = min(remaining, eligible)
            if not quantity:
                continue
            vintage = claim["year"]
            key = f"export:{vintage}:{len(transformed)}"
            books.open("NFC", "A", key, eligible)
            books.open("ROW", "L", key, eligible)
            if order.mode == "CASH":
                issue_bond(books, key+":issue", "ROW", held, quantity)
                settle_claim(books, key+":settle", "ROW", "NFC", key, quantity)
            else:
                exchange_in_kind(books, key+":exchange", "NFC", "ROW", key, quantity)
            claim["out"] -= quantity
            transformed.append((vintage, quantity))
            remaining -= quantity
        executed = fsum(v for _, v in transformed)
        cash = executed if order.mode == "CASH" else 0.
        if cash > order.reserve + TOL or books.bal("ROW","L","bond_JPY") != books.bal(held,"A","bond_JPY"):
            raise ValueError("unfunded purchase or unmatched bond")
        deps["HH"] -= cash
        deps["NFC"] += cash
        financing["HH"] -= cash
        financing["NFC"] += cash
        if deps["HH"] < -TOL or abs(fsum(deps.values()) - before) > TOL:
            raise ValueError("ROW transaction violated deposit conservation")
        if executed:
            new = Bond(year, held, executed)
            successor.append(new)
            cohort_rows.append(dict(year=year,origin=year,holder=held,currency=CURRENCY,
                                    maturity=new.maturity,opening=0.,issue=executed,coupon_accrued=0.,
                                    coupon_arrears_open=0.,coupon_paid=0.,coupon_arrears_close=0.,
                                    principal_due=0.,principal_paid=0.,principal_overdue=0.,
                                    closing=executed,valuation=0.))
    closing["row_funding_bonds"] = tuple(successor)
    closing["arrears"] = [x for x in closing["arrears"] if x["out"] > 1e-12]
    for sector in ("HH", "NFC", "FIN", "ROW") if ALLOC else ("HH", "NFC", "ROW"):
        result["annual"]["dep_" + sector] = deps[sector]
    result["row_funding_extinguished"] = transformed
    result["row_funding_cohorts"] = cohort_rows
    result["row_funding"] = dict(year=year,mode=order.mode,request=order.request,bid=order.bid,
        agreement=order.agreement,opening_reservation=order.reserve,refund=order.reserve-cash,
        issue=executed,hh_cash_debit=cash,row_cash_receipt=cash,nfc_cash_credit=cash,
        in_kind=executed-cash,match_status=order.reason,holder=held if executed else "",
        coupon_paid=fsum(c["coupon_paid"] for c in cohort_rows),
        principal_paid=fsum(c["principal_paid"] for c in cohort_rows),
        principal_overdue=fsum(c["principal_overdue"] for c in cohort_rows),
        coupon_overdue=fsum(c["coupon_arrears_close"] for c in cohort_rows),
        hh_coupon=fsum(c["coupon_paid"] for c in cohort_rows if c["holder"]=="HH"),
        nfc_coupon=fsum(c["coupon_paid"] for c in cohort_rows if c["holder"]=="NFC"),
        hh_bond_face=fsum(c.face for c in successor if c.holder=="HH"),
        nfc_bond_face=fsum(c.face for c in successor if c.holder=="NFC"),
        row_bond_face=fsum(c.face for c in successor),valuation=0.)
    result["row_funding"].update(result.get("fx_report", {}))
    result["row_funding"].update(result.get("fx_foreign_cash", {}))
    if ALLOC:
        own = dict(order.reserves)
        got = {k: fsum(v for h, _, v in issues if h == k) for k in HOLDERS}
        free_by = dict(order.free)
        result["row_funding_issues"] = issues
        result["row_funding"].update(
            refund=own.get("HH", 0.) - got["HH"], hh_cash_debit=got["HH"], nfc_cash_credit=executed - got["NFC"],
            holder="SECTOR" if executed else "",
            hh_issue=got["HH"], nfc_issue=got["NFC"], fin_issue=got["FIN"],
            hh_free=free_by.get("HH", 0.), nfc_free=free_by.get("NFC", 0.), fin_free=free_by.get("FIN", 0.),
            fin_coupon=fsum(c["coupon_paid"] for c in cohort_rows if c["holder"]=="FIN"),
            fin_bond_face=fsum(c.face for c in successor if c.holder=="FIN"),
            netted=fsum(order.netting), reinvested=fsum(c.get("reinvested", 0.) for c in cohort_rows),
            legacy_income=order.legacy,
            legacy_base=opening.get("row_fa_legacy_base", order.legacy))
        if order.within:
            result["row_funding"].update(dict(order.within))
        closing["row_fa_legacy_base"] = opening.get("row_fa_legacy_base", order.legacy)


def fa_bases(closing, result, nominal):
    """M24ac: predetermined bases for next year's acquisition limit (only called when SPE_ROW_FA is set)."""
    net = 0.
    for line in result["ledger"]:
        _, payer, payee, item, _, cash = line
        if item.startswith("property") and "ROW" in (payer, payee):
            net += cash if payer == "ROW" else -cash
    for _, payer, payee, item, _, cash in result["repayments"]:
        if item.startswith("property") and "ROW" in (payer, payee):
            net += cash if payer == "ROW" else -cash
    if RESEARCH_FA == "CA":
        surplus = sum(line[4] if line[1] == "ROW" else -line[4] for line in result["ledger"] if "ROW" in (line[1], line[2]))
        surplus += fsum(c["coupon_accrued"] for c in result.get("row_funding_cohorts", ()))
        closing["row_ca_prior"] = max(0., surplus)
    closing["row_fa_base_GDP"] = nominal
    closing["row_fa_base_INCOME"] = max(0., net)
