"""Extract F / SQ / N3 trace items used by the F transmission audit (Claude, 2026-12-09).
Usage: python3 -I Extract_F_Inputs.py RUNTIME_DIR OUT_DIR
RUNTIME_DIR = <scratch>/<stamp>/runtime of an isolated C4.2 launcher run (mode NONE traces are mode-independent for F cash timing).
Writes F_Trace_Selected.csv (F annual items, 3 representative paths x 30 years) and Trace_Key_Inventory.csv (which keys exist per policy trace)."""
import csv
import json
import sys
from pathlib import Path

RUN, OUT = Path(sys.argv[1]), Path(sys.argv[2])
PATHS = ["C_NEGATIVE_M05", "C_BASE_1PCT", "A_NEGATIVE_M05"]
KEYS = ["real_gdp_trn", "old_real_gdp_trn", "core_real_gdp_trn", "GDP_vs_old_trn", "I_policy_real_trn", "VAT_induced_investment_trn",
        "C_demand_real_trn", "C_cash_trn", "A_relief_trn", "B_used_trn", "B_service_cost_trn", "government_backfill_trn", "VAT_rate_relief_trn",
        "VAT_price_effect_trn", "household_direct_price_benefit_trn", "household_cash_delta_trn", "modeled_VAT_trn", "SQ_modeled_VAT_trn",
        "VAT_F_minus_current_SQ_trn", "VAT_delta_national_reference_trn", "business_total_fixed_volume_benefit_trn", "household_wage_allocation_trn",
        "total_input_cost_release_trn", "rate_input_relief_trn", "corporate_credit_trn", "corporate_tax_delta_trn", "total_unassigned_funding_trn",
        "government_unassigned_funding_trn", "education_unassigned_cash_finance_trn", "insurer_unassigned_funding_trn", "medical_unassigned_after_sources_trn",
        "bond_issue_trn", "bond_end_trn", "education_total_cost_trn", "gross_education_spend_trn", "education_effective_labor_added",
        "health_effective_labor_added", "elder_hiring_subsidy_trn", "hub_capital_cost_trn", "fiscal_balance_partial_trn", "tax_diagnostic_trn",
        "supply_binding", "triggered", "trigger_mode", "trigger_threshold", "trigger_assessed_growth", "real_growth_pct", "standard_rate", "food_rate",
        "HH_consumption_direct_delta_trn", "HH_saving_direct_delta_trn", "total_consumption_direct_delta_trn", "cash_DI_delta_trn",
        "F_remaining_unrecoverable_trn", "fund_income_trn", "fund_spend_trn", "foreign_jobs", "elder_employed"]
rows, inv = [], []
for p in PATHS:
    d = RUN / "NONE" / "traces" / "COMMON_05" / p
    f = json.loads((d / "f.json").read_text())[0]
    for r in f:
        rows.append(dict(path=p, year=r["year"], **{k: r.get(k, "") for k in KEYS}))
    c = json.loads((d / "common_n3.json").read_text())
    for name, block in (("SQ", c[0]), ("F_trace", f), ("N3", c[2])):
        for k in sorted(block[0]):
            inv.append(dict(path=p, policy=name, key=k, value_type=type(block[0][k]).__name__))
rows.sort(key=lambda r: (r["path"], r["year"]))
for name, data in (("F_Trace_Selected.csv", rows), ("Trace_Key_Inventory.csv", inv)):
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)
print(len(rows), "F rows;", len(inv), "inventory rows")
