"""Result tables. Metric definitions are those of the prior research Compare.py (8167c06), imported unchanged.
usage: summary.py PRIOR_COMPARE_DIR BASE_ROOT RESEARCH_ROOT LONG_ROOT OUT_DIR"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, sys.argv[1])
import prior_compare as C

base, res, long, out = map(Path, sys.argv[2:6])
P = ("SQ", "F", "N3")
def rd(d, f):
    return pd.read_csv(d / f, keep_default_na=False, na_values=[""], low_memory=False)

def extra(d, years):
    """Foreign-claim and balance items not in Compare.py."""
    k = rd(d, "Kernel_ON_Annual.csv").set_index("year")
    s = rd(d, "row_servicing.csv"); s = s[s.debtor == "ROW"]
    f = rd(d, "ROW_Funding.csv").set_index("year")
    # row_servicing closes before the year's foreign-asset purchase settles old claims; deduct the purchase
    total = s.groupby("year").unpaid_close.sum().sub(f.issue, fill_value=0.0)
    led = rd(d, "ledger.csv")
    owe = led[led.payer == "ROW"].groupby("year").accrued.sum()
    get = led[led.payee == "ROW"].groupby("year").accrued.sum()
    coupon = rd(d, "ROW_Bonds.csv").groupby("year").coupon_accrued.sum()
    old_in = rd(d, "repayments.csv"); cash_row_pays = led[led.payer == "ROW"].groupby("year").paid.sum().add(
        old_in[old_in.payer == "ROW"].groupby("year").paid.sum(), fill_value=0)
    a = pd.DataFrame(index=k.index)
    a["row_arrears_all"] = total
    a["row_owes_accrual"] = owe
    a["row_earns_accrual"] = get
    a["row_current_account_gap"] = owe.add(coupon, fill_value=0) - get
    a["foreign_assets_bought"] = f.issue
    a["foreign_asset_limit"] = f.fa_limit if "fa_limit" in f else f.agreement
    a["row_bond_face"] = f.row_bond_face
    a["row_coupon_paid"] = f.coupon_paid
    a["hh_deposit"] = k.DEP_HH
    a["nfc_deposit_close"] = k.DEP_NFC
    a["gdp_nominal"] = k.gdp_nominal
    a["exports"] = k.X
    a["imports"] = k.M
    return a.loc[a.index.isin(years)]

def load(d):
    k = rd(d, "Kernel_ON_Annual.csv")
    C.YEARS = [int(y) for y in k.year]
    return C.annual(d).join(extra(d, C.YEARS))

runs = {}
for p in P:
    runs[f"V1_{p}"] = base / f"X_BASE_{p}"
for v in ("CA", "CAP1", "P100", "CCB", "CCB2", "RET50", "NA", "CANA"):
    for p in P:
        runs[f"{v}_{p}"] = res / f"X_{v}_{p}"
for v in ("L50", "L50H"):
    for p in P:
        runs[f"{v}_{p}"] = long / f"X_{v}_{p}"
for p in P:
    runs[f"L50X_{p}"] = res / f"X_L50X_{p}"
data = {n: load(d) for n, d in runs.items()}

def metrics(a, end):
    a = a.loc[:end]
    w = a.loc[2027:]
    zero_inv = w.index[w.real_firm_formation.abs() <= 1e-8]
    zero_credit = w.index[w.nfc_credit_demand.gt(1e-8) & w.nfc_credit_approval.le(1e-8)]
    r = a.loc[end]
    return {
        "real_gdp": r.real_gdp, "real_gdp_cum": w.real_gdp.sum(), "nominal_gdp": r.nominal_gdp,
        "real_cons_cum": w.real_market_hh_consumption.sum(), "household_income": r.household_income,
        "firm_inv": r.real_firm_formation, "firm_inv_cum": w.real_firm_formation.sum(),
        "credit_appr": r.nfc_credit_approval, "credit_demand": r.nfc_credit_demand,
        "first_zero_credit": int(zero_credit[0]) if len(zero_credit) else "", "zero_inv_years": len(zero_inv),
        "bank_ratio_pct": 100 * r.bank_capital_ratio, "bank_ratio_min_pct": 100 * w.bank_capital_ratio.min(),
        "bank_equity": r.bank_equity, "bank_div_payable": r.bank_div_payable, "bank_div_declared_cum": w.bank_div_declared.sum(), "bank_div_paid_cum": w.bank_div_paid.sum(), "provision_cum": w.bank_provision.sum(),
        "nfc_loan_arrears": r.nfc_loan_arrears, "gov_debt": r.government_debt, "gov_unpaid": r.government_unpaid,
        "export_claim": r.export_claim_close, "row_arrears_all": r.row_arrears_all,
        "foreign_assets": r.row_bond_face, "hh_deposit": r.hh_deposit,
    }

rows = [dict(case=n, year=2055, **metrics(a, 2055)) for n, a in data.items()]
for n, a in data.items():
    if n.startswith("L50"):
        rows += [dict(case=n, year=y, **metrics(a, y)) for y in (2065, 2075)]
pd.DataFrame(rows).to_csv(out / "Summary.csv", index=False)
keep = ["real_gdp", "nominal_gdp", "household_income", "real_market_hh_consumption", "real_firm_formation",
        "nfc_deposit", "nfc_credit_demand", "bank_div_payable", "bank_div_paid", "nfc_credit_approval", "bank_capital_ratio", "bank_equity", "bank_provision",
        "bank_div_declared", "nfc_loan_arrears", "government_debt", "government_unpaid", "export_claim_close",
        "export_cash", "export_old_cash_recovery", "row_arrears_all", "row_current_account_gap", "foreign_asset_limit",
        "foreign_assets_bought", "row_bond_face", "row_coupon_paid", "hh_deposit", "gdp_nominal", "exports", "imports"]
pd.concat({n: a[[c for c in keep if c in a]] for n, a in data.items()}, names=["case", "year"]).to_csv(out / "Annual.csv")
checks = []
for n, d in runs.items():
    C.YEARS = list(data[n].index)
    checks.append(dict(case=n, **C.validation(d)))
pd.DataFrame(checks).to_csv(out / "Residuals.csv", index=False)
# cumulative 2027-2055 decomposition of the claim on the rest of the world
dec = []
for n, d in runs.items():
    led, rep, f, b = rd(d, "ledger.csv"), rd(d, "repayments.csv"), rd(d, "ROW_Funding.csv").set_index("year"), rd(d, "ROW_Bonds.csv")
    w = lambda x: x[(x.year >= 2027) & (x.year <= 2055)]
    led, rep, b = w(led), w(rep), w(b)
    f = f.loc[2027:2055]
    bs = rd(d, "Balance_Sheets.csv"); dep = bs[(bs.sector == "ROW") & (bs.instrument == "DEP")].set_index("year").close_asset
    owes = led[led.payer == "ROW"]
    cat = np.where(owes["item"] == "exports", "exports", np.where(owes["item"].str.startswith("property"), "property", "transfers"))
    o = owes.groupby(cat).accrued.sum()
    row = dict(case=n, exports_billed=o.get("exports", 0), property_billed=o.get("property", 0), transfers_billed=o.get("transfers", 0),
               coupons=b.coupon_accrued.sum(), japan_paid_to_row=led[led.payee == "ROW"].paid.sum() + rep[rep.payee == "ROW"].paid.sum(),
               foreign_assets_bought=f.issue.sum(), row_deposit_change=dep.loc[2055] - dep.loc[2026])
    sv = rd(d, "row_servicing.csv"); row["opening_arrears_2027"] = sv[(sv.debtor == "ROW") & (sv.year == 2027)].unpaid_open.sum()
    row["row_arrears_2055"] = float(data[n].row_arrears_all.loc[2055])
    row["identity_residual"] = (row["opening_arrears_2027"] + row["exports_billed"] + row["property_billed"] + row["transfers_billed"] + row["coupons"]
                                - row["japan_paid_to_row"] - row["foreign_assets_bought"] + row["row_deposit_change"] - row["row_arrears_2055"])
    dec.append(row)
pd.DataFrame(dec).to_csv(out / "Claim_Decomposition.csv", index=False)
# accounting identity of the rest-of-world claim: change in arrears = accrual owed - cash paid to claims
ident = []
for n, d in runs.items():
    s = rd(d, "row_servicing.csv"); s = s[s.debtor == "ROW"].groupby("year")[["unpaid_open", "new_unpaid", "old_repaid", "unpaid_close"]].sum()
    issue = rd(d, "ROW_Funding.csv").set_index("year").issue
    ident.append(dict(case=n, roll_gap_max=(s.unpaid_open + s.new_unpaid - s.old_repaid - s.unpaid_close).abs().max(),
                      carry_gap_max=(s.unpaid_open - (s.unpaid_close - issue.reindex(s.index).fillna(0)).shift()).abs().iloc[1:].max()))
pd.DataFrame(ident).to_csv(out / "Claim_Identity.csv", index=False)
