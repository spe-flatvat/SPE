"""Same-year claims and noncash provision bridge. Nominal trillion JPY."""
from collections import defaultdict
import json
from pathlib import Path

from credit_loss import roll, valuation, provision_effect

RECOVERY = json.loads(Path(__file__).with_name("Loss_Config.json").read_text())["recovery"]
TOL = 1e-8


def claim_class(debtor, asset_kind):
    if asset_kind == "assigned":
        return "EXTERNAL_CLAIM"
    if asset_kind == "loan":
        return "PRIVATE_LOAN"
    if debtor in ("GOV", "ROW", "NFC", "FIN", "BOJ"):
        return debtor + "_PAYABLE"
    if debtor.startswith("SS"):
        return "SS_PAYABLE"
    return "TRADE_PROPERTY"


def claims_book(state):
    """Split the existing invoice face among its documented current holders."""
    raw = defaultdict(float)
    for row in state.get("arrears", []):
        raw[row["payer"], row["payee"], row["item"], row["year"], "invoice"] += row["out"]
    assigned = set()
    for row in state.get("external_assignments", []):
        key = ("ROW", row["owner"], row["item"], row["origin"], "assigned")
        if key in assigned:
            raise ValueError(("duplicate current holder record", key))
        assigned.add(key)
        raw[key] += row["balance"]
        source = ("ROW", "NFC", row["item"], row["origin"], "invoice")
        raw[source] -= row["balance"]
        if raw[source] < -TOL:
            raise ValueError(("assigned face exceeds invoice", source))
    return {key:value for key,value in raw.items() if value > 0.}


def finance_provision(closing):
    provision = 0.
    for (debtor, holder, _, _, asset_kind), face in claims_book(closing).items():
        if holder != "FIN":
            continue
        outcome = valuation(face, face, RECOVERY.get(claim_class(debtor, asset_kind)))
        if outcome["provision"] is not None:
            provision += outcome["provision"]
    return provision


def replacement_provision(equity, before, private_overdue, other_target):
    private = valuation(private_overdue, private_overdue, RECOVERY["PRIVATE_LOAN"])["provision"]
    total = private + other_target
    return provision_effect(equity, before, total), private, total


def claims_roll(year, opening, closing, result, mode):
    start = claims_book(opening)
    end = claims_book(closing)
    fresh, acquired, transferred, paid = (defaultdict(float) for _ in range(4))
    for _,debtor,holder,item,_,unpaid in result["unpaid_lines"]:
        fresh[debtor,holder,item,year,"invoice"] += unpaid
    for row in result.get("external_acquisitions", []):
        origin, debtor, seller, item = row["claim"].split(":",3)
        acquired[debtor,row["owner"],item,int(origin),"assigned"] += row["acquired"]
        transferred[debtor,seller,item,int(origin),"invoice"] += row["acquired"]
    for vintage, amount in result.get("row_funding_extinguished", ()):
        transferred["ROW","NFC","exports",vintage,"invoice"] += amount
    for payee, item, vintage, amount in result.get("fx_converted", ()):
        transferred["ROW",payee,item,vintage,"invoice"] += amount
    routed = defaultdict(float)
    for debtor,holder,item,origin,amount in result.get("loss_assigned_recovery", []):
        paid[debtor,holder,item,origin,"assigned"] += amount
        routed[debtor,holder,origin] += amount
    observed = defaultdict(float)
    for _,debtor,holder,item,origin,amount in result["repayments"]:
        if item=="assigned_external_principal":
            observed[debtor,holder,origin] += amount
        else:
            paid[debtor,holder,item,origin,"invoice"] += amount
    if any(abs(observed[key]-routed[key]) > TOL for key in observed.keys()|routed.keys()):
        raise ValueError("Recovery was not routed to the current holder")
    rows=[]
    keys=start.keys()|end.keys()|fresh.keys()|acquired.keys()|transferred.keys()|paid.keys()
    for key in sorted(keys, key=str):
        debtor,holder,item,origin,kind=key
        opening_face, closing_face=start.get(key,0.),end.get(key,0.)
        expected = roll(opening_face,fresh[key],acquired[key],transferred[key],paid[key],0.)
        if abs(expected-closing_face)>TOL:
            raise ValueError((year,key,expected,closing_face))
        category = claim_class(debtor,kind)
        assessment = valuation(closing_face,closing_face,RECOVERY.get(category) if mode=="D2" else None)
        rows.append((year,debtor,holder,item,origin,"UNKNOWN",kind,category,opening_face,fresh[key],
                     acquired[key],transferred[key],paid[key],0.,closing_face,closing_face,
                     assessment["status"],assessment["recoverable"],assessment["provision"],
                     assessment["book_net"],0.,expected-closing_face))
    return rows


def bond_postings(ledger):
    """Record the FIN counterpart and issuer liability flow from known postings."""
    financial = "FIN", "BOND"
    issuers = sum(ledger._flow[sector,"BOND_L"] for sector in ledger.L)
    holders = sum(ledger._flow[sector,"BOND"] for sector in ledger.A if sector!="FIN")
    non_fin_valuation = sum(ledger._reval[sector,"BOND"] for sector in ledger.A if sector!="FIN")
    ledger._flow[financial] = issuers - holders
    ledger._reval[financial] = -non_fin_valuation
    for sector in ledger.L:
        if ledger._flow[sector,"BOND_L"]:
            ledger._flow[sector,"BOND"] = ledger._flow[sector,"BOND_L"]


def loan_roll(year, ledger, previous, current, outcome, mode):
    """Pair the native FIN loan asset with the borrower's principal by verified vintage."""
    rows=[]
    for borrower in ("HH","NFC"):
        label=borrower.lower()
        opening = {x["year"]:x for x in previous.get("cohorts_"+label,{}).get("cohorts",[])}
        closing = {x["year"]:x for x in current.get("cohorts_"+label,{}).get("cohorts",[])}
        cohort_open = cohort_close = 0.
        for origin in sorted(closing):
            prev=opening.get(origin,{"principal":0.,"paid":0.})
            nxt=closing[origin]
            old=prev["principal"]-prev["paid"]
            new=nxt["principal"]-nxt["paid"]
            draw=nxt["principal"]-prev["principal"]
            paid=nxt["paid"]-prev["paid"]
            due=max(0.,nxt["due_cum"]-nxt["paid"])
            cohort_open += old
            cohort_close += new
            assess=valuation(new,due,RECOVERY["PRIVATE_LOAN"] if mode=="D2" else None)
            residual=roll(old,draw,0.,0.,paid,0.)-new
            if abs(residual)>TOL:
                raise ValueError(("loan cohort roll",year,borrower,origin,residual))
            rows.append((year,borrower,"FIN","loan_principal",origin,origin+5,"loan","PRIVATE_LOAN",
                         old,draw,0.,0.,paid,0.,new,due,assess["status"],assess["recoverable"],
                         assess["provision"],assess["book_net"],0.,residual))
        legacy_open=ledger._open[borrower,"LOAN"][1]-cohort_open
        legacy_close=ledger.L[borrower]["LOAN"]-cohort_close
        acct=ledger.sector_acct[year,borrower]
        draw=acct.get("fin:loan_draw",0.)-outcome.get("approved_"+label,0.)
        paid=acct.get("fin:loan_repay",0.)-outcome.get("principal_"+label,0.)
        residual=roll(legacy_open,draw,0.,0.,paid,0.)-legacy_close
        if abs(residual)>TOL:
            raise ValueError(("legacy loan roll",year,borrower,residual,draw,paid))
        rows.append((year,borrower,"FIN","legacy_loan_principal","UNKNOWN","UNKNOWN","legacy_loan","PRIVATE_LOAN",
                     legacy_open,draw,0.,0.,paid,0.,legacy_close,None,"UNIDENTIFIED",None,None,legacy_close,0.,residual))
    return rows
