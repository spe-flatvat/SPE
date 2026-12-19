"""Check numerical convergence and financial identities independently of solver."""
from pathlib import Path
import sys
import pandas as pd

root = Path(sys.argv[1])
annual = pd.read_csv(root / "Kernel_ON_Annual.csv")
cash = pd.read_csv(root / "Cash_Annual.csv").fillna(0.0)
iterations = pd.read_csv(root / "Iterations.csv")
final = iterations.groupby("year").tail(1)
tol = 1e-8
assert annual.year.tolist() == list(range(2026, 2026+len(annual)))
assert (annual.iloc[0].real_gdp, annual.iloc[0].gdp_nominal) == (580, 600)
ap = cash.filter(regex="^pay_").sum(axis=1)
ar = cash.filter(regex="^recv_").sum(axis=1)
assert (ap - ar).abs().max() < tol
assert (ap - cash.payables_close).abs().max() < tol
assert (ap - ap.shift(fill_value=0) - cash.new_unpaid + cash.repaid).abs().max() < tol
assert (cash.ext_claims_close.diff().fillna(cash.ext_claims_close.iloc[0]) - cash.bop_ca_financed).abs().max() < tol
assert cash.reserve_drawn.abs().max() == 0
assert (annual.capital_close - annual.capital_open + annual.depreciation_real - annual.formation_real).abs().max() < tol
assert ((annual.capital_open.iloc[1:].to_numpy() - annual.capital_close.iloc[:-1].to_numpy()).__abs__() < tol).all()
committed = final[final.year.isin(annual.year)]
cols = ["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual",
        "household_cash_residual", "firm_cash_residual", "cash_fiscal_delta"]
maxima = committed[cols].abs().max()
assert (maxima <= tol).all()
assert committed.price_identity_residual.abs().max() <= 1e-12
print("accepted years", len(annual), "rejected years", sorted(set(final.year) - set(annual.year)))
print("max annual iterations", int(committed.iteration.max()))
print(maxima.to_string())
print("negative funding cases", int(cash.negative_funding_cases.sum()))
print("negative closing deposits", (cash.filter(regex="^dep_").min() < -tol).to_dict())
print("cash totals", cash[["new_unpaid","repaid","memo_closure_residual","bop_ca_financed"]].sum().to_dict())
print("tail", annual[["year","real_gdp","gdp_nominal","gg_pb","HH_consumption","I_firm","HH_cash_resource"]].tail(2).to_string(index=False))
