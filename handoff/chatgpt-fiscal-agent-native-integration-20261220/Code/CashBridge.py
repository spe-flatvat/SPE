"""Map a native accrual trial to the independent Claude cash ledger."""
from collections import defaultdict
from pathlib import Path
import os
import sys

import pandas as pd

ROOT = Path(os.environ["SPE_FCE_ROOT"])
sys.path.append(str(ROOT / "Code"))
from fce import FUN
from fce_api import settle_year
from inputs import unid_ident_factory

SHARES = pd.read_csv(ROOT / "Data/SS_Scheme_Allocation_Shares.csv", index_col=0)
OPTIONS = dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True,
               unid_ident=True, ss_scheme=True, repay=True, ss_reserve_draw=False)


def split(deposits):
    ss = deposits.pop("SS", 0.0)
    deposits.update({name: ss * SHARES.loc[key, "contrib_share"] for key, name in FUN.items()})
    return deposits


def cash_trial(ledger, opening, nominal):
    year = ledger.year
    claims = [(p, q, item, value) for y, p, q, item, value in ledger.flows
              if y == year and p != q]
    net = defaultdict(float)
    for payer, payee, _, amount in claims:
        net[payer] -= amount
        net[payee] += amount
    financing = split({s: ledger.A[s]["DEP"] - ledger._open[(s, "DEP")][0] - net[s]
                       for s in ledger.A if s != "FIN"})
    if opening is None:
        opening = dict(dep=split({s: ledger._open[(s, "DEP")][0] for s in ledger.A
                                  if s != "FIN"}), arrears=[], ext=0.0, reserve={})
    closing, result = settle_year(
        opening, year, claims, financing, OPTIONS, SHARES,
        ("imputed_contribution_unclassified_payer",),
        unid_ident_factory({year: nominal}, 642.4147, 10.1608, .5126 + .2332))
    # Orders and financing transactions are excluded from the operating-income
    # correction. Repayments move cash without creating new income or output.
    gap = defaultdict(float)
    for _, payer, payee, item, accrued, paid in result["ledger"]:
        if item.startswith(("capex_purchase", "consumption_incl_vat")):
            continue
        gap[payer] += accrued - paid
        gap[payee] -= accrued - paid
    for _, payer, payee, _, _, amount in result["repayments"]:
        gap[payer] -= amount
        gap[payee] += amount
    return closing, result, gap
