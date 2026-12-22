"""Common corporate funding waterfall. All flows are model JPY trillion."""
from math import isfinite
from contract import usable_opening_deposit


def plan(*, opening, restricted, floor, commitments, operating_cash, maintenance,
         expansion, legacy_room, approval):
    inputs = (opening, restricted, floor, commitments, operating_cash, maintenance,
              expansion, legacy_room, approval)
    if not all(isfinite(x) for x in inputs):
        raise ValueError("nonfinite corporate funding input")
    if min(opening, restricted, floor, commitments, maintenance, expansion, legacy_room, approval) < 0:
        raise ValueError("negative corporate funding input")
    free = usable_opening_deposit(opening, restricted, floor)
    residual = free + operating_cash - commitments
    own_cash = max(0., residual)
    planned = maintenance + expansion
    request = max(0., planned - own_cash - legacy_room)
    budget = own_cash + legacy_room + min(approval, request)
    return dict(opening=opening,restricted=restricted,operating_floor=floor,
                opening_discretionary=free,contract_commitments=commitments,
                operating_cash=operating_cash,unfunded_prior_uses=max(0.,-residual),
                investment_self_funds=own_cash,maintenance_demand=maintenance,
                expansion_demand=expansion,legacy_room=legacy_room,credit_request=request,
                credit_approval=approval,investment_budget=budget)
