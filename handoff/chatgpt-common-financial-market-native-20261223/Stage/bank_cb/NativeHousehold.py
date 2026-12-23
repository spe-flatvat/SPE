"""Household trial adapters. All amounts are nominal JPY trillion."""
import json
from pathlib import Path

from household import (asset_score, bond_purchase, bond_sale, cash_income,
                       consume_with_withdrawal, funds_split, permanent_income, prefer_bond)

P = json.loads(Path(__file__).with_name("Household_Parameters.json").read_text())


def consumption(st, current, old_cash, cash_deposits, commitments, apc, holdings):
    history = [cash_income({"business_cash": current}), *st.get("hh_cash_history", [])]
    st["hh_cash_history"] = history[:len(P["weights_recent_first"])]
    income = permanent_income(history, P["weights_recent_first"])
    target = apc * max(0., income)
    split = funds_split(cash_deposits, target, P["living_months"], P["precaution_factor"])
    sale = bond_sale(target, holdings, P["unidentified_sale_buyer_cash"], 1.)
    pools = [("investable", split["investable"]), ("bond", sale["executed"]),
             ("precaution", split["precaution"]), ("living", split["living"])]
    net_cash = current + old_cash
    resources = consume_with_withdrawal(target, max(0., net_cash), pools,
                                        commitments + max(0., -net_cash))
    available = max(0., cash_deposits + net_cash - commitments)
    trace = dict(HH_native_cash_current=current, HH_native_cash_old=old_cash,
                 HH_native_permanent=income, HH_native_target=target,
                 HH_native_living=split["living"], HH_native_precaution=split["precaution"],
                 HH_native_investable=split["investable"], HH_native_unmet=resources["unmet"],
                 HH_native_prior_commitments=commitments, HH_native_short_commitments=resources["debt_unpaid"],
                 HH_native_sale_reason=sale["reason"],
                 **{f"HH_native_draw_{k}":resources["draws"].get(k,0.) for k,_ in pools})
    return target, resources["financed"], available, trace


def primary(deposits, target, holdings, supply, cash, sale_room=0.):
    split = funds_split(deposits, target, P["living_months"], P["precaution_factor"])
    dep_score = asset_score(P["deposit_model_rate"], 0., 0., 0.)
    bond_score = asset_score(P["bond_model_coupon"], 0., 0., P["diagnostic_bond_liquidity_cost"],
                             P["diagnostic_bond_maturity_cost"])
    spread = bond_score - dep_score - P["diagnostic_return_hurdle"]
    weight = min(1., max(0., spread / P["score_spread_full_weight"]))
    wish = max(0., weight * (split["investable"] + holdings) - holdings) if prefer_bond(
        dep_score,bond_score,P["diagnostic_return_hurdle"]) else 0.
    cap = bond_purchase(wish, supply, cash, split["investable"])
    return dict(cap, deposit_score=dep_score, bond_score=bond_score, weight=weight,
                holding_open=holdings, reserve=split["living"]+split["precaution"],
                investable=split["investable"], sale_room=sale_room)


def current_cash(ledger):
    """Settled current operating receipts less operating payments; exclude consumption and capex."""
    purchases = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")
    return sum((int(payee == "HH") - int(payer == "HH")) * paid
               for _,payer,payee,item,_,paid in ledger if not item.startswith(purchases))
