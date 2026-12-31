"""Derive transparent year-range and change diagnostics for each completed series."""
from pathlib import Path

import pandas as pd

delivery = Path(__file__).resolve().parent.parent
annual = pd.read_csv(delivery / "data/Annual.csv")
summary = []
for (version, policy), table in annual.sort_values("year").groupby(["version", "policy"]):
    table = table.set_index("year")
    gdp = table.real_gdp
    growth = 100 * gdp.pct_change(fill_method=None)
    investment = table.firm_investment_real
    zero = investment.abs().le(1e-8) & investment.notna()
    resumes = investment.gt(1e-8) & zero.shift(fill_value=False)
    capacity = table.utilization_pct.sub(100).abs().le(1e-6)
    last = table.iloc[-1]
    summary.append({
        "version": version,
        "policy": policy,
        "start": table.index.min(),
        "terminal_year": table.index.max(),
        "periods": len(table),
        "terminal_real_gdp": last.real_gdp,
        "terminal_firm_investment_real": last.firm_investment_real,
        "terminal_export_claim": last.export_claim,
        "terminal_desired_over_capacity": last.desired_over_capacity,
        "terminal_capacity": last.capacity,
        "terminal_price_level": last.price_level,
        "worst_real_GDP_yoy_year": growth.idxmin() if growth.notna().any() else None,
        "worst_real_GDP_yoy_pct": growth.min(),
        "years_real_GDP_drop_ge_5pct": " ".join(map(str,growth.index[growth.le(-5)])),
        "zero_firm_investment_years": " ".join(map(str,table.index[zero])),
        "firm_investment_restart_years": " ".join(map(str,table.index[resumes])),
        "years_at_capacity": int(capacity.sum()),
        "years_utilization_available": table.utilization_pct.count(),
    })
pd.DataFrame(summary).to_csv(delivery / "data/Summary.csv", index=False, float_format="%.12g")
