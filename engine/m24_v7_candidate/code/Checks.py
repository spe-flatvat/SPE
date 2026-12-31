"""Collect accepted run tables and compare fixed prior research paths."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def read(run, table):
    return pd.read_csv(run / f"{table}.csv").set_index("year")


def collect(run):
    k = read(run, "Kernel_ON_Annual").loc[2027:]
    v = read(run, "Volume_Measure_Annual").reindex(k.index)
    c = read(run, "Credit_Annual").reindex(k.index)
    e = read(run, "External_Finance_Annual").reindex(k.index)
    unexecuted = k.get("STRUCT_gov_unexecuted", 0.0)
    desired_executable = k.desired_volume - (1 - k.capital_import_share) * unexecuted / k.defl
    annual = pd.DataFrame({
        "real_gdp": v.real_gdp_constant_price,
        "nominal_gdp": k.gdp_nominal,
        "consumption_real": k.HH_consumption / k.defl,
        "market_consumption_real": v.market_volume_constant_price,
        "household_income": k.HH_disposable,
        "capacity": k.capacity,
        "utilization_pct": 100 * k.real_volume / k.capacity,
        "desired_over_capacity": k.desired_real / k.capacity,
        "executable_demand_over_capacity": desired_executable / k.capacity,
        "firm_investment_real": k.capital_firm_real,
        "depreciation_real": k.depreciation_real,
        "operating_surplus": k.os_nfc + k.os_fin,
        "credit_execution": c.executed_nfc,
        "credit_approval": c.approved_nfc,
        "screening_reason": c.bank_nfc_screen_reason,
        "nfc_operating_cash": c.signed_operating_cash,
        "export_claim": e.closing_export_claim,
        "price_level": k.defl,
        "capital_price": k.capital_price,
        "capital_close": k.capital_close,
    })
    it = pd.read_csv(run / "Iterations.csv")
    if "phase" in it:
        it = it[it.phase.isna()]
    residual = it[it.year.isin(k.index)].groupby("year").tail(1)
    residual = residual.residual_vector.map(lambda s: max(map(abs, json.loads(s))))
    claims = pd.read_csv(run / "Claim_Roll.csv")
    opening = pd.read_csv(run / "Opening_Counterpart_Checks.csv")
    journal = pd.read_csv(run / "External_Finance_Journal.csv")
    balances = pd.read_csv(run / "Balance_Sheets.csv")
    deposits = balances[balances.instrument.eq("DEP") & balances.year.isin(k.index)]
    checks = {
        "nonnegative_deposits": ((-deposits.close_asset).clip(lower=0).max(), 1e-8),
        "bank_reserve_residual": (c.bank_reserve_close_residual.abs().max(), 1e-8),
        "quantity_identity": ((k.real_volume - desired_executable.clip(upper=k.capacity)).abs().max(), 1e-8),
        "external_journal_residual": (journal.residual.abs().max(), 1e-8),
        "solver_residual": (residual.max(), 1e-8),
        "expenditure_identity": (v.gdp_components_residual.abs().max(), 1e-8),
        "price_volume_identity": ((v.gdp_nominal - v.price_wedge_in_gdp
                                   - v.real_gdp_constant_price * v.deflator).abs().max(), 1e-8),
        "opening_counterparty": (opening.loc[opening.type.eq("INSTRUMENT"), "value"].abs().max(), 1e-8),
        "claim_roll": (claims.residual.abs().max(), 1e-8),
        "capital_roll": ((k.capital_close - k.capital_open + k.depreciation_real
                          - k.formation_real + k.b10_damage - k.b10_repair).abs().max(), 1e-8),
        "capital_carry": ((k.capital_open - k.capital_close.shift()).abs().max(), 1e-8),
        "credit_over_approval": ((c.executed_nfc - c.approved_nfc).clip(lower=0).max(), 1e-8),
        "credit_posting": ((c.executed_nfc - k.credit_draw_nfc).abs().max(), 1e-8),
        "nonnegative_realization": ((-k[["real_volume", "capacity", "capital_close", "formation_real",
                                        "capital_firm_real"]]).clip(lower=0).max().max(), 1e-8),
        "within_capacity": ((k.real_volume - k.capacity).clip(lower=0).max(), 1e-8),
    }
    return annual.reset_index(), checks

