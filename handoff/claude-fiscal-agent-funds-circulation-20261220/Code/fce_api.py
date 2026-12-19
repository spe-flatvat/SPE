"""Pure functional interface for Business Work: settle_year(state, year, claims, financing, opts) -> (new_state, result).
state = {"dep": {sector: trn}, "arrears": [ {year,payer,payee,item,amount,out} ], "ext": float, "reserve": {scheme: trn}}"""
import copy, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from fce import Engine, Opts

def settle_year(state, year, claims, financing, opts=None, shares=None, noncash_items=(), unid_ident_fn=None):
    o = opts if isinstance(opts, Opts) else Opts(**(opts or {}))
    e = Engine({year: [tuple(c) for c in claims]}, {year: dict(financing)}, dict(state["dep"]), o, shares=shares,
               noncash_items=noncash_items, unid_ident_fn=unid_ident_fn, arrears0=copy.deepcopy(state["arrears"]), ext0=state.get("ext", 0.0))
    e.reserve = dict(state.get("reserve", {}))
    e.step(year)
    new = dict(dep=dict(e.dep), arrears=[l for l in e.arrears if l["out"] > 1e-12], ext=e.ext, reserve=dict(e.reserve))
    res = dict(annual=e.rows[-1], unpaid_lines=list(e.lines), repayments=list(e.repay_lines), memo_closure_residual=list(e.memo),
               noncash=list(e.noncash), reserve_drawn=list(e.reserve_draw), ledger=list(e.ledger), negative_funding=list(e.negdep))
    return new, res
