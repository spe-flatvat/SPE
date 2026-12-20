"""Concrete cases the fixed API must address before native settlement."""
import argparse
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument("claude_code", type=Path)
parser.add_argument("--candidate", action="store_true")
args = parser.parse_args()
sys.path.insert(0, str(args.claude_code.resolve()))
from fin_credit import initial_state, step

state = initial_state(equity=100, reserves=20, deposits=100,
                      loans_hh=0, loans_nfc=0, bonds=0)
inputs = dict(d_loans_hh_exist=0, d_loans_nfc_exist=0, d_bonds_exist=0,
              d_deposits_exist=0, cash_net_fin=0, retention_fin=0,
              div_declared_fin=0, demand_hh=0, demand_nfc=50,
              hh_income=100, nfc_base=100, hh_funds=0, nfc_funds=0)
report, _ = step(inputs, dict(k_min=0.05, liq_min=0.15, leak=0.05), state)
print("LIQUIDITY_AFTER_CREATION", "approval", report["approved_total"],
      "floor", 0.15, "close_ratio", report["liquidity_ratio"])
if args.candidate:
    assert abs(report["approved_total"] - 25.0) <= 1e-9
    assert abs(report["liquidity_ratio"] - 0.15) <= 1e-9
else:
    assert report["liquidity_ratio"] < 0.15

state.update(loans_nfc=10, inc_nfc=10, arrears_nfc=10)
report, _ = step(dict(inputs, demand_nfc=0),
                 dict(k_min=0.05, liq_min=0.15, leak=0.05), state)
print("OVERDUE_PRINCIPAL_CAP", "loans", report["incremental_loans_close"],
      "arrears", report["arrears_close"])
if args.candidate:
    assert report["arrears_close"] == report["incremental_loans_close"] == 10
    assert report["new_arrears"] == 0
else:
    assert report["arrears_close"] > report["incremental_loans_close"]
