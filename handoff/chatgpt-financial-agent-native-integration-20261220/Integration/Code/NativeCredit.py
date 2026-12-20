"""Scoped FIN bridge. Reserves and equity are diagnostic state, not ledger money."""
import os

import pandas as pd

from Enterprise import SCHEMA
from fin_credit import Session, initial_state, step

MODES = ("FUND", "STANDARD", "CAPITAL", "LIQUIDITY")
BORROWERS = ("HH", "NFC")
CONTROL_COUNT = 7


def setup(agent, mode):
    if mode not in MODES:
        raise ValueError(mode)
    table = pd.read_csv(os.environ["SPE_FIN_BOJ"])
    def item(sector, code):
        rows = table[table.subsector.str.startswith(sector) & table["item"].str.startswith(code)]
        return float(rows.iloc[0].value_trn)
    ledger = agent.led
    deposits = ledger.L["FIN"]["DEP"]
    reserves = item("BOJ", "Ab/L") * deposits / item("BANK", "A/L")
    equity_ratio = item("FIN_ALL", "Ea/L") / item("FIN_ALL", "Z/A")
    liquidity_ratio = reserves / deposits
    params = dict(k_min=equity_ratio * (1 if mode == "CAPITAL" else .5),
                  liq_min=liquidity_ratio * (1 if mode == "LIQUIDITY" else .5),
                  existing_credit_frame_on=mode == "FUND", rate_hh=0., rate_nfc=0., rate_dep=0.)
    loans = ledger.A["FIN"]["LOAN"]
    bonds = ledger.A["FIN"]["BOND"]
    hh = ledger.L["HH"]["LOAN"]
    # Unallocated legacy loans enter the capital denominator separately.
    nfc = ledger.L["NFC"]["LOAN"]
    equity = equity_ratio * (loans + bonds + reserves)
    session = Session(params, initial_state(equity, reserves, deposits, hh, nfc, bonds))
    session.s["other_loans"] = loans - hh - nfc
    return session


def before(session):
    s = session.s
    dividend_guess = next(reversed(session.hist.values()))["dividend_limit"] if session.hist else 0.
    return [0., 0., 0., 0., s["inc_hh"], s["inc_nfc"], dividend_guess]


def values(controls):
    return dict(zip(("credit_approve_hh", "credit_approve_nfc", "credit_repay_hh",
                     "credit_repay_nfc", "credit_inc_hh", "credit_inc_nfc", "credit_dividend_limit"), controls))


def evaluate(session, trial, year):
    """Screen desired orders, then trial only credit actually drawn for delivery."""
    row, ledger = trial.rows[-1], trial.led
    base = session.s
    profits = {line[1]: dict(zip(SCHEMA.split(),line))
               for line in trial.cash_result["enterprise_profit"]}
    fin = profits["FIN"]
    nfc = profits["NFC"]
    cash = next(line for line in trial.cash_result["accounting_journal"] if line[1] == "FIN")
    cash_net = cash[4] + cash[5]
    dividend_cash = fin["explicit_dividend_paid"] + fin["explicit_dividend_old_paid"]
    other = sum(ledger.L[k]["LOAN"] for k in ledger.L if k not in BORROWERS)
    # Current balances strip the current incremental transactions, preserving
    # legacy credit and repayment once. The trial itself adds those flows.
    legacy_delta = {}
    for sector in BORROWERS:
        name = sector.lower()
        legacy_delta[name] = (ledger.L[sector]["LOAN"] - base["loans_"+name]
                              - row["credit_draw_"+name] + row["credit_paid_"+name])
    draws = sum(row["credit_draw_"+k.lower()] for k in BORROWERS)
    paid = sum(row["credit_paid_"+k.lower()] for k in BORROWERS)
    x = dict(d_loans_hh_exist=legacy_delta["hh"], d_loans_nfc_exist=legacy_delta["nfc"],
             d_bonds_exist=ledger.A["FIN"]["BOND"]-base["bonds"],
             d_deposits_exist=ledger.L["FIN"]["DEP"]-base["deposits"]-draws+paid,
             other_loans=other, cash_net_fin=cash_net,
             retention_fin=fin["retention_accrual"], div_declared_fin=fin["dividend_declared"],
             demand_hh=row["credit_request_hh"], demand_nfc=row["credit_request_nfc"],
             hh_income=max(0., row["HH_disposable"]),
             nfc_base=max(0., nfc["entrepreneurial_profit"] - nfc["tax_accrued"] + nfc["cfc"]),
             settled_dividends=dividend_cash,
             hh_funds=row["credit_funds_hh"], nfc_funds=row["credit_funds_nfc"])
    screen, _ = step(x, session.p, base)
    execution = dict(x, demand_hh=row["credit_draw_hh"], demand_nfc=row["credit_draw_nfc"])
    outcome = session.trial(year, execution)
    result = dict(year=year, **outcome)
    result.update(demand_hh=x["demand_hh"], demand_nfc=x["demand_nfc"],
                  approved_hh=screen["approved_hh"], approved_nfc=screen["approved_nfc"],
                  approved_total=screen["approved_total"], rejected=screen["rejected"],
                  binding=screen["binding"], executed_hh=outcome["approved_hh"],
                  executed_nfc=outcome["approved_nfc"], executed_total=outcome["approved_total"],
                  cash_net_before_reserve_memo=cash_net,
                  loans_open_hh=base["loans_hh"], loans_open_nfc=base["loans_nfc"],
                  deposits_open=base["deposits"], bonds_open=base["bonds"],
                  equity_open=base["equity"], reserves_open_proxy=base["reserves"],
                  legacy_loan_net_hh=x["d_loans_hh_exist"],
                  legacy_loan_net_nfc=x["d_loans_nfc_exist"],
                  legacy_deposit_net=x["d_deposits_exist"], bond_net=x["d_bonds_exist"])
    controls = [screen["approved_hh"], screen["approved_nfc"],
                outcome["principal_hh"], outcome["principal_nfc"],
                base["inc_hh"], base["inc_nfc"], outcome["dividend_limit"]]
    return result, controls
